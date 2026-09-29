# -*- coding: utf-8 -*-
"""TCP connection mode, end to end, with nothing mocked but the terminal.

Each test plays the POS browser: it calls the real Odoo routes, relays the
payload through the REAL counter agent (agent/valor_agent.py, started in this
process), which talks TCP to a fake terminal on a local port. So the payload
Odoo builds is exactly the bytes the terminal receives, and the reply the
terminal sends is exactly what lands in the audit log.
"""
import importlib.util
import json
import os
import re
import socket
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer

from odoo.modules.module import get_module_path
from odoo.tests import HttpCase, tagged

_MODULE = get_module_path('pos_valor_paytech')


def _load_agent():
    spec = importlib.util.spec_from_file_location(
        'valor_agent_under_test',
        os.path.join(_MODULE, 'agent', 'valor_agent.py'))
    agent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(agent)
    return agent


def _never_sent_markers():
    """The phrases the POS reads as 'the terminal never saw the payload'."""
    with open(os.path.join(_MODULE, 'static', 'src', 'js',
                           'valor_payment.js')) as f:
        src = f.read()
    block = src[src.index('const neverSent = ['):]
    return [m.lower() for m in re.findall(r'"([^"]+)"', block[:block.index('];')])]


class FakeTerminal:
    """A Valor terminal showing 'Server is Waiting for Transaction'."""

    def __init__(self, replies=(), hold=None):
        self.replies = list(replies)
        self.hold = hold
        self.connections = 0
        self.requests = []
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(('127.0.0.1', 0))
        self.srv.listen(5)
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                conn, _addr = self.srv.accept()
            except OSError:
                return
            self.connections += 1
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn):
        with conn:
            conn.settimeout(3)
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
        # shutdown() first: close() alone does not wake a thread blocked in
        # accept(), and the port keeps accepting.
        try:
            self.srv.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.srv.close()


