"""Test suite for the unified counter agent (valor-agent 1.8.0).

Covers the port-collision fix, the cash-drawer endpoints, the USB single-flight
lock, the frame/ack parsing the card flow depends on, and the TCP connection
mode (protocol, not-reached classification, single-flight, /valor/tcp/check).
"""
import importlib.util
import json
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

import os
_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(_REPO, "pos_valor_paytech", "agent", "valor_agent.py")
spec = importlib.util.spec_from_file_location("valor_agent", SRC)
va = importlib.util.module_from_spec(spec)
spec.loader.exec_module(va)


def get(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def post(url, body, timeout=10):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


class RouteParsing(unittest.TestCase):
    """A1 - a query string must not break route matching."""

    def _route(self, path):
        h = va.ValorAgentHandler.__new__(va.ValorAgentHandler)
        h.path = path
        return va.ValorAgentHandler._route(h)

    def test_plain(self):
        self.assertEqual(self._route("/valor/ping"), "/valor/ping")

    def test_trailing_slash(self):
        self.assertEqual(self._route("/valor/ping/"), "/valor/ping")

    def test_query_string(self):
        # The old code did self.path.rstrip("/"), which left the query string
        # attached and 404'd a perfectly good health check.
        self.assertEqual(self._route("/valor/ping?t=12345"), "/valor/ping")
        self.assertEqual(self._route("/open?x=1"), "/open")

    def test_fragment(self):
        self.assertEqual(self._route("/open#frag"), "/open")

    def test_root(self):
        self.assertEqual(self._route("/"), "/")


class AckClassification(unittest.TestCase):
    """A2 - an acknowledgement must never be returned as a sale result, and a
    sale result must never be swallowed as an acknowledgement."""

    def test_documented_ack(self):
        self.assertTrue(va._is_ack_frame({
            "STATE": "0", "SERIAL_NO": "118220724714", "EPI": "2319917261",
            "STAN_NO": "1", "MSG": "Payload Request Received"}))

    def test_real_vl110_ack(self):
        # Different key (with a space) and different wording than the docs.
        self.assertTrue(va._is_ack_frame({
            "EPI": "2501486965", "PAYLOAD STATUS": "PAYLOAD Received Successfully"}))

    def test_approved_sale_is_not_an_ack(self):
        self.assertFalse(va._is_ack_frame({
            "STATE": "0", "CODE": "000", "AUTH_RSP_TEXT": "APPROVED",
            "AMOUNT": "5.00", "MASKED_PAN": "************1234"}))

    def test_cancelled_is_not_an_ack(self):
        # STATE=-1 is a genuine outcome the cashier must see; treating it as an
        # ack would hang the sale until the 185s timeout.
        self.assertFalse(va._is_ack_frame({"STATE": "-1"}))

    def test_decline_is_not_an_ack(self):
        self.assertFalse(va._is_ack_frame({"CODE": "051", "AUTH_RSP_TEXT": "DECLINED"}))

    def test_empty_is_not_an_ack(self):
        self.assertFalse(va._is_ack_frame({}))
        self.assertFalse(va._is_ack_frame(None))


class JsonScanning(unittest.TestCase):
    """A3 - the ack and the response can arrive in one TCP read."""

    def test_two_objects_one_read(self):
        buf = bytearray(b'{"MSG":"Payload Request Received"}{"CODE":"000"}')
        objs, rest = va._scan_json_objects(buf)
        self.assertEqual(len(objs), 2)
        self.assertEqual(objs[1]["CODE"], "000")
        self.assertEqual(bytes(rest), b"")

    def test_incomplete_tail_is_kept(self):
        buf = bytearray(b'{"CODE":"000"}{"PARTI')
        objs, rest = va._scan_json_objects(buf)
        self.assertEqual(len(objs), 1)
        self.assertEqual(bytes(rest), b'{"PARTI')

    def test_byte_offsets_survive_non_ascii(self):
        # The remainder is sliced by BYTE count derived from a decoded str, so
        # a multi-byte character in the first object must not shift the split.
        buf = bytearray('{"NAME":"Café"}{"CODE":"000"}'.encode("utf-8"))
        objs, rest = va._scan_json_objects(buf)
        self.assertEqual(len(objs), 2)
        self.assertEqual(objs[0]["NAME"], "Café")
        self.assertEqual(bytes(rest), b"")

    def test_frame_markers_between_objects_are_skipped(self):
        buf = bytearray(b'\x02{"CODE":"000"}\x03')
        objs, _ = va._scan_json_objects(buf)
        self.assertEqual(objs[0]["CODE"], "000")


class LineNoiseByteOffsets(unittest.TestCase):
    """A11 - one invalid byte must not eat the next object off the wire.

    Reproduces the audit's case exactly: decoding with errors="replace" turns
    each bad byte into U+FFFD, which re-encodes to THREE bytes, so the consumed
    count overshoots by two per bad byte and the slice destroys the head of
    whatever follows.
    """

    def test_invalid_byte_does_not_consume_the_next_object(self):
        first = b'{"EPI":"25","PAYLOAD STATUS":"Re\xe9ceived"}'
        second = b'{"TRAN_TYPE":"SALE","CODE":"000","AUTH_RSP_TEXT":"APPROVED"}'
        objs, rest = va._scan_json_objects(bytearray(first + second[:20]))
        self.assertEqual(len(objs), 1, "the ack should parse")
        self.assertTrue(bytes(rest).startswith(b'{"TRAN_TYPE"'),
                        "the next object's opening brace was eaten: %r"
                        % bytes(rest)[:24])

    def test_the_approval_is_still_recoverable_after_noise(self):
        first = b'{"MSG":"Re\xe9ceived"}'
        second = b'{"CODE":"000","AUTH_RSP_TEXT":"APPROVED"}'
        buf = bytearray(first + second[:15])
        objs, rest = va._scan_json_objects(buf)
        rest.extend(second[15:])                    # the rest of the reply lands
        objs2, _ = va._scan_json_objects(rest)
        self.assertEqual(len(objs2), 1)
        self.assertEqual(objs2[0]["AUTH_RSP_TEXT"], "APPROVED")

    def test_a_surrogate_survives_json_serialisation_to_the_pos(self):
        # The fix keeps invalid bytes as surrogates, so they must not blow up
        # when the agent serialises the reply back to the browser.
        objs, _ = va._scan_json_objects(bytearray(b'{"MSG":"caf\xe9"}'))
        body = json.dumps({"ok": True, "response": objs[0]}).encode("utf-8")
        self.assertIn(b'"ok"', body)


class UnframedSerialReply(unittest.TestCase):
    """A12 - a USB terminal that answers WITHOUT <STX>/<ETX> must still be read.

    Every return path used to require both markers, so a bare-JSON reply timed
    out with a complete approval sitting unread in the buffer. The framing is
    ambiguous enough that --probe exists to discover it, and "raw" is one of
    the candidates it tries.
    """

    class _FakePort:
        def __init__(self, chunks):
            self._chunks = list(chunks)

        def read(self, _n):
            if self._chunks:
                return self._chunks.pop(0)
            time.sleep(0.05)
            return b""

    def test_bare_json_reply_is_returned_not_timed_out(self):
        reply = b'{"STATE":"1","TRAN_TYPE":"SALE","AMOUNT":"10.00","CODE":"000"}'
        resp, _ack = va._read_framed_response(self._FakePort([reply]), 2.0)
        self.assertEqual(resp["CODE"], "000")
        self.assertEqual(resp["AMOUNT"], "10.00")

    def test_bare_json_ack_then_bare_json_result(self):
        resp, ack = va._read_framed_response(self._FakePort([
            b'{"EPI":"2501486965","PAYLOAD STATUS":"PAYLOAD Received Successfully"}',
            b'{"CODE":"000","AUTH_RSP_TEXT":"APPROVED"}',
        ]), 3.0)
        self.assertEqual(resp["AUTH_RSP_TEXT"], "APPROVED")
        self.assertIsNotNone(ack, "the acknowledgement should be reported")

    def test_framed_replies_still_work_unchanged(self):
        resp, _ = va._read_framed_response(self._FakePort([
            b'<STX>{"CODE":"000","AUTH_RSP_TEXT":"APPROVED"}<ETX>',
        ]), 2.0)
        self.assertEqual(resp["CODE"], "000")

    def test_ctrl_framed_replies_still_work_unchanged(self):
        resp, _ = va._read_framed_response(self._FakePort([
            b'\x02{"CODE":"000","AUTH_RSP_TEXT":"APPROVED"}\x03',
        ]), 2.0)
        self.assertEqual(resp["CODE"], "000")

    def test_a_partial_framed_reply_is_not_scavenged_as_unframed(self):
        # Once a start marker is seen the reader must wait for the ETX rather
        # than parsing a half-arrived frame out of the buffer.
        with self.assertRaises(TimeoutError):
            va._read_framed_response(self._FakePort([
                b'<STX>{"CODE":"000"}',          # no ETX ever
            ]), 1.0)

    def test_silence_still_times_out(self):
        with self.assertRaises(TimeoutError):
            va._read_framed_response(self._FakePort([]), 1.0)


class Framing(unittest.TestCase):
    """A4 - both wire conventions must be written and read."""

    def test_literal_framing(self):
        va.FRAMING = "literal"
        out = va.frame_request({"A": "1"})
        self.assertTrue(out.startswith(b"<STX>") and out.endswith(b"<ETX>"))

    def test_ctrl_framing(self):
        va.FRAMING = "ctrl"
        out = va.frame_request({"A": "1"})
        self.assertEqual(out[0], 0x02)
        self.assertEqual(out[-1], 0x03)
        va.FRAMING = "literal"

    def test_pop_frame_reads_literal(self):
        inner, rest = va._pop_frame(bytearray(b'<STX>{"CODE":"000"}<ETX>tail'))
        self.assertEqual(json.loads(inner)["CODE"], "000")
        self.assertEqual(bytes(rest), b"tail")

    def test_pop_frame_reads_ctrl(self):
        inner, rest = va._pop_frame(bytearray(b'\x02{"CODE":"000"}\x03'))
        self.assertEqual(json.loads(inner)["CODE"], "000")

    def test_pop_frame_drops_leading_noise(self):
        # Stops an unbounded buffer on a chatty line.
        inner, rest = va._pop_frame(bytearray(b'junkjunk<STX>{"A":1}'))
        self.assertIsNone(inner)
        self.assertTrue(bytes(rest).startswith(b"<STX>"))


class DrawerPrinterSelection(unittest.TestCase):
    """A8 - pick the receipt printer the drawer is actually chained to."""

    def setUp(self):
        self._win, self._list, self._def = va._IS_WINDOWS, va.list_printers, va.default_printer
        self._pinned = va.DRAWER_PRINTER
        va._IS_WINDOWS = True

    def tearDown(self):
        va._IS_WINDOWS, va.list_printers, va.default_printer = self._win, self._list, self._def
        va.DRAWER_PRINTER = self._pinned

    def _setup(self, printers, default="", pinned=""):
        va.list_printers = lambda: printers
        va.default_printer = lambda: default
        va.DRAWER_PRINTER = pinned

    def test_prefers_a_receipt_printer_over_the_default(self):
        self._setup(["Microsoft Print to PDF", "EPSON TM-T88V Receipt"],
                    default="Microsoft Print to PDF")
        self.assertEqual(va.pick_drawer_printer(), "EPSON TM-T88V Receipt")

    def test_non_epson_receipt_printers_are_found(self):
        for name in ["Star TSP100 Cutter", "BIXOLON SRP-350III", "POS-80C", "XPrinter XP-80"]:
            with self.subTest(name=name):
                self._setup(["Microsoft XPS Document Writer", name])
                self.assertEqual(va.pick_drawer_printer(), name)

    def test_pdf_default_is_refused_rather_than_silently_used(self):
        # The old agent would have returned this and reported success while the
        # kick vanished into a PDF save dialog.
        self._setup(["Microsoft Print to PDF"], default="Microsoft Print to PDF")
        with self.assertRaises(ValueError) as cm:
            va.pick_drawer_printer()
        self.assertIn("not a receipt printer", str(cm.exception))

    def test_ordinary_default_is_used_when_nothing_matches(self):
        self._setup(["HP LaserJet 400"], default="HP LaserJet 400")
        self.assertEqual(va.pick_drawer_printer(), "HP LaserJet 400")

    def test_pinned_name_matches_partially(self):
        self._setup(["EPSON TM-T88V Receipt", "Star TSP100"], pinned="TM-T88")
        self.assertEqual(va.pick_drawer_printer(), "EPSON TM-T88V Receipt")

    def test_pinned_name_that_does_not_exist_is_an_error(self):
        self._setup(["Star TSP100"], pinned="EPSON")
        with self.assertRaises(ValueError) as cm:
            va.pick_drawer_printer()
        self.assertIn("not installed", str(cm.exception))

    def test_no_printers_at_all(self):
        self._setup([], default="")
        with self.assertRaises(ValueError):
            va.pick_drawer_printer()

    def test_non_windows_says_so_plainly(self):
        va._IS_WINDOWS = False
        with self.assertRaises(RuntimeError) as cm:
            va.pick_drawer_printer()
        self.assertIn("Windows", str(cm.exception))


class UsbSingleFlight(unittest.TestCase):
    """A6 - two overlapping card transactions must not share one COM port."""

    def test_second_transaction_is_refused_not_interleaved(self):
        held = threading.Event()
        release = threading.Event()

        def hog():
            with va._USB_LOCK:
                held.set()
                release.wait(5)

        t = threading.Thread(target=hog, daemon=True)
        t.start()
        self.assertTrue(held.wait(2))
        try:
            with self.assertRaises(RuntimeError) as cm:
                va.talk_to_terminal_usb(None, 9600, {"TRAN_CODE": "1"}, 5)
            self.assertIn("already running", str(cm.exception))
        finally:
            release.set()
            t.join(5)

    def test_lock_is_released_after_a_failure(self):
        # A failed auto-detect must not wedge the terminal for the rest of the
        # shift. (No serial hardware here, so this raises and must still free.)
        try:
            va.talk_to_terminal_usb("/dev/does-not-exist", 9600, {"A": "1"}, 1)
        except Exception:
            pass
        self.assertTrue(va._USB_LOCK.acquire(blocking=False), "lock leaked")
        va._USB_LOCK.release()


class PortSquatterDiagnosis(unittest.TestCase):
    """A7 - naming the squatter is the whole fix for the reported symptom."""

    @staticmethod
    def _serve(port, handler_cls):
        srv = ThreadingHTTPServer(("127.0.0.1", port), handler_cls)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        return srv

    def test_identifies_another_valor_agent(self):
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                b = json.dumps({"ok": True, "service": "valor-agent", "version": "1.6.0"}).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(b)))
                self.end_headers(); self.wfile.write(b)
            def log_message(self, *a): pass
        srv = self._serve(18201, H)
        try:
            msg = va.identify_port_squatter("127.0.0.1", 18201)
            self.assertIn("Another copy of valor-agent", msg)
            self.assertIn("1.6.0", msg)
        finally:
            srv.shutdown()

    def test_identifies_the_powershell_drawer_agent(self):
        # HttpListener/HTTP.SYS always stamps this Server header.
        class H(BaseHTTPRequestHandler):
            def version_string(self): return "Microsoft-HTTPAPI/2.0"
            def do_GET(self):
                b = b'{"success": false, "message": "unknown route"}'
                self.send_response(200); self.send_header("Content-Length", str(len(b)))
                self.end_headers(); self.wfile.write(b)
            def log_message(self, *a): pass
        srv = self._serve(18202, H)
        try:
            msg = va.identify_port_squatter("127.0.0.1", 18202)
            self.assertIn("cash-drawer agent", msg)
            self.assertIn("8091", msg)
        finally:
            srv.shutdown()

    def test_unknown_squatter_gives_an_actionable_command(self):
        msg = va.identify_port_squatter("127.0.0.1", 18299)   # nothing there
        self.assertIn("netstat", msg)

    def test_diagnosis_never_probes_open(self):
        # A diagnostic must not make the till spit its cash tray open.
        probed = []
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                probed.append(self.path)
                self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers()
            def log_message(self, *a): pass
        srv = self._serve(18203, H)
        try:
            va.identify_port_squatter("127.0.0.1", 18203)
            self.assertTrue(probed, "should have probed something")
            self.assertNotIn("/open", probed)
        finally:
            srv.shutdown()


