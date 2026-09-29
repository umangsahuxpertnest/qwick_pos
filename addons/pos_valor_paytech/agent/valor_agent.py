#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Valor local bridge agent.

Runs on the COUNTER PC (next to the terminal), NOT on the Odoo server.

Why this exists
---------------
When Odoo is cloud-hosted, neither the Odoo server nor the POS browser can
reach a Valor terminal that is physically at the counter:

    * the Odoo server lives in the cloud and cannot route to a store LAN IP,
      nor open the counter PC's USB serial port;
    * a browser cannot open raw TCP sockets or serial ports, and cannot open an
      insecure connection from an HTTPS page (mixed-content block).

So this tiny HTTP bridge runs locally. The POS JS calls it over
http://localhost:<port> and it forwards the request to the terminal, exactly
like the Open Cash Drawer agent does for the cash drawer. Two transports are
supported:

TCP transport (Valor POS Integration Spec v1.0.8, "TCP & WEB SOCKET", p.13)
    * Terminal shows an IP + "Server is Waiting for Transaction" on TCP:5000.
    * Send the bare device JSON, wait up to ~180s for one JSON response.

USB transport ("Semi Integration Support via USB - VP Android Terminals")
    * Terminal (VP500/VP550/VP800/N950/X800...) connects by USB cable and
      appears as a serial COM port (Windows COMx / Linux /dev/ttyUSB0) after
      the Valor USB driver is installed and the device is in "USB Listening"
      mode (Valor portal: Connection Mode = USB, then Parameter Download).
    * Framing: <STX>{json}<ETX>  (STX=0x02, ETX=0x03) at 9600 baud (8N1).
    * The device sends an ACK for each received payload, then the framed JSON
      response for the transaction. Strip <STX>/<ETX> to parse.
    * No IP to configure -- the COM port is auto-detected (or pinned by name).

In BOTH transports the request is the bare device JSON (TRAN_MODE / TRAN_CODE /
AMOUNT / tags / lineItems -- NO appid/appkey/epi; that auth is only for the
cloud Valor Connect wrapper), the reply is the device JSON, and the exchange is
a single synchronous round-trip: no status-poll, no remote cancel (the cashier
cancels on the terminal keypad).

HTTP API
--------
    GET  /valor/ping
        -> {"ok": true, "service": "valor-agent", "version": "...",
            "serial": true|false}

    POST /valor/transact                      (TCP transport)
        body: {"ip": "192.168.1.50", "port": 5000,
               "payload": { ...device JSON... }, "timeout": 185,
               "bare_result_ok": false}
        -> {"ok": true, "response": { ...device JSON... }}
        "bare_result_ok" is only for ops whose documented success reply is a
        bare {"STATE":"0"} (Reprint); see _is_ack_frame.

    GET  /valor/tcp/check?ip=192.168.1.50&port=5000   (TCP setup check)
    POST /valor/tcp/check  {"ip": ..., "port": ...}
        Opens a connection to the terminal and closes it without sending
        anything -- no transaction is started. Answers whether THIS PC can
        reach the terminal, which the Odoo server can never tell you.
        -> {"ok": true, "reachable": true, "ms": 12, ...}
           {"ok": false, "reachable": false, "error": "..."}
           {"ok": false, "busy": true, "error": "..."}   (a sale is running)

    POST /valor/usb/transact                  (USB serial transport)
        body: {"port": "COM3" | "/dev/ttyUSB0" | null (auto-detect),
               "baud": 9600, "payload": { ...device JSON... }, "timeout": 185}
        -> {"ok": true, "response": {...}, "port_used": "COM3"}

    GET  /valor/usb/ports                      (list serial ports for setup)
        -> {"ok": true, "ports": [{"device","description","hwid"}, ...]}

    All -> {"ok": false, "error": "..."} on connect/timeout/parse failure.

CORS: every response carries permissive CORS headers so the HTTPS POS page can
call this localhost service from the browser.

Packaging to a Windows .exe
---------------------------
    pip install pyserial pyinstaller
    pyinstaller --onefile --name valor-agent valor_agent.py
    # dist/valor-agent.exe  -- drop on each counter PC, run at startup.

