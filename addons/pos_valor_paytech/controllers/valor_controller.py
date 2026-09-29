# -*- coding: utf-8 -*-
"""
HTTP endpoints that the POS frontend (JS) calls.

The POS browser cannot directly hit Valor (CORS + credentials must stay
server-side). Instead it calls these Odoo endpoints, and Odoo proxies
to Valor with the configured credentials.
"""
import json
import logging

from odoo import _, fields, http
from odoo.http import request

from ..services.valor_client import ValorClient

_logger = logging.getLogger(__name__)


class ValorController(http.Controller):

    # TRAN_CODE -> audit-log txn_type
    _TXN_TYPE_BY_CODE = {
        '1': 'sale',
        '5': 'refund',
        '2': 'void',
        '3': 'auth',
    }

    @http.route('/pos_valor/publish', type='json', auth='user',
                methods=['POST'])
    def publish(self, payment_method_id, amount, tran_mode='1', tran_code='1',
                tags=None, tran_no=None, pos_order_uid=None,
                invoice_number=None):
        """
        Start a transaction on the terminal linked to this payment method.

        Generic over the full Valor vocabulary: the POS driver passes the
        (TRAN_MODE, TRAN_CODE) it derived from the payment method's mode and
        the sign of the amount (sale vs refund), plus any request tags
        (tip entry, receipt mode, signature, cashback, ...).

        Called by the POS PaymentInterface when the cashier sends the payment.
        """
        env = request.env
        pm = env['pos.payment.method'].browse(int(payment_method_id))
        if not pm.exists() or pm.use_payment_terminal != 'valor':
            return {'success': False, 'error': 'Invalid payment method'}
        if not pm.valor_terminal_id:
            return {'success': False,
                    'error': 'No Valor terminal linked to this payment method'}

        terminal = pm.valor_terminal_id
        # Amount is always sent to the terminal as a positive value; the
        # TRAN_CODE (sale vs refund) carries the direction.
        abs_amount = abs(float(amount or 0.0))

        # --- Direct (Local TCP / USB) mode ------------------------------
        # The Odoo server can't reach the store LAN or the counter PC's USB
        # port, so instead of calling Valor we build the bare device payload
        # and hand it + the terminal's connection info back to the POS, which
        # relays it through the local bridge agent. The result comes back to
        # /pos_valor/local/record.
        if terminal.is_direct():
            return self._publish_direct(
                terminal, abs_amount, tran_mode, tran_code, tags, tran_no,
                pos_order_uid)

        try:
            client = terminal._get_client()
            req_txn_id = client.new_req_txn_id()
            response = client.transact(
                tran_mode=str(tran_mode),
                tran_code=str(tran_code),
                amount=abs_amount if abs_amount else None,
                req_txn_id=req_txn_id,
                tran_no=tran_no,
                tags=tags or {},
            )
            # Create the audit-log record in 'sent' state
            txn = env['valor.transaction'].create({
                'terminal_id': terminal.id,
                'req_txn_id': req_txn_id,
                'amount': abs_amount,
                'state': 'sent',
                'txn_type': self._TXN_TYPE_BY_CODE.get(str(tran_code), 'sale'),
                'sent_at': fields.Datetime.now(),
                'request_payload': json.dumps({
                    'amount': amount,
                    'tran_mode': str(tran_mode),
                    'tran_code': str(tran_code),
                    'tags': tags or {},
                    'pos_order_uid': pos_order_uid,
                }),
                'response_payload': str(response),
            })
            return {
                'success': True,
                'req_txn_id': req_txn_id,
                'transaction_id': txn.id,
                'response': response,
            }
        except Exception as e:
            _logger.exception("Valor publish failed")
            return {'success': False, 'error': str(e)}

    @staticmethod
    def _build_device_payload(tran_mode, tran_code, amount, tags, tran_no):
        """Assemble the bare device JSON a Local (TCP:5000) terminal expects.

        No appid/appkey/epi — that auth is only for the cloud wrapper. Also no
        REQ_TXN_ID: the local exchange is a single synchronous round-trip, so
        there's nothing to correlate on the device side (we keep our own
        req_txn_id for the audit log).
        """
        inner = {'TRAN_MODE': str(tran_mode), 'TRAN_CODE': str(tran_code)}
        if amount:
            inner['AMOUNT'] = ValorClient._amount_cents(amount)
        if tran_no:
            inner['TRAN_NO'] = str(tran_no)
        for key, val in (tags or {}).items():
            if val is not None:
                inner[key] = str(val)
        return inner

    def _publish_direct(self, terminal, abs_amount, tran_mode, tran_code, tags,
                        tran_no, pos_order_uid):
        """Prepare a direct-mode (Local TCP / USB) transaction: build the
        payload, log it 'sent', and return the transport + connection info for
        the POS to relay via the bridge agent."""
        env = request.env
        try:
            usb = terminal.is_usb()
            req_txn_id = ValorClient.new_req_txn_id()
            payload = self._build_device_payload(
                tran_mode, tran_code,
                abs_amount if abs_amount else None, tags, tran_no)
            txn = env['valor.transaction'].create({
                'terminal_id': terminal.id,
                'req_txn_id': req_txn_id,
                'amount': abs_amount,
                'state': 'sent',
                'txn_type': self._TXN_TYPE_BY_CODE.get(str(tran_code), 'sale'),
                'sent_at': fields.Datetime.now(),
                'request_payload': json.dumps({
                    'mode': 'usb' if usb else 'local_tcp',
                    'payload': payload,
                    'pos_order_uid': pos_order_uid,
                }),
            })
            result = {
                'success': True,
                'mode': 'usb' if usb else 'local',
                'req_txn_id': req_txn_id,
                'transaction_id': txn.id,
                'payload': payload,
            }
            if usb:
                conn = terminal._usb_conn()
                result.update({
                    'agent_url': conn['agent_url'],
                    'serial_port': conn['serial_port'],   # None => auto-detect
                    'baud': conn['baud'],
                })
            else:
                conn = terminal._local_conn()
                result.update({
                    'agent_url': conn['agent_url'],
                    'ip': conn['ip'],
                    'port': conn['port'],
                })
            return result
        except Exception as e:
            _logger.exception("Valor direct publish failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/local/record', type='json', auth='user',
                methods=['POST'])
    def local_record(self, payment_method_id, req_txn_id, response,
                     amount=None):
        """Record the raw device reply the POS got back from the bridge agent.

        Mirrors /pos_valor/status for local mode: normalizes the device JSON,
        updates the audit record, and returns the flattened result the POS
        driver consumes (same shape as the cloud status reply).
        """
        env = request.env
        pm = env['pos.payment.method'].browse(int(payment_method_id))
        terminal = pm.valor_terminal_id
        if not terminal:
            return {'success': False, 'error': 'No terminal'}

        # `response` must be a dict (the device JSON). Guard against the agent
        # handing back a string on odd terminals.
        if isinstance(response, str):
            try:
                response = json.loads(response)
            except ValueError:
                return {'success': False,
                        'error': 'Terminal returned a non-JSON response'}
        if not isinstance(response, dict):
            return {'success': False, 'error': 'Invalid terminal response'}

        try:
            existing = env['valor.transaction'].search(
                [('req_txn_id', '=', req_txn_id)], limit=1)
            known_amount = existing.amount if existing else abs(
                float(amount or 0.0))
            txn = env['valor.transaction']._from_response(
                response, terminal, req_txn_id, known_amount, local=True)
            return {
                'success': True,
                'response': response,
                'normalized': ValorClient.normalize_response(response),
                'state': txn.state if txn else 'unknown',
                'transaction_id': txn.id if txn else False,
            }
        except Exception as e:
            _logger.exception("Valor local record failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/local/fail', type='json', auth='user',
                methods=['POST'])
    def local_fail(self, req_txn_id, reason='', reached_terminal=False):
        """Close out a direct-mode attempt that never produced a device reply.

        _publish_direct logs the transaction 'sent' before the browser has even
        spoken to the bridge agent, and none of the POS failure paths reported
        back — so every failed attempt left a row stuck at 'sent' forever. A
        cashier retrying five times during the port collision produced five
        audit rows showing money the processor had never heard of, and support
        could not tell them from a genuinely in-flight sale.

        The distinction that matters is whether the TERMINAL saw the payload:

        * ``reached_terminal=False`` -- the POS could not reach the agent at
          all (agent down, wrong program on the port, HTTP error). The terminal
          never received anything, so no money moved: 'error'.
        * ``reached_terminal=True``  -- the agent talked to the terminal but no
          usable answer came back. The card MAY have been charged. That is
          'timeout', which means "outcome unknown, check the terminal", and it
          must never be quietly filed as a clean failure.

        Deliberately refuses to touch a row that has already reached a real
        outcome: a late-arriving failure report must not overwrite an approval.
        """
        env = request.env
        if not req_txn_id:
            return {'success': False, 'error': 'Missing req_txn_id'}
        try:
            txn = env['valor.transaction'].search(
                [('req_txn_id', '=', req_txn_id)], limit=1)
            if not txn:
                return {'success': False, 'error': 'Unknown transaction'}
            if txn.state not in ('draft', 'sent'):
                # Already resolved -- leave it alone.
                return {'success': True, 'state': txn.state,
                        'unchanged': True}
            txn.write({
                'state': 'timeout' if reached_terminal else 'error',
                'error_message': (reason or '')[:255],
                'completed_at': fields.Datetime.now(),
            })
            return {'success': True, 'state': txn.state}
        except Exception as e:
            _logger.exception("Valor local fail report failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/status', type='json', auth='user',
                methods=['POST'])
    def status(self, payment_method_id, req_txn_id):
        """Poll the status of a published transaction."""
        env = request.env
        pm = env['pos.payment.method'].browse(int(payment_method_id))
        terminal = pm.valor_terminal_id
        if not terminal:
            return {'success': False, 'error': 'No terminal'}

        try:
            client = terminal._get_client()
            response = client.status(req_txn_id)

            # Find the transaction we created in publish() and update it
            txn = env['valor.transaction'].search(
                [('req_txn_id', '=', req_txn_id)], limit=1)
            if txn:
                txn = env['valor.transaction']._from_response(
                    response, terminal, req_txn_id, txn.amount,
                )

            return {
                'success': True,
                'response': response,
                'normalized': ValorClient.normalize_response(response),
                'state': txn.state if txn else 'unknown',
                'transaction_id': txn.id if txn else False,
            }
        except Exception as e:
            _logger.exception("Valor status failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/cancel', type='json', auth='user',
                methods=['POST'])
    def cancel(self, payment_method_id, req_txn_id):
        """Cancel an in-flight transaction."""
        env = request.env
        pm = env['pos.payment.method'].browse(int(payment_method_id))
        terminal = pm.valor_terminal_id
        if not terminal:
            return {'success': False, 'error': 'No terminal'}

        # A direct (Local TCP / USB) transaction runs entirely on the terminal
        # via the counter agent — the cloud has no record of it, so a cloud
        # cancel is meaningless (and would try to build a cloud client that a
        # direct-only terminal usually has no credentials for). Refuse clearly
        # so callers never mistake a no-op for a real cancellation.
        if terminal.is_direct():
            return {'success': False, 'local': True,
                    'error': _("Direct (Local/USB) terminal — cancel or void "
                               "on the terminal keypad; it can't be cancelled "
                               "remotely.")}

        try:
            client = terminal._get_client()
            response = client.cancel(req_txn_id)
            txn = env['valor.transaction'].search(
                [('req_txn_id', '=', req_txn_id)], limit=1)
            if txn:
                txn.state = 'cancelled'
            return {'success': True, 'response': response}
        except Exception as e:
            _logger.exception("Valor cancel failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/void', type='json', auth='user',
                methods=['POST'])
    def void(self, payment_method_id, tran_no=None, req_txn_id=None):
        """Void/reverse a completed (un-settled) transaction.

        Used by the POS when a 'done' Valor payment line is removed. Unlike
        /cancel (which aborts an in-flight prompt), this is a FETCH/VOID
        against an existing terminal transaction referenced by TRAN_NO.
        """
        env = request.env
        pm = env['pos.payment.method'].browse(int(payment_method_id))
        terminal = pm.valor_terminal_id
        if not terminal:
            return {'success': False, 'error': 'No terminal'}

        # A direct (Local TCP / USB) terminal can't be reached from the server
        # for a remote void. Voiding must be run on the terminal itself (or as a
        # fresh refund at the counter), so tell the POS instead of failing on
        # the cloud client.
        if terminal.is_direct():
            return {'success': False, 'local': True,
                    'error': _("This is a direct (Local/USB) terminal — void "
                               "the transaction on the terminal keypad; it "
                               "can't be reversed remotely.")}

        # Resolve TRAN_NO from the original transaction if only req_txn_id given
        orig = None
        if req_txn_id:
            orig = env['valor.transaction'].search(
                [('req_txn_id', '=', req_txn_id)], limit=1)
            if orig and not tran_no:
                tran_no = orig.txn_id
        try:
            client = terminal._get_client()
            void_req_id = client.new_req_txn_id()
            response = client.void(tran_no=tran_no, req_txn_id=void_req_id)
            approved = str(response.get('error_no')) == 'S00'
            if orig and approved:
                orig.state = 'voided'
            return {'success': True, 'approved': approved,
                    'response': response}
        except Exception as e:
            _logger.exception("Valor void failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/device_status', type='json', auth='user',
                methods=['POST'])
    def device_status(self, terminal_id):
        """Check if a terminal is online."""
        env = request.env
        terminal = env['valor.terminal'].browse(int(terminal_id))
        if not terminal.exists():
            return {'success': False, 'error': 'Terminal not found'}
        try:
            terminal.action_check_status()
            return {
                'success': True,
                'state': terminal.state,
                'last_seen': str(terminal.last_seen) if terminal.last_seen else False,
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

    # ======================================================================
    # POS "Valor Terminal" menu — exposes the FULL Valor feature set in the
    # POS screen (not just the per-payment-line sale flow). Each menu action
    # is a (TRAN_MODE, TRAN_CODE) pair the cashier can run directly on the
    # device, plus the batch/housekeeping operations.
    # ======================================================================

    # Card-present operations: op -> (TRAN_MODE, TRAN_CODE, audit txn_type).
    # These are published to the device and polled via /pos_valor/menu/poll,
    # exactly like the normal sale flow.
    _MENU_CARD_OPS = {
        'credit_sale':      ('1', '1', 'sale'),
        'debit_sale':       ('2', '1', 'sale'),
        'gift_sale':        ('5', '1', 'sale'),
        'ebt_food_sale':    ('3', '1', 'sale'),
        'ebt_cash_sale':    ('4', '1', 'sale'),
        'cash_sale':        ('6', '1', 'sale'),
        'credit_refund':    ('1', '5', 'refund'),
        'debit_refund':     ('2', '5', 'refund'),
        'ebt_food_refund':  ('3', '5', 'refund'),
        'cash_refund':      ('6', '5', 'refund'),
        'preauth':          ('1', '3', 'auth'),
        'ticket':           ('0', '4', 'sale'),    # + tran_no
        'void':             ('0', '2', 'void'),    # tran_no only
        'tip_adjust':       ('0', '20', 'sale'),   # amount = tip, + tran_no
        'ebt_food_balance': ('3', '8', 'sale'),
        'ebt_cash_balance': ('4', '8', 'sale'),
        'ebt_withdrawal':   ('4', '44', 'sale'),
        'gift_activation':  ('5', '49', 'sale'),
        'gift_deactivation': ('5', '50', 'sale'),
        'gift_add_value':   ('5', '51', 'sale'),
        'gift_balance':     ('5', '38', 'sale'),
    }

    # Immediate batch / housekeeping operations (single wrapper ack, no poll).
    _MENU_IMMEDIATE_OPS = {
        'device_status', 'settlement', 'reprint',
        'report_open', 'report_close', 'report_detail', 'report_tip',
        'param_download', 'app_download',
    }

    @http.route('/pos_valor/menu/terminals', type='json', auth='user',
                methods=['POST'])
    def menu_terminals(self, config_id=None):
        """List the Valor terminals available from this POS configuration.

        Resolves terminals linked to the config's Valor payment methods, and
        falls back to all active terminals so the menu still works on a POS
        that has no Valor payment method configured yet.
        """
        env = request.env
        terminals = env['valor.terminal']
        if config_id:
            config = env['pos.config'].browse(int(config_id))
            if config.exists():
                for pm in config.payment_method_ids:
                    if (pm.use_payment_terminal == 'valor'
                            and pm.valor_terminal_id):
                        terminals |= pm.valor_terminal_id
        if not terminals:
            terminals = env['valor.terminal'].search([('active', '=', True)])
        return {
            'success': True,
            'terminals': [{
                'id': t.id, 'name': t.name, 'epi': t.epi, 'state': t.state,
            } for t in terminals],
        }

    @http.route('/pos_valor/menu/run', type='json', auth='user',
                methods=['POST'])
    def menu_run(self, terminal_id, op, amount=None, tran_no=None):
        """Run any Valor terminal operation selected from the POS menu."""
        env = request.env
        terminal = env['valor.terminal'].browse(int(terminal_id))
        if not terminal.exists():
            return {'success': False, 'error': _('Terminal not found')}
        # A TCP terminal listens on the store network, not on Valor Connect,
        # so a cloud publish never reaches it. Hand the POS the device payload
        # to relay through the counter agent instead.
        if terminal.is_local():
            return self._menu_run_direct(terminal, op, amount, tran_no)
        try:
            client = terminal._get_client()
        except Exception as e:
            return {'success': False, 'error': str(e)}

        if op in self._MENU_IMMEDIATE_OPS:
            try:
                return self._run_immediate(terminal, client, op)
            except Exception as e:
                _logger.exception("Valor menu immediate op %s failed", op)
                return {'success': False, 'error': str(e)}

        combo = self._MENU_CARD_OPS.get(op)
        if not combo:
            return {'success': False, 'error': _('Unknown operation: %s') % op}
        tran_mode, tran_code, txn_type = combo

        try:
            req_txn_id = client.new_req_txn_id()
            tags = {}
            amt = float(amount) if amount not in (None, '', False) else None
            # Tip adjustment carries the value in the TIP_AMOUNT tag, not AMOUNT.
            if op == 'tip_adjust':
                tags['TIP_AMOUNT'] = client._amount_cents(amt or 0.0)
                amt = None
            response = client.transact(
                tran_mode=tran_mode, tran_code=tran_code,
                amount=amt, req_txn_id=req_txn_id,
                tran_no=tran_no or None, tags=tags,
            )
            env['valor.transaction'].create({
                'terminal_id': terminal.id,
                'req_txn_id': req_txn_id,
                'amount': abs(float(amount or 0.0)),
                'state': 'sent',
                'txn_type': txn_type,
                'sent_at': fields.Datetime.now(),
                'request_payload': json.dumps({
                    'op': op, 'amount': amount, 'tran_no': tran_no,
                    'tran_mode': tran_mode, 'tran_code': tran_code,
                }),
                'response_payload': str(response),
            })
            return {'success': True, 'polls': True,
                    'req_txn_id': req_txn_id, 'response': response}
        except Exception as e:
            _logger.exception("Valor menu op %s failed", op)
            return {'success': False, 'error': str(e)}

    def _run_immediate(self, terminal, client, op):
        """Execute a batch/housekeeping op and return a display-ready result."""
        if op == 'device_status':
            terminal.action_check_status()
            online = terminal.state == 'online'
            return {
                'success': True, 'polls': False, 'approved': online,
                'message': _('Terminal is %s') % terminal.state,
                'state': terminal.state,
                'response': {'last_error': terminal.last_error or ''},
            }

        if op == 'settlement':
            resp, label = client.settlement(confirm=True), _('Batch settled.')
        elif op == 'reprint':
            resp, label = client.reprint(), _('Last receipt reprinted.')
        elif op == 'report_open':
            resp = client.reports(report_type='1')
            label = _('Open summary report sent to terminal.')
        elif op == 'report_close':
            resp = client.reports(report_type='2')
            label = _('Close summary report sent to terminal.')
        elif op == 'report_detail':
            resp = client.reports(report_type='3')
            label = _('Detail report sent to terminal.')
        elif op == 'report_tip':
            resp = client.reports(report_type='4')
            label = _('Tip report sent to terminal.')
        elif op == 'param_download':
            resp, label = client.download('11'), _('Parameter download triggered.')
        elif op == 'app_download':
            resp, label = client.download('10'), _('Application download triggered.')
        else:
            return {'success': False, 'error': _('Unknown operation: %s') % op}

        approved = str((resp or {}).get('error_no')) == 'S00'
        desc = (resp or {}).get('desc') or (resp or {}).get('msg') or ''
        return {
            'success': True, 'polls': False, 'approved': approved,
            'message': label if approved else (desc or _('Operation failed.')),
            'response': resp,
        }

    # Housekeeping ops as bare device payloads for a TCP terminal: the same
    # requests ValorClient.settlement/reprint/reports/download build, minus the
    # cloud wrapper envelope (spec v1.0.8 p.78-80).
    _MENU_DIRECT_IMMEDIATE = {
        'settlement': {'TRAN_MODE': '0', 'TRAN_CODE': '9',
                       'SETTLE_CONFIRMATION': '1'},
        'reprint': {'TRAN_MODE': '0', 'TRAN_CODE': '11'},
        'report_open': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '1'},
        'report_close': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '2'},
        'report_detail': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '3'},
        'report_tip': {'TRAN_MODE': '0', 'TRAN_CODE': '12', 'REPORTS': '4'},
        'param_download': {'DOWNLOAD_TAG': '11'},
        'app_download': {'DOWNLOAD_TAG': '10'},
    }

    def _menu_run_direct(self, terminal, op, amount, tran_no):
        """Prepare a POS-menu operation for a TCP terminal.

        Mirrors _publish_direct: build the bare device payload, log card ops
        'sent', and return it with the terminal's address for the POS to relay
        through the counter agent. The result comes back to
        /pos_valor/menu/local_record, or /pos_valor/local/fail if none came.
        """
        conn = terminal._local_conn()
        result = {
            'success': True, 'direct': True, 'polls': False,
            'agent_url': conn['agent_url'],
            'ip': conn['ip'], 'port': conn['port'],
            'req_txn_id': False,
        }
        if op == 'device_status':
            # Only the counter PC can reach the terminal: the POS asks the
            # agent's /valor/tcp/check instead of sending a payload.
            result['check'] = True
            return result
        if op in self._MENU_DIRECT_IMMEDIATE:
            result.update({
                'payload': dict(self._MENU_DIRECT_IMMEDIATE[op]),
                # Reprint's success reply is a bare {"STATE":"0"}.
                'bare_result_ok': op == 'reprint',
            })
            return result

        combo = self._MENU_CARD_OPS.get(op)
        if not combo:
            return {'success': False, 'error': _('Unknown operation: %s') % op}
        tran_mode, tran_code, txn_type = combo
        try:
            amt = float(amount) if amount not in (None, '', False) else None
            tags = {}
            # Tip adjustment carries the value in the TIP_AMOUNT tag, not AMOUNT.
            if op == 'tip_adjust':
                tags['TIP_AMOUNT'] = ValorClient._amount_cents(amt or 0.0)
                amt = None
            payload = self._build_device_payload(
                tran_mode, tran_code, amt, tags, tran_no or None)
            req_txn_id = ValorClient.new_req_txn_id()
            request.env['valor.transaction'].create({
                'terminal_id': terminal.id,
                'req_txn_id': req_txn_id,
                'amount': abs(float(amount or 0.0)),
                'state': 'sent',
                'txn_type': txn_type,
                'sent_at': fields.Datetime.now(),
                'request_payload': json.dumps({
                    'mode': 'local_tcp', 'op': op, 'payload': payload,
                }),
            })
        except Exception as e:
            _logger.exception("Valor TCP menu op %s failed", op)
            return {'success': False, 'error': str(e)}
        result.update({'payload': payload, 'req_txn_id': req_txn_id})
        return result

    @http.route('/pos_valor/menu/local_record', type='json', auth='user',
                methods=['POST'])
    def menu_local_record(self, terminal_id, op, response, req_txn_id=False):
        """Record the device reply to a POS-menu op run on a TCP terminal.

        Card ops update their audit row exactly like a direct sale
        (/pos_valor/local/record). Housekeeping ops have no row; their outcome
        is the device STATE, and the message is whatever the terminal said.
        """
        env = request.env
        terminal = env['valor.terminal'].browse(int(terminal_id))
        if not terminal.exists():
            return {'success': False, 'error': _('Terminal not found')}
        if isinstance(response, str):
            try:
                response = json.loads(response)
            except ValueError:
                return {'success': False,
                        'error': 'Terminal returned a non-JSON response'}
        if not isinstance(response, dict):
            return {'success': False, 'error': 'Invalid terminal response'}

        try:
            norm = ValorClient.normalize_response(response)
            if req_txn_id:
                existing = env['valor.transaction'].search(
                    [('req_txn_id', '=', req_txn_id)], limit=1)
                txn = env['valor.transaction']._from_response(
                    response, terminal, req_txn_id,
                    existing.amount if existing else 0.0, local=True)
                state = txn.state
            else:
                state = 'approved' if norm['state'] == '0' else 'error'
            message = norm.get('error_msg') or response.get('DOWNLOAD_STATUS')
            if not message and state not in ('approved', 'partial'):
                # CODE carries the approval code on an approval, which
                # response_desc would report as "Unknown response code"; it is
                # only worth showing when explaining a failure.
                message = norm.get('response_desc') or norm.get('auth_text')
            return {
                'success': True,
                'state': state,
                'message': message or '',
                'normalized': norm,
                'response': response,
            }
        except Exception as e:
            _logger.exception("Valor TCP menu record failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/menu/poll', type='json', auth='user',
                methods=['POST'])
    def menu_poll(self, terminal_id, req_txn_id):
        """Poll a card-present menu operation (mirror of /pos_valor/status)."""
        env = request.env
        terminal = env['valor.terminal'].browse(int(terminal_id))
        if not terminal.exists():
            return {'success': False, 'error': _('Terminal not found')}
        try:
            client = terminal._get_client()
            response = client.status(req_txn_id)
            txn = env['valor.transaction'].search(
                [('req_txn_id', '=', req_txn_id)], limit=1)
            if txn:
                txn = env['valor.transaction']._from_response(
                    response, terminal, req_txn_id, txn.amount)
            return {
                'success': True,
                'response': response,
                'normalized': ValorClient.normalize_response(response),
                'state': txn.state if txn else 'unknown',
            }
        except Exception as e:
            _logger.exception("Valor menu poll failed")
            return {'success': False, 'error': str(e)}

    @http.route('/pos_valor/menu/cancel', type='json', auth='user',
                methods=['POST'])
    def menu_cancel(self, terminal_id, req_txn_id):
        """Cancel an in-flight menu operation."""
        env = request.env
        terminal = env['valor.terminal'].browse(int(terminal_id))
        if not terminal.exists():
            return {'success': False, 'error': _('Terminal not found')}
        if terminal.is_local():
            return {'success': False, 'local': True,
                    'error': _("TCP terminal — cancel on the terminal keypad; "
                               "it can't be cancelled remotely.")}
        try:
            client = terminal._get_client()
            response = client.cancel(req_txn_id)
            txn = env['valor.transaction'].search(
                [('req_txn_id', '=', req_txn_id)], limit=1)
            if txn:
                txn.state = 'cancelled'
            return {'success': True, 'response': response}
        except Exception as e:
            _logger.exception("Valor menu cancel failed")
            return {'success': False, 'error': str(e)}