class TcpTransport(unittest.TestCase):
    """A5 - the LAN/TCP conversation with the terminal."""

    @staticmethod
    def _terminal(script):
        """Run a fake terminal on an ephemeral port. `script(conn)` drives it."""
        import socket as _s
        srv = _s.socket(_s.AF_INET, _s.SOCK_STREAM)
        srv.setsockopt(_s.SOL_SOCKET, _s.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]

        def run():
            try:
                conn, _ = srv.accept()
                with conn:
                    conn.recv(65536)      # the request
                    script(conn)
            except OSError:
                pass
            finally:
                srv.close()

        threading.Thread(target=run, daemon=True).start()
        return port

    def test_ack_then_response(self):
        # The ack arrives first and must NOT be returned as the sale result.
        def script(conn):
            conn.sendall(b'{"STATE":"0","MSG":"Payload Request Received"}')
            time.sleep(0.1)
            conn.sendall(b'{"CODE":"000","AUTH_RSP_TEXT":"APPROVED","AMOUNT":"5.00"}')
        port = self._terminal(script)
        resp, ack = va._talk_to_terminal("127.0.0.1", port, {"A": "1"}, 5)
        self.assertEqual(resp["AUTH_RSP_TEXT"], "APPROVED")
        self.assertEqual(ack["MSG"], "Payload Request Received")

    def test_ack_and_response_in_one_packet(self):
        def script(conn):
            conn.sendall(b'{"MSG":"Payload Request Received"}{"CODE":"000","AUTH_RSP_TEXT":"APPROVED"}')
        port = self._terminal(script)
        resp, _ = va._talk_to_terminal("127.0.0.1", port, {"A": "1"}, 5)
        self.assertEqual(resp["AUTH_RSP_TEXT"], "APPROVED")

    def test_cancelled_on_the_keypad_is_returned_not_swallowed(self):
        def script(conn):
            conn.sendall(b'{"STATE":"-1"}')
        port = self._terminal(script)
        resp, _ = va._talk_to_terminal("127.0.0.1", port, {"A": "1"}, 5)
        self.assertEqual(str(resp["STATE"]), "-1")

    def test_ack_then_silence_says_the_sale_may_be_unfinished(self):
        def script(conn):
            conn.sendall(b'{"MSG":"Payload Request Received"}')
            time.sleep(0.5)   # then close without a result
        port = self._terminal(script)
        with self.assertRaises(ValueError) as cm:
            va._talk_to_terminal("127.0.0.1", port, {"A": "1"}, 5)
        self.assertIn("acknowledged", str(cm.exception))

    def test_overall_deadline_bounds_a_dribbling_terminal(self):
        # settimeout() bounds each recv, not the exchange. A device that sends
        # one byte just inside every window would otherwise hold the cashier's
        # screen open forever.
        def script(conn):
            for _ in range(200):
                try:
                    conn.sendall(b" ")
                    time.sleep(0.05)
                except OSError:
                    return
        port = self._terminal(script)
        started = time.monotonic()
        with self.assertRaises(TimeoutError):
            va._talk_to_terminal("127.0.0.1", port, {"A": "1"}, 1.0)
        elapsed = time.monotonic() - started
        self.assertLess(elapsed, 4.0, "the 1s deadline was not honoured")

    def test_connect_refused_is_a_clean_error(self):
        with self.assertRaises(OSError):
            va._talk_to_terminal("127.0.0.1", 9, {"A": "1"}, 2)


