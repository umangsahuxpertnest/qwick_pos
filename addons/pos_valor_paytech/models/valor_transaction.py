# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.addons.pos_valor_paytech.services.valor_client import ValorClient
from odoo.addons.pos_valor_paytech.services.valor_constants import (
    STATE_SUCCESS, STATE_FAILED,
)
import logging

_logger = logging.getLogger(__name__)


class ValorTransaction(models.Model):
    """Full audit log of every Valor transaction attempt."""
    _name = 'valor.transaction'
    _description = 'Valor Paytech Transaction'
    _order = 'create_date desc'
    _rec_name = 'req_txn_id'

    # === Linkage =========================================================
    terminal_id = fields.Many2one(
        'valor.terminal', string='Terminal', required=True, ondelete='restrict',
    )
    pos_order_id = fields.Many2one(
        'pos.order', string='POS Order', ondelete='set null',
    )
    pos_payment_id = fields.Many2one(
        'pos.payment', string='POS Payment', ondelete='set null',
    )
    company_id = fields.Many2one(
        'res.company', related='terminal_id.company_id', store=True,
    )

    # === Request fields ===================================================
    req_txn_id = fields.Char(
        string='Request Txn ID', required=True, index=True, copy=False,
        help='Unique idempotency key Odoo sends to Valor.',
    )
    amount = fields.Float(string='Amount', required=True, digits=(12, 2))
    currency_id = fields.Many2one(
        'res.currency', string='Currency',
        default=lambda self: self.env.company.currency_id,
    )

    # === Response fields ==================================================
    txn_id = fields.Char(string='Valor Txn ID', index=True, copy=False)
    rrn = fields.Char(string='RRN', help='Retrieval Reference Number')
    approval_code = fields.Char(string='Approval Code')
    card_brand = fields.Char(string='Card Brand')
    pan_masked = fields.Char(string='Card (Masked)')
    card_holder_name = fields.Char(string='Cardholder')
    tip_amount = fields.Float(string='Tip', digits=(12, 2))
    surcharge_amount = fields.Float(string='Surcharge', digits=(12, 2))

    # === Partial-approval handling (the bug we discussed) =================
    is_partial_approve = fields.Boolean(string='Partial Approval')
    partial_amount = fields.Float(
        string='Approved Amount', digits=(12, 2),
        help='Amount actually approved if partial — may be less than requested.',
    )

    # === State ============================================================
    state = fields.Selection([
        ('draft', 'Draft'),
        ('sent', 'Sent to Terminal'),
        ('approved', 'Approved'),
        ('partial', 'Partial Approval'),
        ('declined', 'Declined'),
        ('cancelled', 'Cancelled'),
        ('error', 'Error'),
        ('timeout', 'Timeout'),
        ('refunded', 'Refunded'),
        ('voided', 'Voided'),
    ], string='Status', default='draft', required=True, copy=False, index=True)

    txn_type = fields.Selection([
        ('sale', 'Sale'),
        ('refund', 'Refund'),
        ('void', 'Void'),
        ('auth', 'Auth'),
    ], string='Type', default='sale', required=True)

    # === Raw payloads (for debugging) =====================================
    request_payload = fields.Text(string='Request Payload')
    response_payload = fields.Text(string='Response Payload')
    error_message = fields.Char(string='Error')

    sent_at = fields.Datetime(string='Sent At', readonly=True)
    completed_at = fields.Datetime(string='Completed At', readonly=True)

    # ----------------------------------------------------------------------
    # Helpers
    # ----------------------------------------------------------------------
    @api.model
    def _from_response(self, response, terminal, req_txn_id, amount,
                       pos_order=None, pos_payment=None, local=False):
        """Create or update a transaction record from a Valor API response.

        :param local: True when `response` is a raw device reply from a
            Local (Direct TCP) terminal. Those replies carry STATE/CODE/
            AUTH_RSP_TEXT but NO wrapper `error_no` field, so transport
            success is judged from STATE alone instead of error_no == 'S00'.
        """
        # The wrapper returns the device JSON nested under 'response' with
        # UPPERCASE keys (STATE/AUTH_RSP_TEXT/TXN_ID/MASKED_PAN/CODE...).
        # Flatten it through the canonical parser instead of guessing flat keys.
        norm = ValorClient.normalize_response(response)

        error_no = str(response.get('error_no', '')).strip()
        state_raw = str(norm.get('state') or '').strip()   # '0' ok, '-1' timeout/cancel
        auth_text = str(norm.get('auth_text') or '').strip().upper()
        err_msg = norm.get('error_msg') or norm.get('response_desc')
        is_partial = bool(norm.get('is_partial'))

        # Approval is signalled by AUTH_RSP_TEXT == 'APPROVE' (or an approved
        # switch CODE).  STATE '0' alone only means the device completed the flow,
        # not that the card approved; STATE '-1' / non-S00 == timeout/cancel/error.
        if local:
            # Direct (Local TCP / USB) replies are the raw device JSON: there
            # is NO wrapper `error_no`, and some approved device flows (e.g. a
            # USB Cash Sale) carry neither AUTH_RSP_TEXT nor a switch approval
            # CODE. So judge from the device STATE, which is the device-level
            # approval signal (see ValorClient.normalize_response):
            #   STATE '0'  -> approved (or partial)
            #   STATE '-1' -> failed/timeout/cancel
            # An explicit decline in AUTH_RSP_TEXT still wins over STATE.
            if auth_text.startswith('DECLIN') or auth_text.startswith('NOT'):
                state = 'declined'
            elif state_raw == STATE_SUCCESS:
                state = 'partial' if is_partial else 'approved'
            else:
                state = 'error'
        else:
            # Cloud replies are wrapped and must report error_no == 'S00', and
            # STATE '0' alone only means the device completed the flow, not that
            # the card approved — so require AUTH_RSP_TEXT/approval CODE too.
            transport_ok = error_no == 'S00' and state_raw != STATE_FAILED
            approved = transport_ok and (auth_text.startswith('APPROV')
                                         or norm.get('code_is_approval'))
            declined = transport_ok and not approved and (
                auth_text.startswith('DECLIN') or auth_text.startswith('NOT'))

            if approved and is_partial:
                state = 'partial'
            elif approved:
                state = 'approved'
            elif declined:
                state = 'declined'
            else:
                state = 'error'

        holder = (norm.get('card_holder_name') or '').strip()
        vals = {
            'terminal_id': terminal.id,
            'req_txn_id': req_txn_id,
            'amount': amount,
            'txn_id': norm.get('txn_id'),
            'rrn': norm.get('rrn'),
            'approval_code': norm.get('auth_code'),
            'card_brand': norm.get('card_brand'),
            'pan_masked': norm.get('masked_pan'),
            'card_holder_name': holder or False,
            'is_partial_approve': is_partial,
            'partial_amount': (norm.get('amount') or 0.0) if is_partial else 0.0,
            'state': state,
            'response_payload': str(response),
            'error_message': err_msg if state in ('error', 'declined') else False,
            'completed_at': fields.Datetime.now(),
        }
        if pos_order:
            vals['pos_order_id'] = pos_order.id
        if pos_payment:
            vals['pos_payment_id'] = pos_payment.id

        existing = self.search([('req_txn_id', '=', req_txn_id)], limit=1)
        if existing:
            existing.write(vals)
            return existing
        return self.create(vals)

    # ----------------------------------------------------------------------
    # Actions
    # ----------------------------------------------------------------------
    def action_refund(self):
        """Trigger a refund for this transaction."""
        self.ensure_one()
        if self.state not in ('approved', 'partial'):
            raise UserError(_("Only approved transactions can be refunded."))
        if not self.txn_id:
            raise UserError(_("Cannot refund — original Valor txn id missing."))

        client = self.terminal_id._get_client()
        try:
            response = client.refund(
                ref_txn_id=self.txn_id,
                amount=self.partial_amount or self.amount,
                rrn=self.rrn,
                auth_code=self.approval_code,
            )
            if response.get('error_no') == 'S00':
                self.state = 'refunded'
                self.message_post(body=_("Refund approved: %s") %
                                  response.get('desc', ''))
            else:
                raise UserError(_("Refund failed: %s") % response.get('desc'))
        except Exception as e:
            _logger.exception("Refund failed")
            raise UserError(_("Refund failed: %s") % e)

    def action_void(self):
        """Void/reverse this (un-settled) transaction on the terminal."""
        self.ensure_one()
        if self.state not in ('approved', 'partial'):
            raise UserError(_("Only approved transactions can be voided."))
        if not self.txn_id:
            raise UserError(_("Cannot void — original Valor txn id missing."))

        client = self.terminal_id._get_client()
        try:
            response = client.void(tran_no=self.txn_id,
                                   req_txn_id=client.new_req_txn_id())
            if response.get('error_no') == 'S00':
                self.state = 'voided'
                self.message_post(body=_("Void approved: %s") %
                                  response.get('desc', ''))
            else:
                raise UserError(_("Void failed: %s") % response.get('desc'))
        except UserError:
            raise
        except Exception as e:
            _logger.exception("Void failed")
            raise UserError(_("Void failed: %s") % e)
