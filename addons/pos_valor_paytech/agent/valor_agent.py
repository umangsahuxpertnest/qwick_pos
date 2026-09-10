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
               "payload": { ...device JSON... }, "timeout": 185}
        -> {"ok": true, "response": { ...device JSON... }}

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
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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

VERSION = "1.6.0"

# The spec tells the client to wait up to ~180s for the terminal response.
DEFAULT_TXN_TIMEOUT = 185          # seconds to wait for the terminal reply
CONNECT_TIMEOUT = 10               # seconds to open the socket
DEFAULT_TERMINAL_PORT = 5000
RECV_CHUNK = 4096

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


def _talk_to_terminal(ip, port, payload, timeout):
    """Open a TCP socket to the terminal, send the JSON, return the reply.

    Sends the compact device JSON, then reads until either a complete JSON
    object can be parsed out of what we've received or the terminal closes the
    connection. Raises on connect/timeout/parse errors; the caller maps that to
    an {"ok": false} HTTP response.
    """
    request_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(CONNECT_TIMEOUT)
        sock.connect((ip, int(port)))
        # A payment can take a while (card insert, PIN, tip, signature...), so
        # switch to the long per-transaction timeout for the send/recv phase.
        sock.settimeout(timeout)
        sock.sendall(request_bytes)

        buf = bytearray()
        ack = None
        while True:
            try:
                chunk = sock.recv(RECV_CHUNK)
            except socket.timeout:
                raise TimeoutError(
                    "Terminal did not respond within %ss" % timeout)
            if not chunk:
                break  # terminal closed the connection
            buf.extend(chunk)
            objects, buf = _scan_json_objects(buf)
            for obj in objects:
                if _is_ack_frame(obj):
                    ack = obj
                    continue
                return obj, ack

        # Connection closed -- make a final attempt to parse what's left.
        objects, _rest = _scan_json_objects(buf)
        for obj in objects:
            if not _is_ack_frame(obj):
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


def _is_ack_frame(obj):
    """True if `obj` is the terminal's 'I received your request' receipt.

    Deliberately conservative: anything carrying a transaction result field is
    never treated as an acknowledgement, so a real sale can't be swallowed.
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
    # No status wording, but nothing except bookkeeping fields -> still an ack.
    return set(obj) <= _ACK_ONLY_KEYS


def _scan_json_objects(buf):
    """Pull every complete top-level JSON object out of `buf`.

    Returns (objects, remaining). The acknowledgement and the response can
    arrive back-to-back in one read, so a single json.loads over the whole
    buffer fails -- it has to be decoded object by object.
    """
    text = bytes(buf).decode("utf-8", errors="replace")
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
    consumed = len(text[:idx].encode("utf-8"))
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
    while time.monotonic() < deadline:
        chunk = ser.read(RECV_CHUNK)      # honours the port's per-read timeout
        if chunk:
            buf.extend(chunk)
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


def talk_to_terminal_usb(port, baud, payload, timeout):
    """Send the framed device JSON over USB serial and return the reply.

    :param port: serial device name, or None/'' /'auto' to auto-detect.
    :returns: (response_dict, port_used, ack_dict_or_None)
    """
    if not _serial_available():
        raise RuntimeError(
            "pyserial is not installed on this agent, so USB terminals are "
            "unavailable. Install it (pip install pyserial) or repackage the "
            "agent. Underlying import error: %s" % _SERIAL_IMPORT_ERROR)

    port_name = (port or "").strip()
    if port_name.lower() in ("", "auto"):
        port_name = autodetect_port()

    request = frame_request(payload)

    # Short per-read timeout so _read_framed_response can poll toward its own
    # overall deadline; the write is flushed immediately.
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

    # -- routes ------------------------------------------------------------
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = self.path.rstrip("/")
        if path == "/valor/ping":
            self._json(200, {"ok": True, "service": "valor-agent",
                             "version": VERSION, "serial": _serial_available()})
        elif path == "/valor/usb/ports":
            self._json(200, {"ok": True, "ports": list_serial_ports()})
        else:
            self._json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):
        path = self.path.rstrip("/")
        if path == "/valor/transact":
            self._handle_tcp()
        elif path == "/valor/usb/transact":
            self._handle_usb()
        else:
            self._json(404, {"ok": False, "error": "Not found"})

    def _handle_tcp(self):
        try:
            body = self._read_body()
        except ValueError:
            self._json(400, {"ok": False, "error": "Invalid JSON body"})
            return

        ip = (body.get("ip") or "").strip()
        port = body.get("port") or DEFAULT_TERMINAL_PORT
        payload = body.get("payload")
        timeout = float(body.get("timeout") or DEFAULT_TXN_TIMEOUT)

        if not ip:
            self._json(400, {"ok": False, "error": "Missing terminal 'ip'"})
            return
        if not isinstance(payload, dict) or not payload:
            self._json(400, {"ok": False,
                             "error": "Missing or invalid 'payload'"})
            return

        try:
            response, ack = _talk_to_terminal(ip, port, payload, timeout)
            self._json(200, {"ok": True, "response": response, "ack": ack})
        except (OSError, TimeoutError, ValueError) as e:
            self._json(200, {"ok": False, "error": str(e)})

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

    global FRAMING
    FRAMING = args.framing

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
        server = ThreadingHTTPServer((args.host, args.port), ValorAgentHandler)
    except OSError as e:
        # Almost always "address already in use": an older copy of the agent is
        # still running. Without this branch the window flashes shut on a raw
        # traceback, the old copy keeps answering /valor/ping, and the operator
        # is left staring at a stale version number with no idea why.
        sys.stderr.write(
            "\n"
            "  ============================================================\n"
            "   valor-agent %s CANNOT START on %s:%d\n"
            "   %s\n"
            "  ============================================================\n"
            "\n"
            "   Another copy of the agent is almost certainly ALREADY\n"
            "   RUNNING. Only one program can use port %d, so this copy has\n"
            "   stopped and the OLD one is still serving the POS -- which is\n"
            "   why /valor/ping may still report an older version.\n"
            "\n"
            "   To fix:\n"
            "     1. Close every black valor-agent window, or open Task\n"
            "        Manager and end every 'valor-agent.exe'.\n"
            "     2. Check http://localhost:%d/valor/ping shows nothing.\n"
            "     3. Start this copy again.\n"
            "\n"
            % (VERSION, args.host, args.port, e, args.port, args.port))
        try:
            input("   Press Enter to close this window...")
        except EOFError:
            pass          # not attached to a console; just exit
        return 1

    usb_state = ("USB serial ready" if _serial_available()
                 else "USB serial DISABLED (pyserial not installed)")
    sys.stderr.write(
        "[valor-agent] v%s listening on http://%s:%d  framing=%s  "
        "(TCP: /valor/transact, USB: /valor/usb/transact, /valor/usb/ports, "
        "GET /valor/ping) -- %s\n"
        % (VERSION, args.host, args.port, FRAMING, usb_state))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("[valor-agent] shutting down\n")
        server.shutdown()


if __name__ == "__main__":
    main()