The TCP transport is stdlib-only; the USB transport needs `pyserial`. If
pyserial is not installed the agent still runs and serves TCP -- the USB
endpoints just return a helpful "pyserial not installed" error.
"""
import argparse
import json
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

# pyserial is optional: the TCP transport works without it. Import lazily so a
# bare Python install can still run the agent for LAN/TCP terminals.
try:
    import serial                       # pyserial
    from serial.tools import list_ports
    _SERIAL_IMPORT_ERROR = None
except Exception as _e:                 # pragma: no cover - env dependent
    serial = None
    list_ports = None
    _SERIAL_IMPORT_ERROR = _e

VERSION = "1.8.0"

# The spec tells the client to wait up to ~180s for the terminal response.
DEFAULT_TXN_TIMEOUT = 185          # seconds to wait for the terminal reply
CONNECT_TIMEOUT = 10               # seconds to open the socket
DEFAULT_TERMINAL_PORT = 5000
RECV_CHUNK = 4096
# A device reply is a few hundred bytes. Anything past this is a wedged device
# or the wrong device on the port -- cap it so a chatty line cannot grow the
# buffer until the agent runs out of memory.
MAX_RESPONSE_BYTES = 1 << 20          # 1 MiB

# USB serial framing (Valor "Semi Integration Support via USB").
STX = 0x02
ETX = 0x03
# Valor's USB guide prints the frame markers as "<STX>" / "<ETX>", and its
# sample code in Python, Node and C writes those five characters LITERALLY
# rather than the 0x02/0x03 control bytes (a C author who meant byte 2 would
# have written "\x02"). Whether the terminal wants the control bytes or the
# literal text is therefore genuinely ambiguous from the document, so we can
# send either (--framing) and we ACCEPT either when reading the reply.
STX_TEXT = b"<STX>"
ETX_TEXT = b"<ETX>"
# Confirmed 2026-08-19 from Valor's own USB semi-integration reference
# (valorapi.readme.io/reference/semi-integration-support-via-usb): the sample
# payload AND the Python, Node and C samples all write the five characters
# "<STX>" literally and .encode() them -- none of them emit byte 0x02. So
# literal text is the documented wire format and is the default here. Reading
# stays tolerant of both, and --framing ctrl remains as an escape hatch.
FRAMING = "literal"       # "literal" = <STX>/<ETX> text, "ctrl" = 0x02/0x03
ACK = 0x06
NAK = 0x15
DEFAULT_BAUD = 9600

# Substrings that mark a USB-serial / CDC port as a likely Valor/Newland
# terminal when auto-detecting. Matched case-insensitively against the port
# description and hardware id.
_PORT_HINTS = (
    "valor", "newland", "usb serial", "usb-serial", "usb-to-serial",
    "cdc", "acm", "ttyusb", "usbmodem", "usbserial", "ch340", "cp210",
    "ft232", "prolific", "pl2303",
)


class TerminalNotReached(OSError):
    """The request provably never left this PC, so the terminal saw nothing.

    Raised only for failures BEFORE the payload is written to the socket: the
    connection was refused or timed out, the address does not resolve, or
    another transaction already holds the terminal. The POS files these as
    'error' (no money moved) instead of 'timeout' (outcome unknown, check the
    terminal), so every message must keep one of the phrases the POS matches
    on: "could not connect to the terminal" or "a card payment is already
    running" (valor_payment.js, _mayHaveReachedTerminal).
    """


# One terminal, one transaction at a time -- the TCP twin of _USB_LOCK, keyed
# by address because one agent can drive several LAN terminals. A double-tapped
# Send or a browser retry would otherwise open a second connection to the
# terminal while the first sale is still waiting for a card, and what a
# terminal does with two overlapping payloads is not documented anywhere.
# Overlap is refused, not queued, for the same reason as USB: a queued payment
# fires the moment the first finishes, with no one watching.
_TCP_LOCKS = {}
_TCP_LOCKS_GUARD = threading.Lock()


def _tcp_lock(ip, port):
    key = (ip.strip().lower(), int(port))
    with _TCP_LOCKS_GUARD:
        return _TCP_LOCKS.setdefault(key, threading.Lock())


def _terminal_port(value):
    """The terminal's TCP port from a request (blank means 5000), or None if
    it is not a usable port number."""
    if value in (None, "", 0):
        return DEFAULT_TERMINAL_PORT
    try:
        port = int(value)
    except (TypeError, ValueError):
        return None
    return port if 0 < port < 65536 else None


def _connect_to_terminal(ip, port):
    """Open the TCP connection to the terminal, or raise TerminalNotReached.

    The messages name the three things that actually go wrong at a counter:
    the terminal is not in TCP listening mode, its IP changed, or the PC and
    the terminal are on different networks.
    """
    where = "%s:%s" % (ip, port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(CONNECT_TIMEOUT)
    try:
        sock.connect((ip, int(port)))
        return sock
    except socket.gaierror as e:
        reason = ("the address could not be found (%s). Enter the IP exactly "
                  "as the terminal screen shows it." % e)
    except ConnectionRefusedError:
        reason = ("the connection was refused. The terminal must be showing "
                  "'Server is Waiting for Transaction' (TCP enabled for the "
                  "EPI in the Valor portal, then a Param Download on the "
                  "terminal), and the port must be the one it listens on "
                  "(5000).")
    except socket.timeout:
        reason = ("no answer within %ds. Check the IP on the terminal screen "
                  "(it changes if the router hands out a new one) and that "
                  "this PC and the terminal are on the same network."
                  % CONNECT_TIMEOUT)
    except OSError as e:
        reason = ("%s. Check the terminal is switched on and on the same "
                  "network as this PC." % e)
    sock.close()
    raise TerminalNotReached(
        "Could not connect to the terminal at %s: %s" % (where, reason))


def check_tcp_terminal(ip, port):
    """Connect to the terminal and hang up without sending anything.

    Setup aid for /valor/tcp/check. No payload is written, so no transaction
    can start. Refuses while a sale holds the terminal rather than open a
    second connection in the middle of it.
    """
    lock = _tcp_lock(ip, port)
    if not lock.acquire(blocking=False):
        return {"ok": False, "reachable": None, "busy": True,
                "ip": ip, "port": port,
                "error": "A card payment is running on this terminal right "
                         "now. Check again when it has finished."}
    try:
        started = time.monotonic()
        try:
            sock = _connect_to_terminal(ip, port)
        except TerminalNotReached as e:
            return {"ok": False, "reachable": False, "ip": ip, "port": port,
                    "error": str(e)}
        sock.close()
        return {"ok": True, "reachable": True, "ip": ip, "port": port,
                "ms": int((time.monotonic() - started) * 1000),
                "message": "The terminal at %s:%s accepted a connection from "
                           "this PC. Nothing was sent to it." % (ip, port)}
    finally:
        lock.release()


def _talk_to_terminal(ip, port, payload, timeout, bare_result_ok=False):
    """Open a TCP socket to the terminal, send the JSON, return the reply.

    Sends the compact device JSON, then reads until either a complete JSON
    object can be parsed out of what we've received or the terminal closes the
    connection. Raises on connect/timeout/parse errors; the caller maps that to
    an {"ok": false} HTTP response. Failures before anything was sent raise
    TerminalNotReached.
    """
    lock = _tcp_lock(ip, port)
    if not lock.acquire(blocking=False):
        raise TerminalNotReached(
            "A card payment is already running on this terminal (%s:%s). "
            "Finish or cancel it on the terminal first." % (ip, port))
    try:
        sock = _connect_to_terminal(ip, port)
        return _exchange(sock, payload, timeout, bare_result_ok)
    finally:
        lock.release()


def _exchange(sock, payload, timeout, bare_result_ok):
    """Send the payload on an open terminal connection and read the reply."""
    request_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    try:
        # A payment can take a while (card insert, PIN, tip, signature...), so
        # switch to the long per-transaction timeout for the send/recv phase.
        sock.settimeout(timeout)
        sock.sendall(request_bytes)

        # settimeout() bounds each individual recv, not the exchange. A device
        # that dribbles a byte just inside every timeout window would hold this
        # thread -- and the cashier's screen -- open indefinitely. Bound the
        # whole conversation as well.
        deadline = time.monotonic() + timeout
        buf = bytearray()
        ack = None
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    "Terminal did not respond within %ss" % timeout)
            sock.settimeout(remaining)
            try:
                chunk = sock.recv(RECV_CHUNK)
            except socket.timeout:
                raise TimeoutError(
                    "Terminal did not respond within %ss" % timeout)
            if not chunk:
                break  # terminal closed the connection
            buf.extend(chunk)
            if len(buf) > MAX_RESPONSE_BYTES:
                raise ValueError(
                    "Terminal sent more than %d bytes without a complete JSON "
                    "response; giving up rather than growing without bound."
                    % MAX_RESPONSE_BYTES)
            objects, buf = _scan_json_objects(buf)
            for obj in objects:
                if _is_ack_frame(obj, bare_result_ok):
                    ack = obj
                    continue
                return obj, ack

        # Connection closed -- make a final attempt to parse what's left.
        objects, _rest = _scan_json_objects(buf)
        for obj in objects:
            if not _is_ack_frame(obj, bare_result_ok):
                return obj, ack
            ack = obj
        if ack is not None:
            raise ValueError(
                "Terminal acknowledged the request then closed the connection "
                "without sending a transaction response.")
        raise ValueError(
            "Terminal closed the connection without a complete JSON response "
            "(got %d bytes)" % len(buf))
    finally:
        try:
            sock.close()
        except OSError:
            pass


def _try_parse(buf):
    """Return the parsed JSON if `buf` holds a complete object, else None."""
    text = bytes(buf).decode("utf-8", errors="replace").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


# === USB serial transport ==================================================
def _serial_available():
    return serial is not None


def list_serial_ports():
    """Return the serial ports visible on this machine (for setup/debug)."""
    if not _serial_available():
        return []
    out = []
    for p in list_ports.comports():
        out.append({
            "device": p.device,
            "description": p.description or "",
            "hwid": p.hwid or "",
        })
    return out


def _looks_like_terminal(port):
    """Heuristic: does this port look like a Valor/Newland USB-serial device?"""
    hay = ("%s %s %s" % (port.get("device", ""), port.get("description", ""),
                         port.get("hwid", ""))).lower()
    return any(h in hay for h in _PORT_HINTS)


def autodetect_port():
    """Pick the USB serial port to talk to, so the user configures no IP/port.

    Only a port that *looks like* a Valor/Newland USB-serial device is ever
    auto-selected. We deliberately do NOT fall back to "the only serial port",
    because a counter PC can have an unrelated onboard/legacy serial port
    (Windows COM1 motherboard header, Linux /dev/ttyS0, a CH34x cable used for
    something else) while the terminal is not currently enumerated (cable
    unplugged, driver not loaded, or not yet in USB Listening mode). Grabbing
    that lone non-terminal port would make the agent write a live sale payload
    to the wrong device and hang until the ~180s timeout.

    Strategy:
      1. Ports whose description/hwid/name match a known USB-serial signature
         (see _PORT_HINTS) are candidates; if exactly one matches, use it.
      2. Otherwise raise with the port list so the operator pins the exact
         Serial Port by name in Odoo.
    """
    ports = list_serial_ports()
    if not ports:
        raise ValueError(
            "No serial ports found. Is the terminal connected by USB, the "
            "Valor USB driver installed, and the device in USB Listening mode?")
    likely = [p for p in ports if _looks_like_terminal(p)]
    if len(likely) == 1:
        return likely[0]["device"]
    if len(likely) > 1:
        names = ", ".join(p["device"] for p in likely)
        raise ValueError(
            "Multiple candidate terminal ports found (%s). Set the exact "
            "Serial Port on the terminal in Odoo." % names)
    names = ", ".join(p["device"] for p in ports)
    raise ValueError(
        "Could not identify the terminal among the serial ports (%s). Make "
        "sure it is connected by USB, the Valor driver is installed, and the "
        "device is in USB Listening mode -- or set the exact Serial Port on "
        "the terminal in Odoo." % names)


# === Acknowledgement frames ================================================
# "Terminal will send the acknowledgment first, after receiving every request
# from client for all transactions ... followed by the original response."
#
#   {"STATE":"0","SERIAL_NO":"118220724714","EPI":"2319917261",
#    "STAN_NO":"1","MSG":"Payload Request Received"}
#
# So the FIRST parseable object off the wire is usually NOT the payment result.
# Returning it would report a receipt-of-request as the outcome of the sale --
# no approval code, no card, no amount. We must skip it and keep waiting for
# the real response, which can be up to ~180s later while the customer taps.

# Fields that only ever appear on a genuine transaction reply.
_TXN_RESULT_KEYS = (
    "TRAN_TYPE", "TRAN_METHOD", "AMOUNT", "CODE", "AUTH_RSP_TEXT",
    "MASKED_PAN", "RRN", "TXN_ID", "BATCH_NO", "TRAN_NO", "ISSUER",
    "PARTIAL", "ENTRY_MODE", "TOTAL_AMOUNT",
)
# Bookkeeping-only fields an acknowledgement is allowed to carry.
_ACK_ONLY_KEYS = {"STATE", "SERIAL_NO", "EPI", "STAN_NO", "STAN_ID", "MSG",
                  "PAYLOAD STATUS", "PAYLOAD_STATUS", "STATUS"}

# Field names that carry the "I got it" wording. Valor is NOT consistent here:
# the published reference shows
#     {"STATE":"0","SERIAL_NO":..,"EPI":..,"STAN_NO":"1",
#      "MSG":"Payload Request Received"}
# but a real VL110 on app 3.0.46 (observed 2026-08-19) actually sends
#     {"EPI":"2501486965","PAYLOAD STATUS":"PAYLOAD Received Successfully"}
# -- different key, with a SPACE in it, and different wording. So match on the
# shape of the field name and the sense of the value, not on exact strings.
_ACK_STATUS_KEYS = {"MSG", "STATUS", "PAYLOAD STATUS", "PAYLOAD REQUEST STATUS"}


def _is_ack_frame(obj, bare_result_ok=False):
    """True if `obj` is the terminal's 'I received your request' receipt.

    Deliberately conservative: anything carrying a transaction result field is
    never treated as an acknowledgement, so a real sale can't be swallowed.

    `bare_result_ok` is for the one op whose documented SUCCESS reply carries
    nothing but bookkeeping: Reprint answers a bare {"STATE":"0"} (spec v1.0.8
    p.78). Without it that reply reads as a second ack and the agent waits out
    the full timeout for a result that already arrived. With it, only an object
    that SAYS it is an ack ("ACK" / "...received...") counts as one; both ack
    shapes seen so far say so. Never set it for a payment: a bare STATE "0"
    must not be able to pass for an approval.
    """
    if not isinstance(obj, dict) or not obj:
        return False
    if any(k in obj for k in _TXN_RESULT_KEYS):
        return False
    # STATE "-1" is the device reporting a cancelled/timed-out transaction --
    # a genuine outcome the cashier must see. Only STATE "0" (or no STATE at
    # all) can belong to an acknowledgement; treating a bare {"STATE":"-1"} as
    # an ack would swallow the cancellation and hang until the timeout.
    state = str(obj.get("STATE", "")).strip()
    if state not in ("", "0"):
        return False
    for key, value in obj.items():
        if not isinstance(value, str):
            continue
        name = key.strip().upper().replace("_", " ")
        if name in _ACK_STATUS_KEYS:
            text = value.strip().lower()
            if text == "ack" or "received" in text:
                return True
    if bare_result_ok:
        return False
    # No status wording, but nothing except bookkeeping fields -> still an ack.
    return set(obj) <= _ACK_ONLY_KEYS


def _scan_json_objects(buf):
    """Pull every complete top-level JSON object out of `buf`.

    Returns (objects, remaining). The acknowledgement and the response can
    arrive back-to-back in one read, so a single json.loads over the whole
    buffer fails -- it has to be decoded object by object.
    """
    # surrogateescape, NOT replace. "replace" turns each invalid byte into
    # U+FFFD, which re-encodes to THREE bytes -- so the `consumed` count below
    # overshoots by two per bad byte and the slice eats the head of the next
    # object. One line-noise byte was enough to swallow the opening `{"` of an
    # approval and lose it permanently. surrogateescape round-trips byte for
    # byte, so the arithmetic is exact.
    text = bytes(buf).decode("utf-8", errors="surrogateescape")
    decoder = json.JSONDecoder()
    objects = []
    idx = 0
    while idx < len(text):
        # Step over whitespace and any stray frame markers between objects.
        while idx < len(text) and (text[idx].isspace()
                                   or text[idx] in ("\x02", "\x03")):
            idx += 1
        if idx >= len(text):
            break
        try:
            obj, end = decoder.raw_decode(text, idx)
        except ValueError:
            break                      # incomplete tail -- wait for more bytes
        objects.append(obj)
        idx = end
    consumed = len(text[:idx].encode("utf-8", errors="surrogateescape"))
    return objects, buf[consumed:]


def _read_framed_response(ser, timeout):
    """Read from the serial port until a complete <STX>..<ETX> JSON frame that
    parses to an object arrives, or `timeout` seconds elapse.

    The device sends a bare ACK (0x06) for the received payload before/around
    the real response, and may emit stray bytes -- so we skip lone ACK/NAK
    bytes and any frame whose contents don't parse as a JSON object, and keep
    reading until the transaction response frame appears.
    """
    deadline = time.monotonic() + timeout
    buf = bytearray()
    ack = None
    saw_marker = False
    while time.monotonic() < deadline:
        chunk = ser.read(RECV_CHUNK)      # honours the port's per-read timeout
        if chunk:
            buf.extend(chunk)
            if not saw_marker and _find_marker(buf, STX, STX_TEXT, 0)[0] != -1:
                saw_marker = True
            # Drain every complete STX..ETX frame currently in the buffer.
            while True:
                frame, buf = _pop_frame(buf)
                if frame is None:
                    break
                obj = _try_parse(frame)
                if isinstance(obj, dict):
                    if _is_ack_frame(obj):
                        # Request received; the real answer is still coming.
                        ack = obj
                        continue
                    return obj, ack
            # A bare ACK/NAK byte (no framing) may precede the response too.
            if ACK in buf:
                ack = ack or {"MSG": "ACK"}
                buf = bytearray(b for b in buf if b not in (ACK, NAK))
            # UNFRAMED reply. Every return path above needs BOTH markers, so a
            # terminal that answers with bare JSON -- which is exactly what the
            # TCP transport does, and what `frame_variants` lists as the live
            # "raw" candidate -- would time out with a complete, valid approval
            # sitting unread in this buffer. The framing is documented
            # ambiguously enough that --probe exists to discover it, so the
            # reader must not insist on it. Only when no marker has been seen
            # at all, so a genuinely framed stream is untouched.
            if not saw_marker:
                objects, rest = _scan_json_objects(buf)
                buf = rest
                for obj in objects:
                    if not isinstance(obj, dict):
                        continue
                    if _is_ack_frame(obj):
                        ack = obj
                        continue
                    return obj, ack
            # _pop_frame only trims once it has seen a start marker, so line
            # noise that never frames accumulates for the whole 185s wait.
            # Keep the tail: a start marker can only be in the recent bytes.
            if len(buf) > MAX_RESPONSE_BYTES:
                buf = buf[-RECV_CHUNK:]
        else:
            # No data this cycle; loop until the deadline.
            continue
    if ack is not None:
        # Distinguish "never heard from the terminal" (cable/listening-mode
        # problem) from "terminal took our request and then went quiet"
        # (cashier walked away, customer never tapped, device wedged).
        raise TimeoutError(
            "Terminal acknowledged the request but sent no transaction "
            "response within %ss. The sale may have been left unfinished on "
            "the terminal -- check its screen before retrying." % timeout)
    raise TimeoutError(
        "Terminal did not send a complete response within %ss" % timeout)


def _pop_frame(buf):
    """Extract the first complete <STX>..<ETX> frame from `buf`.

    Returns (inner_bytes, remaining_buf). If no complete frame is present,
    returns (None, buf) -- but drops any leading noise before an STX so the
    buffer can't grow unbounded on a chatty line.
    """
    start, start_len = _find_marker(buf, STX, STX_TEXT, 0)
    if start == -1:
        return None, buf
    end, end_len = _find_marker(buf, ETX, ETX_TEXT, start + start_len)
    if end == -1:
        # Keep from the start marker onward; discard anything before it.
        return None, buf[start:]
    inner = bytes(buf[start + start_len:end])
    return inner, buf[end + end_len:]


def _find_marker(buf, ctrl_byte, text_marker, from_idx):
    """Earliest position of either marker style. Returns (index, marker_len).

    Reading is deliberately tolerant of BOTH conventions: it costs nothing and
    means a terminal that answers in the other style still parses.
    """
    found = []
    i = buf.find(ctrl_byte, from_idx)
    if i != -1:
        found.append((i, 1))
    i = buf.find(text_marker, from_idx)
    if i != -1:
        found.append((i, len(text_marker)))
    return min(found) if found else (-1, 0)


def frame_request(payload):
    """Wrap the device JSON in whichever frame markers `FRAMING` selects."""
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    if FRAMING == "literal":
        return STX_TEXT + body + ETX_TEXT
    return bytes([STX]) + body + bytes([ETX])


# One terminal, one cable, one transaction at a time. The HTTP server is
# threaded, so without this two overlapping requests -- a cashier double-tapping
# Send, a browser retry, a second tab -- would both try to open the same COM
# port. On Windows the second open fails outright ("Access is denied"); on Linux
# it succeeds and the two conversations interleave on the same wire, so one
# sale can read the other's approval. Either way real money is involved, so
# overlap is refused rather than queued: queuing would fire the second payment
# the moment the first finished, with no one watching.
_USB_LOCK = threading.Lock()


def talk_to_terminal_usb(port, baud, payload, timeout):
    """Send the framed device JSON over USB serial and return the reply.

    :param port: serial device name, or None/'' /'auto' to auto-detect.
    :returns: (response_dict, port_used, ack_dict_or_None)
    :raises RuntimeError: if another transaction is already on the terminal.
    """
    if not _serial_available():
        raise RuntimeError(
            "pyserial is not installed on this agent, so USB terminals are "
            "unavailable. Install it (pip install pyserial) or repackage the "
            "agent. Underlying import error: %s" % _SERIAL_IMPORT_ERROR)

    if not _USB_LOCK.acquire(blocking=False):
        raise RuntimeError(
            "A card payment is already running on this terminal. Finish or "
            "cancel it on the terminal keypad before starting another.")
    try:
        port_name = (port or "").strip()
        if port_name.lower() in ("", "auto"):
            port_name = autodetect_port()

        request = frame_request(payload)

        # Short per-read timeout so _read_framed_response can poll toward its
        # own overall deadline; the write is flushed immediately.
        ser = serial.Serial(port_name, int(baud or DEFAULT_BAUD), timeout=0.5,
                            write_timeout=CONNECT_TIMEOUT)
        try:
            ser.reset_input_buffer()
            ser.reset_output_buffer()
            ser.write(request)
            ser.flush()
            response, ack = _read_framed_response(ser, timeout)
            return response, port_name, ack
        finally:
            try:
                ser.close()
            except Exception:
                pass
    finally:
        _USB_LOCK.release()


# === Cash drawer (Windows raw spooler) =====================================
# The counter PC also has the cash drawer chained to the receipt printer:
#
#     cash drawer  --RJ11/RJ12-->  receipt printer  --USB-->  counter PC
#
# The drawer has no data connection of its own: it is a solenoid that the
# PRINTER fires when it receives the ESC/POS "drawer kick" command. So opening
# the drawer means sending five bytes to the printer -- which is why that cable
# from the drawer into the printer's DK port is mandatory, not optional.
#
# This used to live in a SECOND agent (drawer-agent.ps1), which also listened
# on 8090. Two programs cannot share one port: whichever started first won and
# the other died, so the till had either a working drawer or a working card
# terminal, never both. Serving /open from THIS agent removes the collision by
# removing the second program.
#
# Implemented with ctypes over winspool.drv so it adds no dependency and still
# packages into the one-file .exe.
ESC_POS_KICK_PIN_2 = bytes([0x1B, 0x70, 0x00, 0x19, 0xFA])   # ESC p 0 25 250
ESC_POS_KICK_PIN_5 = bytes([0x1B, 0x70, 0x01, 0x19, 0xFA])   # ESC p 1 25 250

# Which printer to kick. Empty = auto-detect (see pick_drawer_printer).
DRAWER_PRINTER = ""
# Connector pin the drawer is wired to. Epson/Star boxes are almost always
# pin 2; a few installs use pin 5.
DRAWER_PIN = 2
# Serve the drawer endpoints at all. Turned off with --no-drawer on a till
# where a separate drawer agent owns them on another port.
DRAWER_ENABLED = True

# Printer-name substrings that mark a thermal receipt printer. Ordered by how
# strongly they imply "receipt printer", because the first match wins.
_PRINTER_HINTS = (
    "tm-t", "tm-u", "tm-m", "epson tm", "receipt", "pos-80", "pos58", "pos-58",
    "star tsp", "tsp100", "tsp650", "bixolon", "srp-", "xprinter", "xp-80",
    "rongta", "rp80", "80mm", "58mm", "thermal", "epson",
)
# Never auto-select these: they are printers, but not the one with a drawer.
_PRINTER_EXCLUDE = (
    "pdf", "xps", "onenote", "fax", "microsoft print", "adobe", "cutepdf",
    "send to", "document writer", "snagit", "foxit",
)

_IS_WINDOWS = sys.platform.startswith("win")

# Only one thread may drive the spooler handle at a time. The HTTP server is
# threaded, and a cashier can hit the drawer button twice.
_DRAWER_LOCK = threading.Lock()


_WINSPOOL = None


def _winspool():
    """Return the winspool.drv handle, with every prototype declared.

    Two details matter and are easy to get wrong:

    * ``use_last_error=True``. Without it ``ctypes.get_last_error()`` reads a
      private copy that nothing ever writes, so every failure would report
      "Windows error 0" -- worse than no error code at all, because it looks
      like a real answer.
    * Explicit ``argtypes``/``restype``. Left undeclared, ctypes assumes C
      ``int`` for arguments and return values, which truncates 64-bit HANDLEs
      and pointers on 64-bit Windows -- the platform every current till runs.
    """
    global _WINSPOOL
    if not _IS_WINDOWS:
        raise RuntimeError(
            "The cash drawer is opened through the Windows print spooler, so "
            "/open only works on Windows. This agent is running on %s."
            % sys.platform)
    if _WINSPOOL is not None:
        return _WINSPOOL

    import ctypes                      # noqa: PLC0415 - Windows-only import
    from ctypes import wintypes

    ws = ctypes.WinDLL("winspool.drv", use_last_error=True)

    ws.OpenPrinterA.argtypes = [wintypes.LPCSTR,
                                ctypes.POINTER(wintypes.HANDLE),
                                ctypes.c_void_p]
    ws.OpenPrinterA.restype = wintypes.BOOL

    ws.ClosePrinter.argtypes = [wintypes.HANDLE]
    ws.ClosePrinter.restype = wintypes.BOOL

    ws.StartDocPrinterA.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                    ctypes.c_void_p]
    ws.StartDocPrinterA.restype = wintypes.DWORD

    ws.EndDocPrinter.argtypes = [wintypes.HANDLE]
    ws.EndDocPrinter.restype = wintypes.BOOL

    ws.StartPagePrinter.argtypes = [wintypes.HANDLE]
    ws.StartPagePrinter.restype = wintypes.BOOL

    ws.EndPagePrinter.argtypes = [wintypes.HANDLE]
    ws.EndPagePrinter.restype = wintypes.BOOL

    ws.WritePrinter.argtypes = [wintypes.HANDLE, ctypes.c_void_p,
                                wintypes.DWORD,
                                ctypes.POINTER(wintypes.DWORD)]
    ws.WritePrinter.restype = wintypes.BOOL

    ws.EnumPrintersA.argtypes = [wintypes.DWORD, wintypes.LPSTR,
                                 wintypes.DWORD, ctypes.c_void_p,
                                 wintypes.DWORD,
                                 ctypes.POINTER(wintypes.DWORD),
                                 ctypes.POINTER(wintypes.DWORD)]
    ws.EnumPrintersA.restype = wintypes.BOOL

    ws.GetDefaultPrinterA.argtypes = [wintypes.LPSTR,
                                      ctypes.POINTER(wintypes.DWORD)]
    ws.GetDefaultPrinterA.restype = wintypes.BOOL

    _WINSPOOL = ws
    return ws


def list_printers():
    """Every printer this PC can print to (local queues + connections)."""
    if not _IS_WINDOWS:
        return []
    import ctypes
    from ctypes import wintypes

    winspool = _winspool()

    class PRINTER_INFO_4A(ctypes.Structure):
        _fields_ = [("pPrinterName", ctypes.c_char_p),
                    ("pServerName", ctypes.c_char_p),
                    ("Attributes", wintypes.DWORD)]

    PRINTER_ENUM_LOCAL = 0x00000002
    PRINTER_ENUM_CONNECTIONS = 0x00000004
    flags = PRINTER_ENUM_LOCAL | PRINTER_ENUM_CONNECTIONS

    needed = wintypes.DWORD(0)
    returned = wintypes.DWORD(0)
    # First call sizes the buffer; it is EXPECTED to fail with
    # ERROR_INSUFFICIENT_BUFFER (122), so its return value is not an error.
    winspool.EnumPrintersA(flags, None, 4, None, 0,
                           ctypes.byref(needed), ctypes.byref(returned))
    if not needed.value:
        return []
    buf = ctypes.create_string_buffer(needed.value)
    ok = winspool.EnumPrintersA(flags, None, 4, buf, needed.value,
                                ctypes.byref(needed), ctypes.byref(returned))
    if not ok:
        raise OSError("EnumPrinters failed (error %d)"
                      % ctypes.get_last_error())
    items = ctypes.cast(buf, ctypes.POINTER(PRINTER_INFO_4A))
    out = []
    for i in range(returned.value):
        name = items[i].pPrinterName
        if name:
            out.append(name.decode("mbcs", errors="replace"))
    return out


def default_printer():
    """The Windows default printer name, or '' if none is set."""
    if not _IS_WINDOWS:
        return ""
    import ctypes
    from ctypes import wintypes
    winspool = _winspool()
    size = wintypes.DWORD(0)
    winspool.GetDefaultPrinterA(None, ctypes.byref(size))
    if not size.value:
        return ""
    buf = ctypes.create_string_buffer(size.value)
    if not winspool.GetDefaultPrinterA(buf, ctypes.byref(size)):
        return ""
    return buf.value.decode("mbcs", errors="replace")


def pick_drawer_printer():
    """Choose the receipt printer that the drawer is chained to.

    Order:
      1. --printer, if the operator pinned one (exact, then case-insensitive
         substring, so "TM-T88" finds "EPSON TM-T88V Receipt").
      2. A queue whose name matches a known thermal-receipt signature, in
         _PRINTER_HINTS order, skipping PDF/XPS/fax pseudo-printers.
      3. The Windows default printer -- but only if it is not a pseudo-printer.
         A till whose default is "Microsoft Print to PDF" would otherwise
         report success while spooling the drawer kick into a PDF dialog.
    """
    if not _IS_WINDOWS:
        # list_printers() returns [] off Windows rather than raising, so
        # without this the caller would be told "no receipt printer found",
        # which sends a technician hunting for a printer fault on a machine
        # that simply has no Windows spooler.
        raise RuntimeError(
            "The cash drawer is opened through the Windows print spooler, so "
            "this agent can only open it on Windows. It is running on %s."
            % sys.platform)
    printers = list_printers()
    pinned = (DRAWER_PRINTER or "").strip()
    if pinned:
        for name in printers:
            if name == pinned:
                return name
        low = pinned.lower()
        for name in printers:
            if low in name.lower():
                return name
        raise ValueError(
            "Printer %r is not installed on this PC. Installed: %s"
            % (pinned, ", ".join(printers) or "(none)"))

    def usable(name):
        return not any(x in name.lower() for x in _PRINTER_EXCLUDE)

    for hint in _PRINTER_HINTS:
        for name in printers:
            if hint in name.lower() and usable(name):
                return name

    fallback = default_printer()
    if fallback and usable(fallback):
        return fallback
    if fallback:
        raise ValueError(
            "The default printer is %r, which is not a receipt printer. "
            "Set the receipt printer as the Windows default, or start the "
            "agent with --printer \"<name>\". Installed: %s"
            % (fallback, ", ".join(printers) or "(none)"))
    raise ValueError(
        "No receipt printer found and no Windows default printer is set. "
        "Installed: %s" % (", ".join(printers) or "(none)"))


def raw_print(printer_name, data):
    """Write raw bytes straight to a print queue, bypassing the driver.

    Returns the number of bytes the spooler accepted. Every winspool call is
    checked: the old PowerShell agent ignored StartDoc/StartPage failures and
    reported success whenever WritePrinter returned non-zero, so a paused or
    offline queue looked identical to a drawer that actually opened.
    """
    import ctypes
    from ctypes import wintypes

    winspool = _winspool()

    class DOC_INFO_1A(ctypes.Structure):
        _fields_ = [("pDocName", ctypes.c_char_p),
                    ("pOutputFile", ctypes.c_char_p),
                    ("pDatatype", ctypes.c_char_p)]

    name_b = printer_name.encode("mbcs", errors="replace")
    handle = wintypes.HANDLE()
    if not winspool.OpenPrinterA(name_b, ctypes.byref(handle), None):
        raise OSError("Cannot open printer %r (Windows error %d). Is the "
                      "Print Spooler service running?"
                      % (printer_name, ctypes.get_last_error()))
    try:
        doc = DOC_INFO_1A(b"POS cash drawer", None, b"RAW")
        job = winspool.StartDocPrinterA(handle, 1, ctypes.byref(doc))
        if not job:
            raise OSError("StartDocPrinter failed on %r (Windows error %d)"
                          % (printer_name, ctypes.get_last_error()))
        try:
            if not winspool.StartPagePrinter(handle):
                raise OSError("StartPagePrinter failed on %r (Windows error "
                              "%d)" % (printer_name, ctypes.get_last_error()))
            written = wintypes.DWORD(0)
            buf = ctypes.create_string_buffer(data, len(data))
            ok = winspool.WritePrinter(handle, buf, len(data),
                                       ctypes.byref(written))
            if not ok:
                raise OSError("WritePrinter failed on %r (Windows error %d)"
                              % (printer_name, ctypes.get_last_error()))
            if written.value != len(data):
                raise OSError("Printer %r accepted only %d of %d bytes"
                              % (printer_name, written.value, len(data)))
            winspool.EndPagePrinter(handle)
            return written.value
        finally:
            winspool.EndDocPrinter(handle)
    finally:
        winspool.ClosePrinter(handle)


def open_cash_drawer():
    """Fire the drawer. Returns the printer name the kick was sent through."""
    kick = ESC_POS_KICK_PIN_5 if int(DRAWER_PIN) == 5 else ESC_POS_KICK_PIN_2
    with _DRAWER_LOCK:
        printer = pick_drawer_printer()
        raw_print(printer, kick)
    return printer


# === Framing probe =========================================================
# The Valor spec PDF we hold documents TCP/WebSocket only -- it has no USB
# section, so the exact serial framing is the one part of this agent that was
# never confirmed against a Valor document. If the terminal answers a payload
# with "wrong data format", the JSON tags are fine (they are spec-verified) and
# the wrapper around them is what it dislikes.
#
# Rather than guess, `--probe` sends the SAME payload wrapped every plausible
# way, at every plausible baud, and prints exactly what comes back. Whichever
# variant produces a reply is the real framing.


def _lrc(data):
    """XOR checksum, the usual trailer in STX/ETX POS serial protocols."""
    acc = 0
    for b in data:
        acc ^= b
    return acc


def frame_variants(payload):
    """Return [(name, bytes)] -- one entry per candidate wire format."""
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    stx_etx = bytes([STX]) + body + bytes([ETX])
    return [
        # Literal "<STX>"/"<ETX>" TEXT, exactly as Valor's own Python, Node and
        # C samples write it. Leading candidate.
        ("literal_tags", STX_TEXT + body + ETX_TEXT),
        ("literal_tags_nl", STX_TEXT + b"\n" + body + b"\n" + ETX_TEXT),
        # 0x02/0x03 control bytes -- what the agent sends today.
        ("stx_etx", stx_etx),
        # Same, plus an XOR checksum over everything after STX through ETX.
        ("stx_etx_lrc", stx_etx + bytes([_lrc(body + bytes([ETX]))])),
        # Same, checksum over the JSON only (the other common convention).
        ("stx_etx_lrc_body", stx_etx + bytes([_lrc(body)])),
        # No framing at all -- just the JSON, as the TCP transport sends it.
        ("raw", body),
        ("raw_crlf", body + b"\r\n"),
        # 2-byte big-endian length prefix.
        ("len2_prefix", len(body).to_bytes(2, "big") + body),
    ]


def _hexdump(data):
    if not data:
        return "(nothing)"
    hexed = " ".join("%02X" % b for b in data)
    text = "".join(chr(b) if 32 <= b < 127 else "." for b in data)
    return "%s\n           ascii: %s" % (hexed, text)


def probe(port, bauds, payload, wait):
    """Try every framing at every baud; print what the terminal replies."""
    if not _serial_available():
        raise RuntimeError("pyserial is not installed -- cannot probe.")
    port_name = (port or "").strip()
    if port_name.lower() in ("", "auto"):
        port_name = autodetect_port()

    variants = frame_variants(payload)
    print("Probing %s" % port_name)
    print("Payload: %s" % json.dumps(payload, separators=(",", ":")))
    print("Watch the TERMINAL SCREEN as well -- a variant it understands may "
          "act on it rather than reply.\n")

    hits = []
    for baud in bauds:
        for name, frame in variants:
            label = "%6d / %-17s" % (baud, name)
            try:
                ser = serial.Serial(port_name, baud, timeout=0.5,
                                    write_timeout=CONNECT_TIMEOUT)
            except Exception as e:
                print("%s -> cannot open port: %s" % (label, e))
                continue
            try:
                ser.reset_input_buffer()
                ser.reset_output_buffer()
                ser.write(frame)
                ser.flush()
                got = bytearray()
                deadline = time.time() + wait
                while time.time() < deadline:
                    chunk = ser.read(256)
                    if chunk:
                        got.extend(chunk)
                        # Give a slow terminal a moment to finish its reply.
                        deadline = min(deadline, time.time() + 2.0)
                if got:
                    hits.append((baud, name))
                    print("%s -> REPLY  %s" % (label, _hexdump(bytes(got))))
                else:
                    print("%s -> silence" % label)
            except Exception as e:
                print("%s -> error: %s" % (label, e))
            finally:
                try:
                    ser.close()
                except Exception:
                    pass

    print("")
    if hits:
        print("ANSWERED: " + ", ".join("%s at %d baud" % (n, b)
                                       for b, n in hits))
        print("Send that combination to whoever maintains the POS module.")
    else:
        print("Nothing replied on any framing at any baud. That points at the "
              "terminal not being in USB Listening mode, or a different cable/"
              "port -- not at the framing.")
    return hits


class ValorAgentServer(ThreadingHTTPServer):
    """ThreadingHTTPServer that refuses to share its port on Windows.

    http.server sets ``allow_reuse_address = 1`` (SO_REUSEADDR). On Linux that
    is harmless and useful -- it only skips the TIME_WAIT wait on restart, and a
    second bind to a LISTENING socket still fails. On WINDOWS, SO_REUSEADDR
    means something quite different: a second process is allowed to bind the
    same address, and which of the two receives any given connection is
    undefined.

    That is the worst possible outcome for this agent. Two copies started at
    login would BOTH appear to start, and card payments and drawer kicks would
    land on whichever socket Windows felt like -- intermittently, with no error
    anywhere. A clean "port is taken, here is who has it" is far better, and
    that is what the startup banner prints once the bind honestly fails.

    SO_EXCLUSIVEADDRUSE is the Windows way to say "this port is mine".
    """

    allow_reuse_address = not sys.platform.startswith("win")

    def server_bind(self):
        if sys.platform.startswith("win"):
            try:
                # SO_EXCLUSIVEADDRUSE is Windows-only and absent from the
                # socket module on other platforms; guard on the attribute so
                # this class stays importable everywhere.
                self.socket.setsockopt(
                    socket.SOL_SOCKET,
                    getattr(socket, "SO_EXCLUSIVEADDRUSE", 0), 1)
            except OSError:
                # Not fatal: allow_reuse_address is already False, which is the
                # important half of the protection.
                pass
        return super().server_bind()


class ValorAgentServerV6(ValorAgentServer):
    """The same server on the IPv6 loopback (``::1``).

    On Windows, ``localhost`` usually resolves to ``::1`` BEFORE ``127.0.0.1``.
    An agent bound only to IPv4 is therefore reachable at
    ``http://127.0.0.1:8090`` but can fail at ``http://localhost:8090`` — the
    address people actually type and the one written in every setup guide.

    Rather than argue with name resolution, listen on both. The two servers
    share this module's locks, so the single-flight guarantee on the COM port
    and the drawer holds across both.
    """

    address_family = socket.AF_INET6


class ValorAgentHandler(BaseHTTPRequestHandler):
    server_version = "valor-agent/" + VERSION

    # -- helpers -----------------------------------------------------------
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        # Chrome/Edge "Private Network Access": a page served from a public
        # origin (the cloud Odoo) that fetches a LOOPBACK address must be given
        # an explicit opt-in. Chrome sends a preflight carrying
        # `Access-Control-Request-Private-Network: true` and drops the request
        # unless this header comes back -- the POS then sees a bare
        # "Failed to fetch" with no status code and no server log line.
        #
        # Typing http://localhost:8090/valor/ping into the address bar is a
        # top-level navigation, which is NOT subject to any of this. That is
        # why ping can look perfectly healthy in a browser tab while the POS
        # still cannot reach the very same agent.
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Max-Age", "86400")

    def _json(self, status, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _route(self):
        """The request path with the query string and trailing slash removed.

        `self.path` keeps everything after the host, so a plain
        `self.path.rstrip("/")` never matches "/valor/ping?t=1" -- the agent
        answered 404 to a perfectly good health check the moment anything
        appended a cache-buster.
        """
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        return path.rstrip("/") or "/"

    # -- routes ------------------------------------------------------------
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = self._route()
        if path == "/valor/ping":
            self._json(200, {"ok": True, "service": "valor-agent",
                             "version": VERSION, "serial": _serial_available(),
                             "drawer": _IS_WINDOWS})
        elif path == "/valor/usb/ports":
            self._json(200, {"ok": True, "ports": list_serial_ports()})
        elif path == "/valor/tcp/check":
            # GET so a technician can type it into the counter PC's address
            # bar, which is not subject to the browser's local-network gate.
            query = parse_qs(urlsplit(self.path).query)
            self._handle_tcp_check({k: v[0] for k, v in query.items()})
        # --- cash drawer ---------------------------------------------------
        # "/open" is the contract the POS has always used for the drawer
        # (drawer-agent.ps1 served exactly this). Keeping the path identical
        # means a till that switches to the unified agent needs no Odoo change.
        elif path in ("/open", "/drawer/open"):
            self._handle_drawer_open()
        elif path in ("/drawer/ping", "/ping"):
            self._json(200, {"ok": True, "service": "valor-agent",
                             "version": VERSION, "drawer": _IS_WINDOWS,
                             "serial": _serial_available()})
        elif path == "/drawer/printers":
            self._handle_drawer_printers()
        else:
            self._json(404, {"ok": False, "success": False,
                             "error": "Not found",
                             "message": "Not found",
                             "service": "valor-agent",
                             "version": VERSION})

    def do_POST(self):
        path = self._route()
        if path == "/valor/transact":
            self._handle_tcp()
        elif path == "/valor/tcp/check":
            try:
                body = self._read_body()
            except ValueError:
                self._json(400, {"ok": False, "error": "Invalid JSON body"})
                return
            self._handle_tcp_check(body if isinstance(body, dict) else {})
        elif path == "/valor/usb/transact":
            self._handle_usb()
        # The old PowerShell drawer agent accepted POST /open too; some tills
        # were configured that way, so accept both verbs rather than 404.
        elif path in ("/open", "/drawer/open"):
            self._handle_drawer_open()
        else:
            self._json(404, {"ok": False, "success": False,
                             "error": "Not found",
                             "message": "Not found",
                             "service": "valor-agent",
                             "version": VERSION})

    # -- cash drawer -------------------------------------------------------
    def _handle_drawer_open(self):
        """Kick the cash drawer through the receipt printer.

        Answers in BOTH vocabularies: "success"/"printer" is what the POS
        drawer code reads, "ok"/"error" is what the Valor code reads. One body
        satisfying both callers keeps this endpoint drop-in compatible with the
        agent it replaces.
        """
        if not DRAWER_ENABLED:
            msg = ("This agent was started with --no-drawer, so it does not "
                   "open the cash drawer. Point the POS at the drawer agent "
                   "that does, or restart this agent without --no-drawer.")
            self._json(200, {"success": False, "ok": False,
                             "message": msg, "error": msg})
            return
        try:
            printer = open_cash_drawer()
        except (OSError, ValueError, RuntimeError) as e:
            # HTTP 200 with success:false, matching the old agent: the POS
            # shows the message; a non-2xx would be reported as "agent not
            # running", which is the one thing that is NOT wrong here.
            self._json(200, {"success": False, "ok": False,
                             "message": str(e), "error": str(e)})
            return
        self._json(200, {"success": True, "ok": True, "printer": printer,
                         "pin": int(DRAWER_PIN)})

    def _handle_drawer_printers(self):
        """List the printers this PC can reach, and which one /open would use.

        Setup aid: it turns "the drawer does not open" into a question anyone
        can answer by looking at a browser tab.
        """
        try:
            printers = list_printers()
        except (OSError, RuntimeError) as e:
            self._json(200, {"ok": False, "error": str(e)})
            return
        try:
            chosen = pick_drawer_printer()
            error = ""
        except (OSError, ValueError, RuntimeError) as e:
            chosen = ""
            error = str(e)
        self._json(200, {"ok": not error, "printers": printers,
                         "default": default_printer(), "selected": chosen,
                         "pinned": DRAWER_PRINTER or None, "error": error})

    def _handle_tcp(self):
        try:
            body = self._read_body()
        except ValueError:
            self._json(400, {"ok": False, "error": "Invalid JSON body"})
            return

        ip = (body.get("ip") or "").strip()
        port = _terminal_port(body.get("port"))
        payload = body.get("payload")
        timeout = float(body.get("timeout") or DEFAULT_TXN_TIMEOUT)

        if not ip:
            self._json(400, {"ok": False, "error": "Missing terminal 'ip'"})
            return
        if port is None:
            self._json(400, {"ok": False,
                             "error": "Missing or invalid terminal 'port'"})
            return
        if not isinstance(payload, dict) or not payload:
            self._json(400, {"ok": False,
                             "error": "Missing or invalid 'payload'"})
            return

        try:
            response, ack = _talk_to_terminal(
                ip, port, payload, timeout,
                bare_result_ok=bool(body.get("bare_result_ok")))
            self._json(200, {"ok": True, "response": response, "ack": ack})
        except (OSError, TimeoutError, ValueError) as e:
            self._json(200, {"ok": False, "error": str(e)})

    def _handle_tcp_check(self, params):
        ip = (params.get("ip") or "").strip()
        port = _terminal_port(params.get("port"))
        if not ip or port is None:
            self._json(400, {"ok": False,
                             "error": "Give the terminal address as "
                                      "?ip=192.168.1.50&port=5000"})
            return
        self._json(200, check_tcp_terminal(ip, port))

    def _handle_usb(self):
        try:
            body = self._read_body()
        except ValueError:
            self._json(400, {"ok": False, "error": "Invalid JSON body"})
            return

        port = body.get("port")               # None/''/'auto' -> auto-detect
        baud = body.get("baud") or DEFAULT_BAUD
        payload = body.get("payload")
        timeout = float(body.get("timeout") or DEFAULT_TXN_TIMEOUT)

        if not isinstance(payload, dict) or not payload:
            self._json(400, {"ok": False,
                             "error": "Missing or invalid 'payload'"})
            return

        try:
            response, port_used, ack = talk_to_terminal_usb(
                port, baud, payload, timeout)
            self._json(200, {"ok": True, "response": response,
                             "port_used": port_used, "ack": ack})
        except (OSError, TimeoutError, ValueError, RuntimeError) as e:
            self._json(200, {"ok": False, "error": str(e)})

    # Quieter logging: one line per request to stderr.
    def log_message(self, fmt, *args):
        sys.stderr.write("[valor-agent] %s - %s\n" %
                         (self.address_string(), fmt % args))


def _pause_if_console():
    """Hold a console window open so the operator can read a fatal error.

    A bare input() is wrong here. When the .exe is launched from a Startup
    shortcut, or packaged windowless, stdin may be closed, absent, or a
    non-console handle -- in which case input() raises EOFError, OSError,
    ValueError or RuntimeError depending on how it was started. Catching only
    EOFError let some of those escape as a traceback on top of the message we
    just took care to print.
    """
    if not sys.stdin or not sys.stdin.isatty():
        return
    try:
        input("   Press Enter to close this window...")
    except Exception:
        pass


def identify_port_squatter(host, port, timeout=1.5):
    """Ask whatever already owns `port` who it is, in one short sentence.

    "Address already in use" is true but useless to a store manager. Almost
    every real case is one of three things, and all three are identifiable
    without touching the device:

      * another copy of this agent            -> /valor/ping answers
      * the old PowerShell cash-drawer agent  -> it answers /ping, and its
        Server header is Microsoft-HTTPAPI (HttpListener/HTTP.SYS)
      * something unrelated                   -> say so plainly

    Deliberately never probes /open: that path FIRES THE DRAWER, and a
    diagnostic must not make the till spit its cash tray open.
    """
    import http.client

    # A wildcard bind address is not something you can connect TO in any
    # meaningful way, and an empty host is not an address at all. Probe the
    # loopback in those cases -- that is where the squatter must be, since the
    # bind we just lost was on this machine.
    probe_host = host or "127.0.0.1"
    if probe_host in ("0.0.0.0", "::", ""):
        probe_host = "127.0.0.1"

    def ask(path):
        conn = http.client.HTTPConnection(probe_host, port, timeout=timeout)
        try:
            conn.request("GET", path)
            resp = conn.getresponse()
            return resp.status, resp.getheader("Server") or "", resp.read(2048)
        finally:
            try:
                conn.close()
            except Exception:
                pass

    server_hdr = ""
    for path in ("/valor/ping", "/ping"):
        try:
            status, server_hdr, body = ask(path)
        except Exception:
            continue
        text = body.decode("utf-8", errors="replace")
        if status == 200 and '"service"' in text:
            try:
                info = json.loads(text)
            except ValueError:
                info = {}
            svc = info.get("service") or "?"
            ver = info.get("version") or "?"
            if svc == "valor-agent":
                return ("Another copy of valor-agent (version %s) is already "
                        "running on this PC and is serving the POS. Close the "
                        "other black window, or end 'valor-agent.exe' in Task "
                        "Manager, before starting this one." % ver)
            return ("The '%s' agent (version %s) already owns this port."
                    % (svc, ver))
        if status == 200:
            break

    if "httpapi" in server_hdr.lower():
        return ("The OLD PowerShell cash-drawer agent (drawer-agent.ps1) is "
                "holding this port. That agent and this one cannot share a "
                "port. Fix it ONE of these two ways:\n"
                "     * RECOMMENDED - this agent now opens the cash drawer "
                "itself. Delete the 'CashDrawerAgent' shortcut from the "
                "Startup folder (shell:startup), end 'powershell.exe' in Task "
                "Manager, and start this agent again.\n"
                "     * Or move the drawer agent to its own port by running "
                "it as:  drawer-agent.ps1 -Port 8091")

    if server_hdr:
        return ("Another program (Server: %s) already owns this port. Start "
                "this agent on a free port with --port 8092 and set the same "
                "port as the Bridge Agent URL in Odoo." % server_hdr)

    return ("Another program already owns this port but did not identify "
            "itself. Run  netstat -ano | findstr :%d  in a command window to "
            "see which process id is holding it." % port)


def main():
    parser = argparse.ArgumentParser(description="Valor local bridge agent")
    parser.add_argument("--host", default="127.0.0.1",
                        help="Interface to bind (default: 127.0.0.1, "
                             "localhost only)")
    parser.add_argument("--port", type=int, default=8090,
                        help="HTTP port for the POS to call (default: 8090)")
    parser.add_argument("--framing", choices=("ctrl", "literal"),
                        default="literal",
                        help="Frame markers to SEND: 'literal' = the text "
                             "<STX>/<ETX> (default, as Valor's USB reference "
                             "and all three of its code samples show), 'ctrl' "
                             "= the 0x02/0x03 control bytes. Replies are "
                             "accepted in either style regardless.")
    parser.add_argument("--printer", default="",
                        help="Receipt printer the cash drawer is chained to. "
                             "Default: auto-detect (a thermal receipt queue, "
                             "else the Windows default printer). A partial "
                             "name is enough, e.g. --printer TM-T88.")
    parser.add_argument("--drawer-pin", type=int, choices=(2, 5), default=2,
                        help="Printer connector pin the drawer is wired to "
                             "(default: 2). Try 5 if the drawer never opens "
                             "but the printer is clearly receiving the kick.")
    parser.add_argument("--no-drawer", action="store_true",
                        help="Do not serve the cash-drawer endpoints. Use "
                             "this only if a separate drawer agent owns them "
                             "on another port.")
    parser.add_argument("--list-printers", action="store_true",
                        help="Print the installed printers and which one the "
                             "drawer kick would go to, then exit.")
    parser.add_argument("--probe", action="store_true",
                        help="Diagnose USB framing: send one payload wrapped "
                             "every plausible way, at every plausible baud, "
                             "and print what the terminal replies. Does not "
                             "start the HTTP server.")
    parser.add_argument("--probe-serial-port", default="",
                        help="Serial port to probe (default: auto-detect).")
    parser.add_argument("--probe-baud", default="9600,115200,19200,38400",
                        help="Comma-separated baud rates to try.")
    parser.add_argument("--probe-wait", type=float, default=8.0,
                        help="Seconds to listen for a reply per attempt.")
    parser.add_argument("--probe-payload", default="",
                        help="JSON payload to send (default: a harmless "
                             "reprint request, which needs no card).")
    args = parser.parse_args()

    global FRAMING, DRAWER_PRINTER, DRAWER_PIN, DRAWER_ENABLED
    FRAMING = args.framing
    DRAWER_PRINTER = args.printer or ""
    DRAWER_PIN = args.drawer_pin
    DRAWER_ENABLED = not args.no_drawer

    if args.list_printers:
        try:
            names = list_printers()
        except (OSError, RuntimeError) as e:
            sys.stderr.write("Cannot list printers: %s\n" % e)
            return 1
        print("Installed printers:")
        for n in names:
            print("   %s" % n)
        print("Windows default: %s" % (default_printer() or "(none set)"))
        try:
            print("Drawer kick would go to: %s" % pick_drawer_printer())
        except (OSError, ValueError, RuntimeError) as e:
            print("Drawer kick target: NONE -- %s" % e)
        return 0

    if args.probe:
        # Reprint of the last receipt: needs no card, moves no money, and an
        # error reply is just as useful as a success -- either proves the
        # terminal PARSED what we sent.
        payload = (json.loads(args.probe_payload) if args.probe_payload
                   else {"TRAN_MODE": "0", "TRAN_CODE": "11"})
        bauds = [int(b) for b in args.probe_baud.split(",") if b.strip()]
        try:
            probe(args.probe_serial_port, bauds, payload, args.probe_wait)
        except Exception as e:
            sys.stderr.write("probe failed: %s\n" % e)
            return 1
        return 0

    try:
        server = ValorAgentServer((args.host, args.port), ValorAgentHandler)
    except OSError as e:
        # Almost always "address already in use". Without this branch the
        # window flashes shut on a raw traceback, the squatter keeps answering
        # the POS, and the operator is left guessing.
        #
        # Since v1.7.0 this agent also serves the cash drawer, so the most
        # likely squatter is the OLD drawer agent that used to need its own
        # process on this same port -- identify_port_squatter says which it is.
        try:
            who = identify_port_squatter(args.host, args.port)
        except Exception:                       # diagnosis must never mask e
            who = ("Another program already owns this port. Run  netstat -ano "
                   "| findstr :%d  to see which." % args.port)
        sys.stderr.write(
            "\n"
            "  ============================================================\n"
            "   valor-agent %s CANNOT START on %s:%d\n"
            "   %s\n"
            "  ============================================================\n"
            "\n"
            "   Only one program can listen on port %d, so this copy has\n"
            "   stopped and the other one is still serving the POS.\n"
            "\n"
            "   %s\n"
            "\n"
            % (VERSION, args.host, args.port, e, args.port, who))
        _pause_if_console()
        return 1

    # Also listen on the IPv6 loopback when we are on the default loopback
    # host, so "localhost" works whichever way Windows resolves it.
    server_v6 = None
    if args.host in ("127.0.0.1", "localhost", "::1"):
        try:
            server_v6 = ValorAgentServerV6(("::1", args.port),
                                           ValorAgentHandler)
        except OSError as e:
            # No IPv6 on this machine, or something already holds ::1:<port>.
            # Not fatal -- IPv4 is up, and the POS also tries 127.0.0.1.
            sys.stderr.write(
                "[valor-agent] note: not listening on [::1]:%d (%s). "
                "IPv4 is fine; if the POS cannot reach the agent, use "
                "127.0.0.1 instead of localhost.\n" % (args.port, e))
        else:
            threading.Thread(target=server_v6.serve_forever,
                             daemon=True).start()

    usb_state = ("USB serial ready" if _serial_available()
                 else "USB serial DISABLED (pyserial not installed)")
    if not DRAWER_ENABLED:
        drawer_state = "cash drawer DISABLED (--no-drawer)"
    elif not _IS_WINDOWS:
        drawer_state = "cash drawer unavailable (not Windows)"
    else:
        try:
            drawer_state = "cash drawer -> %s" % pick_drawer_printer()
        except (OSError, ValueError, RuntimeError) as e:
            # Not fatal: card payments must still work on a till whose printer
            # is switched off. Say so once, at startup, instead of silently
            # waiting for the first drawer button press to fail.
            drawer_state = "cash drawer NOT READY (%s)" % e
    sys.stderr.write(
        "[valor-agent] v%s listening on http://%s:%d%s  framing=%s\n"
        "[valor-agent]   card: POST /valor/usb/transact, POST /valor/transact,"
        " GET /valor/ping, GET /valor/usb/ports, GET /valor/tcp/check\n"
        "[valor-agent]   till: GET /open, GET /drawer/printers\n"
        "[valor-agent]   %s -- %s\n"
        % (VERSION, args.host, args.port,
           " and [::1]:%d" % args.port if server_v6 else "",
           FRAMING, usb_state, drawer_state))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("[valor-agent] shutting down\n")
        server.shutdown()
        if server_v6 is not None:
            server_v6.shutdown()


if __name__ == "__main__":
    # Propagate main()'s status. Without sys.exit() the process always exited 0,
    # so a Scheduled Task, a supervisor or an installer batch file could not
    # tell "listening fine" from "port was taken and I gave up".
    sys.exit(main() or 0)