class FakeTcpTerminal:
    """A Valor terminal in TCP mode ("Server is Waiting for Transaction").

    Accepts any number of connections, records how many arrived and the bytes
    each one sent, then answers with `replies` (bytes chunks, sent in order).
    `hold` (an Event) keeps each connection open, before replying, until set.
    """

    def __init__(self, replies=(), hold=None):
        import socket as _s
        self.replies = list(replies)
        self.hold = hold
        self.connections = 0
        self.requests = []
        self.srv = _s.socket(_s.AF_INET, _s.SOCK_STREAM)
        self.srv.setsockopt(_s.SOL_SOCKET, _s.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(5)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while True:
            try:
                conn, _ = self.srv.accept()
            except OSError:
                return
            self.connections += 1
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        with conn:
            conn.settimeout(2)
            try:
                self.requests.append(conn.recv(65536))
            except OSError:
                self.requests.append(None)
            if self.hold is not None:
                self.hold.wait(5)
            for chunk in self.replies:
                try:
                    conn.sendall(chunk)
                except OSError:
                    return
                time.sleep(0.05)

    def close(self):
        self.srv.close()


def closed_port():
    """A local port with nothing listening on it (connect is refused)."""
    import socket as _s
    s = _s.socket(_s.AF_INET, _s.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


APPROVED = (b'{"STATE":"0","TRAN_TYPE":"CREDIT","TRAN_METHOD":"SALE",'
            b'"AMOUNT":"1250","AUTH_RSP_TEXT":"APPROVE","CODE":"801046",'
            b'"MASKED_PAN":"3703 **** **** 3576","ISSUER":"AMEX",'
            b'"TRAN_NO":"12","TXN_ID":"10038439743","RRN":"123456789012"}')


class TcpProtocol(unittest.TestCase):
    """A10 - TCP mode speaks Valor's semi-integration protocol: bare cJSON to
    port 5000, an acknowledgement, then the result (spec v1.0.8 p.13, p.25)."""

    def _run(self, replies, payload=None, timeout=5, **kw):
        term = FakeTcpTerminal(replies)
        self.addCleanup(term.close)
        resp, ack = va._talk_to_terminal(
            "127.0.0.1", term.port, payload or {"TRAN_MODE": "1"}, timeout, **kw)
        return resp, ack, term

    def test_request_is_the_bare_compact_device_json(self):
        payload = {"TRAN_MODE": "1", "TRAN_CODE": "1", "AMOUNT": "1250"}
        _, _, term = self._run([APPROVED], payload)
        # No <STX>/<ETX>, no newline, no cloud appid/appkey envelope.
        self.assertEqual(term.requests[0],
                         b'{"TRAN_MODE":"1","TRAN_CODE":"1","AMOUNT":"1250"}')

    def test_documented_ack_then_result(self):
        resp, ack, _ = self._run([b'{"STATE":"0","MSG":"ACK"}', APPROVED])
        self.assertEqual(resp["AUTH_RSP_TEXT"], "APPROVE")
        self.assertEqual(ack, {"STATE": "0", "MSG": "ACK"})

    def test_real_vl110_ack_shape_then_result(self):
        resp, _, _ = self._run([
            b'{"EPI":"2501486965","PAYLOAD STATUS":"PAYLOAD Received Successfully"}',
            APPROVED])
        self.assertEqual(resp["TXN_ID"], "10038439743")

    def test_result_without_any_ack(self):
        resp, ack, _ = self._run([APPROVED])
        self.assertEqual(resp["CODE"], "801046")
        self.assertIsNone(ack)

    def test_decline_is_returned(self):
        resp, _, _ = self._run([b'{"STATE":"0","MSG":"ACK"}',
                                b'{"STATE":"0","TRAN_TYPE":"CREDIT","AUTH_RSP_TEXT":"DECLINE","CODE":"05"}'])
        self.assertEqual(resp["AUTH_RSP_TEXT"], "DECLINE")

    def test_timeout_or_cancel_on_the_terminal_is_returned(self):
        resp, _, _ = self._run([b'{"STATE":"0","MSG":"ACK"}',
                                b'{"STATE":"-1","ERROR_CODE":"V0005","ERROR_MSG":"Transaction Timeout/Cancelled"}'])
        self.assertEqual(resp["ERROR_MSG"], "Transaction Timeout/Cancelled")

    def test_clear_transaction_state_minus_two_is_returned(self):
        # POS Response Description: STATE -2 = "Clear the previous payload".
        resp, _, _ = self._run([b'{"STATE":"-2"}'])
        self.assertEqual(resp, {"STATE": "-2"})

    def test_partial_approval_is_returned(self):
        resp, _, _ = self._run([b'{"STATE":"0","PARTIAL":"1","AMOUNT":"2000","AMOUNT_DUE":"3000","AUTH_RSP_TEXT":"APPROVE"}'])
        self.assertEqual(resp["PARTIAL"], "1")

    def test_settlement_result_is_not_swallowed(self):
        resp, _, _ = self._run([b'{"STATE":"0","MSG":"ACK"}',
                                b'{"STATE":"0","AMOUNT":"10000","DATE":"11032021 15:00:00","BATCH_NO":"1","TOTAL_TRAN_COUNT":"3"}'])
        self.assertEqual(resp["BATCH_NO"], "1")

    def test_settlement_failure_is_returned(self):
        resp, _, _ = self._run([b'{"STATE":"-1","ERROR_MSG":" No Transaction to Settle"}'])
        self.assertIn("No Transaction to Settle", resp["ERROR_MSG"])

    def test_report_result_is_not_swallowed(self):
        resp, _, _ = self._run([b'{"STATE":"0","MSG":"ACK"}',
                                b'{"STATE":"0","REPORTS":"1","TOTAL_TRAN_COUNT":"7","AMOUNT":"53909","BATCH_NO":"255"}'])
        self.assertEqual(resp["TOTAL_TRAN_COUNT"], "7")

    def test_download_status_result_is_not_swallowed(self):
        resp, _, _ = self._run([b'{"STATE":"0","DOWNLOAD_STATUS":"PARAMETER DOWNLOAD SUCCESS"}'])
        self.assertEqual(resp["DOWNLOAD_STATUS"], "PARAMETER DOWNLOAD SUCCESS")

    def test_reprint_bare_success_is_lost_without_the_flag(self):
        # Why bare_result_ok exists: Reprint's documented success reply is a
        # bare {"STATE":"0"}, which the payment rules read as a second ack.
        with self.assertRaises(ValueError) as cm:
            self._run([b'{"STATE":"0","MSG":"ACK"}', b'{"STATE":"0"}'])
        self.assertIn("acknowledged", str(cm.exception))

    def test_reprint_bare_success_with_the_flag(self):
        resp, ack, _ = self._run([b'{"STATE":"0","MSG":"ACK"}', b'{"STATE":"0"}'],
                                 bare_result_ok=True)
        self.assertEqual(resp, {"STATE": "0"})
        self.assertEqual(ack["MSG"], "ACK")

    def test_reprint_bare_success_without_an_ack(self):
        resp, _, _ = self._run([b'{"STATE":"0"}'], bare_result_ok=True)
        self.assertEqual(resp, {"STATE": "0"})

    def test_reprint_failure_is_returned(self):
        resp, _, _ = self._run([b'{"STATE":"-1","ERROR_MSG":" Paper Roll Empty / Not Present"}'],
                               bare_result_ok=True)
        self.assertEqual(resp["STATE"], "-1")

    def test_the_flag_still_skips_both_known_ack_shapes(self):
        for ack in ({"STATE": "0", "MSG": "ACK"},
                    {"EPI": "2501486965", "PAYLOAD STATUS": "PAYLOAD Received Successfully"},
                    {"STATE": "0", "SERIAL_NO": "1", "EPI": "2", "STAN_NO": "1",
                     "MSG": "Payload Request Received"}):
            self.assertTrue(va._is_ack_frame(ack, bare_result_ok=True), ack)

    def test_payments_keep_the_old_bare_ack_rule(self):
        # Without the flag a bare STATE 0 is still an ack, so it can never be
        # handed to Odoo -- which would file it as an approval.
        self.assertTrue(va._is_ack_frame({"STATE": "0"}))
        self.assertTrue(va._is_ack_frame({"STATE": "0", "EPI": "2501486965"}))
        self.assertFalse(va._is_ack_frame({"STATE": "0"}, bare_result_ok=True))


def _pos_never_sent_markers():
    """The phrases valor_payment.js reads as 'the terminal never saw it'."""
    with open(os.path.join(_REPO, "pos_valor_paytech", "static", "src", "js",
                           "valor_payment.js")) as f:
        src = f.read()
    block = src[src.index("const neverSent = ["):]
    block = block[:block.index("];")]
    import re as _re
    return [m.lower() for m in _re.findall(r'"([^"]+)"', block)]


class TcpNotReached(unittest.TestCase):
    """A11 - a TCP failure before anything was sent must be told apart from
    one after: the first moved no money, the second may have charged a card."""

    def _assert_pos_files_it_as_no_money_moved(self, message):
        markers = _pos_never_sent_markers()
        self.assertTrue(any(m in message.lower() for m in markers),
                        "POS would file this as 'outcome unknown': %s" % message)

    def test_refused_says_how_to_fix_it(self):
        port = closed_port()
        with self.assertRaises(va.TerminalNotReached) as cm:
            va._talk_to_terminal("127.0.0.1", port, {"A": "1"}, 2)
        msg = str(cm.exception)
        self.assertIn("refused", msg)
        self.assertIn("Server is Waiting for Transaction", msg)
        self.assertIn("127.0.0.1:%d" % port, msg)
        self._assert_pos_files_it_as_no_money_moved(msg)

    def test_not_reached_is_still_an_oserror(self):
        # Older callers catch OSError; that must keep working.
        self.assertTrue(issubclass(va.TerminalNotReached, OSError))

    def _with_connect_raising(self, exc):
        real = va.socket.socket

        class S(real):
            def connect(self, addr):
                raise exc

        va.socket.socket = S
        self.addCleanup(setattr, va.socket, "socket", real)

    def test_connect_timeout_names_the_ip_and_network(self):
        self._with_connect_raising(va.socket.timeout("timed out"))
        with self.assertRaises(va.TerminalNotReached) as cm:
            va._talk_to_terminal("192.168.1.50", 5000, {"A": "1"}, 2)
        msg = str(cm.exception)
        self.assertIn("no answer within", msg)
        self.assertIn("same network", msg)
        self._assert_pos_files_it_as_no_money_moved(msg)

    def test_unreachable_network(self):
        self._with_connect_raising(OSError(101, "Network is unreachable"))
        with self.assertRaises(va.TerminalNotReached) as cm:
            va._talk_to_terminal("10.9.9.9", 5000, {"A": "1"}, 2)
        self._assert_pos_files_it_as_no_money_moved(str(cm.exception))

    def test_unresolvable_host_name(self):
        with self.assertRaises(va.TerminalNotReached) as cm:
            va._talk_to_terminal("no-such-terminal.invalid", 5000, {"A": "1"}, 2)
        self._assert_pos_files_it_as_no_money_moved(str(cm.exception))

    def test_lock_refusal_is_filed_as_no_money_moved(self):
        lock = va._tcp_lock("127.0.0.1", 1)
        lock.acquire()
        try:
            with self.assertRaises(va.TerminalNotReached) as cm:
                va._talk_to_terminal("127.0.0.1", 1, {"A": "1"}, 2)
        finally:
            lock.release()
        self._assert_pos_files_it_as_no_money_moved(str(cm.exception))

    def test_silence_after_sending_is_not_classed_as_not_reached(self):
        # The terminal took the payload and hung up: the card may be charged.
        term = FakeTcpTerminal([])
        self.addCleanup(term.close)
        with self.assertRaises(ValueError) as cm:
            va._talk_to_terminal("127.0.0.1", term.port, {"A": "1"}, 3)
        self.assertNotIsInstance(cm.exception, va.TerminalNotReached)
        markers = _pos_never_sent_markers()
        self.assertFalse(any(m in str(cm.exception).lower() for m in markers))

    def test_ack_then_hangup_is_not_classed_as_not_reached(self):
        term = FakeTcpTerminal([b'{"STATE":"0","MSG":"ACK"}'])
        self.addCleanup(term.close)
        with self.assertRaises(ValueError) as cm:
            va._talk_to_terminal("127.0.0.1", term.port, {"A": "1"}, 3)
        markers = _pos_never_sent_markers()
        self.assertFalse(any(m in str(cm.exception).lower() for m in markers))


class TcpSingleFlight(unittest.TestCase):
    """A12 - one terminal, one transaction: a double-tapped Send must not put
    a second payload on a terminal that is already waiting for a card."""

    def test_second_payment_is_refused_and_never_connects(self):
        hold = threading.Event()
        term = FakeTcpTerminal([APPROVED], hold=hold)
        self.addCleanup(term.close)
        first = {}

        def run_first():
            first["resp"] = va._talk_to_terminal(
                "127.0.0.1", term.port, {"A": "1"}, 5)[0]

        t = threading.Thread(target=run_first, daemon=True)
        t.start()
        deadline = time.monotonic() + 2
        while term.connections < 1 and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(term.connections, 1)
        try:
            with self.assertRaises(va.TerminalNotReached) as cm:
                va._talk_to_terminal("127.0.0.1", term.port, {"A": "2"}, 5)
            self.assertIn("already running", str(cm.exception))
            self.assertEqual(term.connections, 1, "second payload reached the terminal")
        finally:
            hold.set()
            t.join(5)
        self.assertEqual(first["resp"]["AUTH_RSP_TEXT"], "APPROVE")

    def test_a_different_terminal_is_not_blocked(self):
        hold = threading.Event()
        busy = FakeTcpTerminal([APPROVED], hold=hold)
        free = FakeTcpTerminal([APPROVED])
        self.addCleanup(busy.close)
        self.addCleanup(free.close)
        t = threading.Thread(target=va._talk_to_terminal,
                             args=("127.0.0.1", busy.port, {"A": "1"}, 5), daemon=True)
        t.start()
        try:
            resp, _ = va._talk_to_terminal("127.0.0.1", free.port, {"A": "1"}, 5)
            self.assertEqual(resp["CODE"], "801046")
        finally:
            hold.set()
            t.join(5)

    def test_lock_is_released_after_success_and_after_failure(self):
        term = FakeTcpTerminal([APPROVED])
        self.addCleanup(term.close)
        va._talk_to_terminal("127.0.0.1", term.port, {"A": "1"}, 5)
        dead = closed_port()
        with self.assertRaises(va.TerminalNotReached):
            va._talk_to_terminal("127.0.0.1", dead, {"A": "1"}, 2)
        for port in (term.port, dead):
            lock = va._tcp_lock("127.0.0.1", port)
            self.assertTrue(lock.acquire(blocking=False), "lock leaked on %d" % port)
            lock.release()

    def test_lock_key_ignores_case_and_spaces(self):
        self.assertIs(va._tcp_lock(" Till-1.LOCAL ", 5000),
                      va._tcp_lock("till-1.local", "5000"))


class TcpCheck(unittest.TestCase):
    """A13 - /valor/tcp/check proves this PC can reach the terminal without
    starting anything on it."""

    def test_reachable_terminal_and_nothing_is_sent(self):
        term = FakeTcpTerminal([])
        self.addCleanup(term.close)
        result = va.check_tcp_terminal("127.0.0.1", term.port)
        self.assertTrue(result["ok"])
        self.assertTrue(result["reachable"])
        deadline = time.monotonic() + 2
        while not term.requests and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(term.requests, [b""], "the check sent bytes to the terminal")

    def test_refused_is_reported(self):
        result = va.check_tcp_terminal("127.0.0.1", closed_port())
        self.assertFalse(result["ok"])
        self.assertIs(result["reachable"], False)
        self.assertIn("Could not connect to the terminal", result["error"])

    def test_never_interrupts_a_running_sale(self):
        term = FakeTcpTerminal([])
        self.addCleanup(term.close)
        lock = va._tcp_lock("127.0.0.1", term.port)
        lock.acquire()
        try:
            result = va.check_tcp_terminal("127.0.0.1", term.port)
        finally:
            lock.release()
        self.assertTrue(result["busy"])
        self.assertFalse(result["ok"])
        time.sleep(0.1)
        self.assertEqual(term.connections, 0)


class TcpHttpRoutes(unittest.TestCase):
    """A14 - the TCP endpoints as the POS browser calls them."""

    PORT = 18211

    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", cls.PORT), va.ValorAgentHandler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%d" % cls.PORT

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_port_parsing(self):
        for value in (None, "", 0, "5000", 5000):
            self.assertEqual(va._terminal_port(value), 5000, value)
        self.assertEqual(va._terminal_port("5001"), 5001)
        for value in ("abc", -1, 65536, "5000.5", [5000]):
            self.assertIsNone(va._terminal_port(value), value)

    def test_invalid_port_is_rejected_before_connecting(self):
        for port in ("abc", 70000, -5):
            status, body = post(self.base + "/valor/transact",
                                {"ip": "127.0.0.1", "port": port, "payload": {"A": "1"}})
            self.assertEqual(status, 400, port)
            self.assertIn("Missing or invalid", body["error"])

    def test_sale_end_to_end(self):
        term = FakeTcpTerminal([b'{"STATE":"0","MSG":"ACK"}', APPROVED])
        self.addCleanup(term.close)
        status, body = post(self.base + "/valor/transact",
                            {"ip": "127.0.0.1", "port": term.port,
                             "payload": {"TRAN_MODE": "1", "TRAN_CODE": "1", "AMOUNT": "1250"},
                             "timeout": 5})
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertEqual(body["response"]["TXN_ID"], "10038439743")
        self.assertEqual(body["ack"]["MSG"], "ACK")

    def test_refused_terminal_over_http(self):
        status, body = post(self.base + "/valor/transact",
                            {"ip": "127.0.0.1", "port": closed_port(),
                             "payload": {"A": "1"}, "timeout": 2})
        self.assertEqual(status, 200)
        self.assertFalse(body["ok"])
        self.assertIn("Could not connect to the terminal", body["error"])

    def test_bare_result_ok_is_honoured_over_http(self):
        term = FakeTcpTerminal([b'{"STATE":"0","MSG":"ACK"}', b'{"STATE":"0"}'])
        self.addCleanup(term.close)
        status, body = post(self.base + "/valor/transact",
                            {"ip": "127.0.0.1", "port": term.port,
                             "payload": {"TRAN_MODE": "0", "TRAN_CODE": "11"},
                             "timeout": 5, "bare_result_ok": True})
        self.assertTrue(body["ok"], body)
        self.assertEqual(body["response"], {"STATE": "0"})

    def test_check_by_address_bar(self):
        term = FakeTcpTerminal([])
        self.addCleanup(term.close)
        status, body = get(self.base + "/valor/tcp/check?ip=127.0.0.1&port=%d" % term.port)
        self.assertEqual(status, 200)
        self.assertTrue(body["reachable"])

    def test_check_by_post(self):
        status, body = post(self.base + "/valor/tcp/check",
                            {"ip": "127.0.0.1", "port": closed_port()})
        self.assertEqual(status, 200)
        self.assertIs(body["reachable"], False)

    def test_check_without_an_address(self):
        status, body = get(self.base + "/valor/tcp/check")
        self.assertEqual(status, 400)
        self.assertIn("ip=", body["error"])


class PortExclusivity(unittest.TestCase):
    """A10 - two copies must never both succeed in binding the same port."""

    def test_windows_does_not_get_so_reuseaddr(self):
        # On Windows SO_REUSEADDR lets a SECOND process bind a listening port,
        # and which socket gets a given connection is undefined -- two agents
        # would both appear to start and payments would land arbitrarily.
        import sys as _s
        expected = not _s.platform.startswith("win")
        self.assertEqual(va.ValorAgentServer.allow_reuse_address, expected)

    def test_second_bind_on_the_same_port_fails(self):
        srv = va.ValorAgentServer(("127.0.0.1", 18230), va.ValorAgentHandler)
        try:
            with self.assertRaises(OSError):
                va.ValorAgentServer(("127.0.0.1", 18230), va.ValorAgentHandler)
        finally:
            srv.server_close()

    def test_listens_on_both_loopback_stacks(self):
        # On Windows "localhost" usually resolves to ::1 BEFORE 127.0.0.1, so
        # an IPv4-only agent is reachable at 127.0.0.1 but not at the address
        # every setup guide tells people to type.
        import subprocess
        proc = subprocess.Popen(
            [sys.executable, SRC, "--port", "18232"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 15
            v4 = v6 = None
            while time.monotonic() < deadline:
                try:
                    v4 = get("http://127.0.0.1:18232/valor/ping", timeout=1)[1]
                    v6 = get("http://[::1]:18232/valor/ping", timeout=1)[1]
                    break
                except Exception:
                    time.sleep(0.2)
            self.assertIsNotNone(v4, "IPv4 loopback never answered")
            self.assertIsNotNone(v6, "IPv6 loopback never answered")
            self.assertEqual(v4["service"], "valor-agent")
            self.assertEqual(v6["service"], "valor-agent")
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_exit_code_is_non_zero_when_the_port_is_taken(self):
        # A Scheduled Task, a supervisor or the installer batch needs to be able
        # to tell "listening fine" from "gave up". main() used to return 1 and
        # have it discarded by a bare main() call at module scope.
        import subprocess
        srv = va.ValorAgentServer(("127.0.0.1", 18231), va.ValorAgentHandler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            r = subprocess.run([sys.executable, SRC, "--port", "18231"],
                               capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 1, "must exit non-zero")
            self.assertIn("CANNOT START", r.stderr)
            # And it must NOT hang waiting for an Enter nobody can press.
        finally:
            srv.shutdown()
            srv.server_close()


class HttpRoutes(unittest.TestCase):
    """A9 - the endpoints the POS actually calls."""

    PORT = 18210

    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", cls.PORT), va.ValorAgentHandler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%d" % cls.PORT

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_ping_reports_both_capabilities(self):
        status, body = get(self.base + "/valor/ping")
        self.assertEqual(status, 200)
        self.assertEqual(body["service"], "valor-agent")
        self.assertIn("serial", body)
        self.assertIn("drawer", body, "the POS needs to know if this agent does the drawer")

    def test_drawer_open_is_served_on_the_legacy_path(self):
        # Must stay /open: that is what the POS has always called, so a till
        # switching to the unified agent needs no Odoo change.
        status, body = get(self.base + "/open")
        self.assertEqual(status, 200)
        self.assertIn("success", body)

    def test_drawer_open_alias(self):
        status, _ = get(self.base + "/drawer/open")
        self.assertEqual(status, 200)

    def test_unknown_route_is_404_and_self_identifying(self):
        # 404, NOT a 200 "unknown route" -- that is what made a port collision
        # look like a broken card terminal.
        status, body = get(self.base + "/valor/nonsense")
        self.assertEqual(status, 404)
        self.assertEqual(body["service"], "valor-agent")
        self.assertIs(body["ok"], False)
        self.assertIs(body["success"], False)

    def test_transact_rejects_a_missing_payload(self):
        status, body = post(self.base + "/valor/transact", {"ip": "10.0.0.5"})
        self.assertEqual(status, 400)
        self.assertIn("payload", body["error"])

    def test_tcp_transact_rejects_a_missing_ip(self):
        status, body = post(self.base + "/valor/transact", {"payload": {"A": "1"}})
        self.assertEqual(status, 400)
        self.assertIn("ip", body["error"])

    def test_cors_and_private_network_headers_on_every_reply(self):
        req = urllib.request.Request(self.base + "/valor/ping")
        with urllib.request.urlopen(req, timeout=5) as r:
            self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "*")
            # Without this Chrome silently drops the HTTPS POS -> localhost call.
            self.assertEqual(r.headers.get("Access-Control-Allow-Private-Network"), "true")

    def test_body_without_content_length_is_rejected_cleanly(self):
        req = urllib.request.Request(self.base + "/valor/usb/transact", data=b"",
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                status, body = r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            status, body = e.code, json.loads(e.read().decode())
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