def closed_port():
    """A local port with nothing listening on it (connect is refused)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


ACK = b'{"STATE":"0","MSG":"ACK"}'


def _reply(**fields):
    return json.dumps(fields).encode()


APPROVED = _reply(
    STATE='0', TRAN_TYPE='CREDIT', TRAN_METHOD='SALE', AMOUNT='1250',
    AUTH_RSP_TEXT='APPROVE', CODE='801046', MASKED_PAN='3703 **** **** 3576',
    ISSUER='AMEX', ENTRY_MODE='TAP', RRN='123456789012', TRAN_NO='12',
    TXN_ID='10038439743')


@tagged('post_install', '-at_install')
class TestTcpFlow(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.agent = _load_agent()
        cls.agent_srv = ThreadingHTTPServer(('127.0.0.1', 0),
                                            cls.agent.ValorAgentHandler)
        threading.Thread(target=cls.agent_srv.serve_forever, daemon=True).start()
        cls.agent_url = 'http://127.0.0.1:%d' % cls.agent_srv.server_address[1]
        cls.never_sent = _never_sent_markers()

    @classmethod
    def tearDownClass(cls):
        cls.agent_srv.shutdown()
        cls.agent_srv.server_close()
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.terminal = self.env['valor.terminal'].create({
            'name': 'Counter 1 (TCP)',
            'epi': '2501454729',
            'connection_mode': 'local_tcp',
            'local_ip': '127.0.0.1',
            'local_port': 5000,
            'agent_url': self.agent_url,
        })
        self.pm = self._payment_method(self.terminal)
        self.authenticate('admin', 'admin')

    def _payment_method(self, terminal):
        return self.env['pos.payment.method'].create({
            'name': 'Card (%s)' % terminal.name,
            'payment_method_type': 'terminal',
            'use_payment_terminal': 'valor',
            'valor_terminal_id': terminal.id,
        })

    def _fake(self, replies=(), hold=None):
        fake = FakeTerminal(replies, hold)
        self.addCleanup(fake.close)
        self.terminal.local_port = fake.port
        return fake

    # -- the POS browser's side of the conversation -------------------------
    def rpc(self, route, **params):
        return self.make_jsonrpc_request(route, params)

    def agent_post(self, path, body):
        req = urllib.request.Request(
            self.agent_url + path, data=json.dumps(body).encode(),
            headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())

    def relay(self, prep, **extra):
        body = {'ip': prep['ip'], 'port': prep['port'],
                'payload': prep['payload'], 'timeout': 5}
        body.update(extra)
        return self.agent_post('/valor/transact', body)

    def reached_terminal(self, error):
        return not any(m in error.lower() for m in self.never_sent)

    def pay(self, amount, tags=None, pm=None):
        """valor_payment.js send_payment_request -> _runDirect, step by step."""
        pm = pm or self.pm
        prep = self.rpc('/pos_valor/publish', payment_method_id=pm.id,
                        amount=amount, tran_mode='1',
                        tran_code='5' if amount < 0 else '1',
                        tags=tags or {}, pos_order_uid='Order 0001-001-0001')
        self.assertTrue(prep['success'], prep)
        agent = self.relay(prep)
        if not agent['ok']:
            self.rpc('/pos_valor/local/fail', req_txn_id=prep['req_txn_id'],
                     reason=agent['error'],
                     reached_terminal=self.reached_terminal(agent['error']))
            return prep, agent, None
        rec = self.rpc('/pos_valor/local/record', payment_method_id=pm.id,
                       req_txn_id=prep['req_txn_id'], response=agent['response'])
        return prep, agent, rec

    def txn(self, prep):
        return self.env['valor.transaction'].search(
            [('req_txn_id', '=', prep['req_txn_id'])])

    # -- payments -------------------------------------------------------------
    def test_approved_sale(self):
        fake = self._fake([ACK, APPROVED])
        prep, agent, rec = self.pay(12.50)
        self.assertEqual(prep['mode'], 'local')
        self.assertEqual((prep['ip'], prep['port'], prep['agent_url']),
                         ('127.0.0.1', fake.port, self.agent_url))
        # Exactly the bare device JSON: no cloud credentials, no framing.
        self.assertEqual(prep['payload'],
                         {'TRAN_MODE': '1', 'TRAN_CODE': '1', 'AMOUNT': '1250'})
        self.assertEqual(fake.requests,
                         [b'{"TRAN_MODE":"1","TRAN_CODE":"1","AMOUNT":"1250"}'])
        self.assertEqual(agent['ack'], {'STATE': '0', 'MSG': 'ACK'})
        self.assertEqual(rec['state'], 'approved')
        norm = rec['normalized']
        self.assertEqual((norm['card_brand'], norm['auth_code'], norm['txn_id']),
                         ('AMEX', '801046', '10038439743'))
        txn = self.txn(prep)
        self.assertRecordValues(txn, [{
            'state': 'approved', 'txn_type': 'sale', 'amount': 12.50,
            'txn_id': '10038439743', 'approval_code': '801046',
            'card_brand': 'AMEX', 'pan_masked': '3703 **** **** 3576',
            'rrn': '123456789012', 'terminal_id': self.terminal.id,
        }])
        self.assertEqual(json.loads(txn.request_payload)['mode'], 'local_tcp')

    def test_refund_sends_a_positive_amount_with_refund_code(self):
        fake = self._fake([_reply(STATE='0', TRAN_METHOD='REFUND', AMOUNT='1250',
                                  AUTH_RSP_TEXT='APPROVE', CODE='000123')])
        prep, _agent, rec = self.pay(-12.50)
        self.assertEqual(json.loads(fake.requests[0]),
                         {'TRAN_MODE': '1', 'TRAN_CODE': '5', 'AMOUNT': '1250'})
        self.assertEqual(rec['state'], 'approved')
        self.assertRecordValues(self.txn(prep), [{'txn_type': 'refund',
                                                  'amount': 12.50}])

    def test_payment_method_options_reach_the_terminal(self):
        fake = self._fake([_reply(STATE='0', AMOUNT='1250', TIP_AMOUNT='300',
                                  AUTH_RSP_TEXT='APPROVE')])
        _prep, _agent, rec = self.pay(12.50, tags={
            'TIP_ENTRY': '1', 'TIP_EDITABLE': '0', 'SIGNATURE': '1',
            'PAPER_RECEIPT': '2'})
        self.assertEqual(json.loads(fake.requests[0]), {
            'TRAN_MODE': '1', 'TRAN_CODE': '1', 'AMOUNT': '1250',
            'TIP_ENTRY': '1', 'TIP_EDITABLE': '0', 'SIGNATURE': '1',
            'PAPER_RECEIPT': '2'})
        self.assertEqual(rec['normalized']['tip_amount'], 3.0)

    def test_declined(self):
        self._fake([ACK, _reply(STATE='0', TRAN_TYPE='CREDIT',
                                AUTH_RSP_TEXT='DECLINE', CODE='05')])
        prep, _agent, rec = self.pay(12.50)
        self.assertEqual(rec['state'], 'declined')
        self.assertEqual(self.txn(prep).state, 'declined')

    def test_cancelled_or_timed_out_on_the_terminal(self):
        self._fake([ACK, _reply(STATE='-1', ERROR_CODE='V0005',
                                ERROR_MSG='Transaction Timeout/Cancelled')])
        prep, _agent, rec = self.pay(12.50)
        self.assertEqual(rec['state'], 'error')
        self.assertRecordValues(self.txn(prep), [{
            'state': 'error', 'error_message': 'Transaction Timeout/Cancelled'}])

    def test_partial_approval(self):
        self._fake([_reply(STATE='0', PARTIAL='1', AMOUNT='2000',
                           AMOUNT_DUE='3000', AUTH_RSP_TEXT='APPROVE')])
        prep, _agent, rec = self.pay(50.00)
        self.assertEqual(rec['state'], 'partial')
        self.assertEqual(rec['normalized']['amount'], 20.0)
        self.assertRecordValues(self.txn(prep), [{
            'state': 'partial', 'is_partial_approve': True,
            'partial_amount': 20.0}])

    def test_terminal_not_listening_is_filed_as_no_money_moved(self):
        self.terminal.local_port = closed_port()   # switched off: refused
        prep, agent, rec = self.pay(12.50)
        self.assertIsNone(rec)
        self.assertIn('Could not connect to the terminal', agent['error'])
        self.assertIn('Server is Waiting for Transaction', agent['error'])
        txn = self.txn(prep)
        self.assertEqual(txn.state, 'error')
        self.assertTrue(txn.error_message.startswith('Could not connect'))

    def test_ack_then_silence_is_filed_as_outcome_unknown(self):
        self._fake([ACK])                 # took the payload, then hung up
        prep, agent, rec = self.pay(12.50)
        self.assertIsNone(rec)
        self.assertIn('acknowledged', agent['error'])
        self.assertEqual(self.txn(prep).state, 'timeout',
                         'the card may have been charged')

    def test_late_failure_report_never_overwrites_an_approval(self):
        self._fake([APPROVED])
        prep, _agent, _rec = self.pay(12.50)
        res = self.rpc('/pos_valor/local/fail', req_txn_id=prep['req_txn_id'],
                       reason='late', reached_terminal=False)
        self.assertTrue(res['unchanged'])
        self.assertEqual(self.txn(prep).state, 'approved')

    def test_double_send_puts_one_payload_on_the_terminal(self):
        hold = threading.Event()
        fake = self._fake([APPROVED], hold=hold)
        first = self.rpc('/pos_valor/publish', payment_method_id=self.pm.id,
                         amount=12.50, tran_mode='1', tran_code='1', tags={})
        result = {}
        worker = threading.Thread(
            target=lambda: result.update(agent=self.relay(first)), daemon=True)
        worker.start()
        deadline = time.monotonic() + 3
        while fake.connections < 1 and time.monotonic() < deadline:
            time.sleep(0.01)
        try:
            prep, agent, rec = self.pay(12.50)       # the second tap
        finally:
            hold.set()
            worker.join(10)
        self.assertIsNone(rec)
        self.assertIn('already running', agent['error'])
        self.assertEqual(self.txn(prep).state, 'error')
        self.assertEqual(fake.connections, 1)
        self.assertTrue(result['agent']['ok'])

    def test_cancel_and_void_are_refused_without_calling_the_cloud(self):
        # No APP ID/Key exist in this database: reaching the cloud client
        # would fail with a credentials error instead of this answer.
        for route, params in (('/pos_valor/cancel', {'req_txn_id': 'X'}),
                              ('/pos_valor/void', {'req_txn_id': 'X'})):
            res = self.rpc(route, payment_method_id=self.pm.id, **params)
            self.assertFalse(res['success'])
            self.assertTrue(res['local'], route)

    def test_non_json_reply_is_rejected(self):
        self._fake()
        prep = self.rpc('/pos_valor/publish', payment_method_id=self.pm.id,
                        amount=1.0, tran_mode='1', tran_code='1', tags={})
        res = self.rpc('/pos_valor/local/record', payment_method_id=self.pm.id,
                       req_txn_id=prep['req_txn_id'], response='<html>')
        self.assertFalse(res['success'])

    # -- other modes are untouched ---------------------------------------------
    def test_cloud_terminal_still_goes_to_the_cloud(self):
        cloud = self.env['valor.terminal'].create({
            'name': 'Cloud', 'epi': '2501486965', 'connection_mode': 'cloud'})
        pm = self._payment_method(cloud)
        res = self.rpc('/pos_valor/publish', payment_method_id=pm.id,
                       amount=1.0, tran_mode='1', tran_code='1', tags={})
        self.assertFalse(res['success'])
        self.assertIn('credentials are not configured', res['error'])
        menu = self.rpc('/pos_valor/menu/run', terminal_id=cloud.id,
                        op='settlement')
        self.assertFalse(menu.get('direct'))
        self.assertIn('credentials are not configured', menu['error'])

    def test_usb_terminal_is_unchanged(self):
        usb = self.env['valor.terminal'].create({
            'name': 'USB', 'epi': '2501486966', 'connection_mode': 'usb'})
        pm = self._payment_method(usb)
        res = self.rpc('/pos_valor/publish', payment_method_id=pm.id,
                       amount=12.50, tran_mode='1', tran_code='1', tags={})
        self.assertEqual(res['mode'], 'usb')
        self.assertEqual((res['serial_port'], res['baud']), (None, 9600))
        self.assertEqual(res['payload'],
                         {'TRAN_MODE': '1', 'TRAN_CODE': '1', 'AMOUNT': '1250'})
        self.assertNotIn('ip', res)
        # The POS menu for a USB terminal still takes the cloud path.
        menu = self.rpc('/pos_valor/menu/run', terminal_id=usb.id,
                        op='settlement')
        self.assertFalse(menu.get('direct'))

    # -- Valor Terminal menu -----------------------------------------------------
    def menu(self, op, **params):
        return self.rpc('/pos_valor/menu/run', terminal_id=self.terminal.id,
                        op=op, **params)

    def menu_record(self, op, prep, response):
        return self.rpc('/pos_valor/menu/local_record',
                        terminal_id=self.terminal.id, op=op,
                        req_txn_id=prep['req_txn_id'], response=response)

    def test_menu_card_op_payloads(self):
        cases = {
            ('credit_sale', 5, None): ({'TRAN_MODE': '1', 'TRAN_CODE': '1', 'AMOUNT': '500'}, 'sale'),
            ('debit_refund', 5, None): ({'TRAN_MODE': '2', 'TRAN_CODE': '5', 'AMOUNT': '500'}, 'refund'),
            ('preauth', 20, None): ({'TRAN_MODE': '1', 'TRAN_CODE': '3', 'AMOUNT': '2000'}, 'auth'),
            ('void', None, '12'): ({'TRAN_MODE': '0', 'TRAN_CODE': '2', 'TRAN_NO': '12'}, 'void'),
            ('ticket', 10, '12'): ({'TRAN_MODE': '0', 'TRAN_CODE': '4', 'AMOUNT': '1000', 'TRAN_NO': '12'}, 'sale'),
            ('tip_adjust', 3, '12'): ({'TRAN_MODE': '0', 'TRAN_CODE': '20', 'TIP_AMOUNT': '300', 'TRAN_NO': '12'}, 'sale'),
            ('ebt_food_balance', None, None): ({'TRAN_MODE': '3', 'TRAN_CODE': '8'}, 'sale'),
            ('ebt_withdrawal', 40, None): ({'TRAN_MODE': '4', 'TRAN_CODE': '44', 'AMOUNT': '4000'}, 'sale'),
            ('gift_balance', None, None): ({'TRAN_MODE': '5', 'TRAN_CODE': '38'}, 'sale'),
            ('gift_add_value', 25, None): ({'TRAN_MODE': '5', 'TRAN_CODE': '51', 'AMOUNT': '2500'}, 'sale'),
        }
        for (op, amount, tran_no), (payload, txn_type) in cases.items():
            with self.subTest(op=op):
                prep = self.menu(op, amount=amount, tran_no=tran_no)
                self.assertTrue(prep['direct'])
                self.assertEqual(prep['payload'], payload)
                self.assertEqual((prep['ip'], prep['port']),
                                 ('127.0.0.1', 5000))
                self.assertFalse(prep['polls'])
                self.assertRecordValues(self.txn(prep), [{
                    'state': 'sent', 'txn_type': txn_type}])

    def test_menu_housekeeping_payloads(self):
        cases = {
            'settlement': {'TRAN_MODE': '0', 'TRAN_CODE': '9', 'SETTLE_CONFIRMATION': '1'},
            'reprint': {'TRAN_MODE': '0', 'TRAN_CODE': '11'},
            'report_open': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '1'},
            'report_close': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '2'},
            'report_detail': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '3'},
            'report_tip': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '4'},
            'param_download': {'DOWNLOAD_TAG': '11'},
            'app_download': {'DOWNLOAD_TAG': '10'},
        }
        before = self.env['valor.transaction'].search_count([])
        for op, payload in cases.items():
            with self.subTest(op=op):
                prep = self.menu(op)
                self.assertTrue(prep['direct'])
                self.assertEqual(prep['payload'], payload)
                self.assertFalse(prep['req_txn_id'])
                self.assertEqual(prep['bare_result_ok'], op == 'reprint')
        self.assertEqual(self.env['valor.transaction'].search_count([]), before)

    def test_menu_device_status_is_a_reachability_check(self):
        prep = self.menu('device_status')
        self.assertTrue(prep['direct'] and prep['check'])
        self.assertNotIn('payload', prep)

    def test_menu_unknown_op(self):
        res = self.menu('launch_rocket')
        self.assertFalse(res['success'])

    def test_menu_cancel_is_refused(self):
        res = self.rpc('/pos_valor/menu/cancel', terminal_id=self.terminal.id,
                       req_txn_id='X')
        self.assertTrue(res['local'])

    def test_menu_void_end_to_end(self):
        fake = self._fake([ACK, _reply(STATE='0', TRAN_METHOD='VOID',
                                       TRAN_NO='12', AMOUNT='1250',
                                       AUTH_RSP_TEXT='APPROVE', CODE='000111')])
        prep = self.menu('void', tran_no='12')
        agent = self.relay(prep)
        self.assertEqual(json.loads(fake.requests[0]),
                         {'TRAN_MODE': '0', 'TRAN_CODE': '2', 'TRAN_NO': '12'})
        rec = self.menu_record('void', prep, agent['response'])
        self.assertEqual(rec['state'], 'approved')
        # CODE is the approval code here, not a switch response code.
        self.assertEqual(rec['message'], '')
        self.assertRecordValues(self.txn(prep), [{'txn_type': 'void',
                                                  'state': 'approved'}])

    def test_menu_settlement_end_to_end(self):
        self._fake([ACK, _reply(STATE='0', AMOUNT='10000', BATCH_NO='1',
                                TOTAL_TRAN_COUNT='3', DATE='11032021 15:00:00')])
        prep = self.menu('settlement')
        rec = self.menu_record('settlement', prep, self.relay(prep)['response'])
        self.assertEqual(rec['state'], 'approved')
        self.assertEqual(rec['normalized']['batch_no'], '1')

    def test_menu_decline_explains_itself(self):
        self._fake([ACK, _reply(STATE='0', TRAN_TYPE='CREDIT',
                                AUTH_RSP_TEXT='DECLINE', CODE='05')])
        prep = self.menu('credit_sale', amount=5)
        rec = self.menu_record('credit_sale', prep,
                               self.relay(prep)['response'])
        self.assertEqual((rec['state'], rec['message']),
                         ('declined', 'Do not honor'))

    def test_menu_settlement_failure(self):
        self._fake([_reply(STATE='-1', ERROR_MSG='No Transaction to Settle')])
        prep = self.menu('settlement')
        rec = self.menu_record('settlement', prep, self.relay(prep)['response'])
        self.assertEqual(rec['state'], 'error')
        self.assertEqual(rec['message'], 'No Transaction to Settle')

    def test_menu_reprint_bare_success(self):
        self._fake([ACK, b'{"STATE":"0"}'])
        prep = self.menu('reprint')
        agent = self.relay(prep, bare_result_ok=prep['bare_result_ok'])
        self.assertTrue(agent['ok'], agent)
        rec = self.menu_record('reprint', prep, agent['response'])
        self.assertEqual(rec['state'], 'approved')

    def test_menu_download_failure_message(self):
        self._fake([_reply(STATE='-1', DOWNLOAD_STATUS='PARAMETER DISABLED')])
        prep = self.menu('param_download')
        rec = self.menu_record('param_download', prep,
                               self.relay(prep)['response'])
        self.assertEqual((rec['state'], rec['message']),
                         ('error', 'PARAMETER DISABLED'))

    def test_menu_gift_balance_end_to_end(self):
        self._fake([ACK, _reply(STATE='0', TRAN_METHOD='BALANCE',
                                GIFT_BAL_AMOUNT='65000')])
        prep = self.menu('gift_balance')
        rec = self.menu_record('gift_balance', prep,
                               self.relay(prep)['response'])
        self.assertEqual(rec['state'], 'approved')
        self.assertEqual(rec['response']['GIFT_BAL_AMOUNT'], '65000')

    def test_menu_check_through_the_agent(self):
        fake = self._fake()
        res = self.agent_post('/valor/tcp/check',
                              {'ip': '127.0.0.1', 'port': fake.port})
        self.assertTrue(res['reachable'])
        deadline = time.monotonic() + 2
        while not fake.requests and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertEqual(fake.requests, [b''], 'the check sent bytes')
        res = self.agent_post('/valor/tcp/check',
                              {'ip': '127.0.0.1', 'port': closed_port()})
        self.assertFalse(res['reachable'])
        self.assertIn('Could not connect to the terminal', res['error'])
