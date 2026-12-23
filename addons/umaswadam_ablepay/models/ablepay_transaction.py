# -*- coding: utf-8 -*-
import hmac
import json
import logging
import secrets
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare

from ..ablepay_utils import ABLEPAY_COUNTRY, clean, hash_matches, money, sign_fields, sign_json

_logger = logging.getLogger(__name__)

# AblePay response codes (guide, appendix 4): 1088 = still in progress, 1043 = cancelled by the customer.
IN_PROGRESS_CODES = {'1088'}
CANCELLED_CODES = {'1043'}


def _loggable(data):
    """What we keep of an AblePay answer: everything except our own API key."""
    return {key: value for key, value in data.items() if key != 'api_key'}


class UmaAblepayTransaction(models.Model):
    _name = 'umaswadam.ablepay.transaction'
    _description = 'AblePay payment attempt'
    _order = 'id desc'
    _rec_name = 'reference'

    reference = fields.Char(string='AblePay order ID', readonly=True, copy=False, required=True, index=True)
    order_id = fields.Many2one('sale.order', string='Sales order', readonly=True, required=True, ondelete='restrict')
    partner_id = fields.Many2one('res.partner', string='Customer', readonly=True)
    currency_id = fields.Many2one('res.currency', readonly=True, required=True)
    amount = fields.Float(readonly=True, digits=(12, 2))
    state = fields.Selection([
        ('pending', 'Waiting for payment'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('needs_review', 'Needs review'),
    ], readonly=True, required=True, default='pending', index=True)
    ablepay_mode = fields.Selection([('TEST', 'Test'), ('LIVE', 'Live')], readonly=True)
    ablepay_transaction_id = fields.Char(string='AblePay transaction ID', readonly=True)
    payment_mode = fields.Char(readonly=True)
    payment_channel = fields.Char(readonly=True)
    response_code = fields.Char(readonly=True)
    response_message = fields.Char(readonly=True)
    error_desc = fields.Char(readonly=True)
    paid_at = fields.Datetime(readonly=True)
    access_token = fields.Char(readonly=True, copy=False, groups='base.group_system')
    event_ids = fields.One2many('umaswadam.ablepay.event', 'transaction_id', readonly=True)

    # ---- starting a payment ----

    @api.constrains('reference')
    def _check_reference_unique(self):
        # A Python check, not a SQL constraint: Odoo 18.3 ignores _sql_constraints.
        for attempt in self:
            if self.search_count([('reference', '=', attempt.reference), ('id', '!=', attempt.id)]):
                raise ValidationError(_('AblePay reference %s is already used.', attempt.reference))

    @api.model
    def _new_reference(self, order):
        """AblePay allows 30 characters and never two of the same order ID. Order name plus random hex."""
        base = ''.join(ch for ch in order.name if ch.isalnum())[:20]
        return f'{base}{secrets.token_hex(4).upper()}'

    @api.model
    def _start_payment(self, order):
        """Create an attempt for this order. Returns (attempt, AblePay URL, form fields to POST).

        Amount, currency and customer come from the order on the server, never from the browser.
        """
        config = self.env['umaswadam.ablepay.config']._get_config()
        if order.currency_id.name != 'INR':
            raise UserError(_('AblePay takes Indian rupees only. This order is in %s.', order.currency_id.name))
        partner = order.partner_invoice_id
        missing = [label for label, value in (
            (_('name'), partner.name),
            (_('e-mail'), partner.email),
            (_('phone'), partner.phone or partner.mobile),
            (_('street'), partner.street),
            (_('city'), partner.city),
            (_('PIN code'), partner.zip),
        ) if not clean(value)]
        if missing:
            raise UserError(_('Please complete these details before paying: %s.', ', '.join(missing)))

        reference = self._new_reference(order)
        params = {
            'api_key': clean(config.api_key),
            'order_id': reference,
            'mode': 'TEST' if config.mode == 'test' else 'LIVE',
            'amount': money(order.amount_total),
            'currency': 'INR',
            'description': clean(f'Order {order.name}')[:255],
            'name': clean(partner.name)[:255],
            'email': clean(partner.email)[:255],
            'phone': clean(partner.phone or partner.mobile)[:30],
            'address_line_1': clean(partner.street)[:255],
            'address_line_2': clean(partner.street2)[:255],
            'city': clean(partner.city)[:255],
            'state': clean(partner.state_id.name)[:255],
            'country': ABLEPAY_COUNTRY,
            'zip_code': clean(partner.zip)[:20],
            'udf1': clean(order.name)[:255],
            'return_url': config.get_base_url() + '/shop/ablepay/return',
        }
        params['hash'] = sign_fields(clean(config.salt), params)
        attempt = self.sudo().create({
            'reference': reference,
            'order_id': order.id,
            'partner_id': partner.id,
            'currency_id': order.currency_id.id,
            'amount': order.amount_total,
            'ablepay_mode': params['mode'],
            'access_token': secrets.token_urlsafe(16),
        })
        return attempt, f'https://{clean(config.api_host)}/v2/paymentrequest', params

    # ---- lookups used by the controllers ----

    @api.model
    def _find_by_reference(self, reference):
        reference = clean(reference)
        if not reference:
            return self.sudo().browse()
        return self.sudo().search([('reference', '=', reference)], limit=1)

    def _token_matches(self, token):
        self.ensure_one()
        return bool(token and self.access_token) and hmac.compare_digest(clean(token), self.access_token)

    # ---- answers from AblePay (browser return and webhook) ----

    def _receive_answer(self, data, source):
        """Check the hash of a browser return or webhook answer, then apply it."""
        self.ensure_one()
        salt = clean(self.env['umaswadam.ablepay.config']._get_config().salt)
        hash_ok = hash_matches(data.get('hash'), sign_fields(salt, data))
        return self._apply_ablepay_answer(data, source, hash_ok)

    def _apply_ablepay_answer(self, data, source, hash_ok):
        """Apply one answer to this attempt. Callers have checked the hash. Safe to repeat."""
        self.ensure_one()
        # Return, webhook and status check can land together. The row lock makes them run one at a time.
        self.env.cr.execute('SELECT id FROM umaswadam_ablepay_transaction WHERE id = %s FOR UPDATE', [self.id])
        self.invalidate_recordset()
        outcome = self._decide_answer(data, hash_ok)
        self._log_event(source, hash_ok, data, outcome)
        return outcome

    def _log_event(self, source, hash_ok, data, outcome):
        self.env['umaswadam.ablepay.event'].sudo().create({
            'transaction_id': self.id,
            'source': source,
            'hash_ok': hash_ok,
            'outcome': outcome,
            'payload': json.dumps(_loggable(data), ensure_ascii=False, indent=1, default=str),
        })

    def _decide_answer(self, data, hash_ok):
        if not hash_ok:
            return 'ignored: hash missing or not matching'
        if clean(data.get('order_id')) != self.reference:
            return 'ignored: order_id does not match this attempt'
        if self.state == 'paid':
            return 'already paid'
        if self.state in ('failed', 'cancelled'):
            return f'ignored: attempt already {self.state}'

        code = clean(data.get('response_code'))
        if code == '0':
            return self._mark_paid(data)
        if code in IN_PROGRESS_CODES:
            return f'still in progress ({code})'
        new_state = 'cancelled' if code in CANCELLED_CODES else 'failed'
        self.write({
            'state': new_state,
            'response_code': code,
            'response_message': clean(data.get('response_message')),
            'error_desc': clean(data.get('error_desc'))[:255],
        })
        return f'{new_state} ({code})'

    def _mark_paid(self, data):
        paid_amount = clean(data.get('amount'))
        currency = clean(data.get('currency'))
        if money(self._as_float(paid_amount)) != money(self.amount) or (currency and currency != 'INR'):
            self.state = 'needs_review'
            return f'needs review: paid {paid_amount or "?"} {currency or "?"}, expected {money(self.amount)} INR'
        self.write({
            'state': 'paid',
            'ablepay_transaction_id': clean(data.get('transaction_id')),
            'payment_mode': clean(data.get('payment_mode') or data.get('payment_method')),
            'payment_channel': clean(data.get('payment_channel')),
            'response_code': '0',
            'response_message': clean(data.get('response_message')),
            'paid_at': fields.Datetime.now(),
        })
        return self._confirm_order()

    @staticmethod
    def _as_float(text):
        try:
            return float(text)
        except (TypeError, ValueError):
            return None

    def _confirm_order(self):
        """Confirm the order the way core does after a payment. Anything odd goes to review instead."""
        self.ensure_one()
        order = self.order_id.sudo()
        other_paid = self.sudo().search_count([
            ('order_id', '=', order.id), ('state', '=', 'paid'), ('id', '!=', self.id),
        ])
        if other_paid or order.state not in ('draft', 'sent'):
            self.state = 'needs_review'
            order.message_post(body=_(
                'AblePay payment %s was received, but the order was not confirmed again. Please check it.',
                self.reference,
            ))
            return 'needs review: order already confirmed or changed'
        if order.currency_id != self.currency_id or float_compare(order.amount_total, self.amount, precision_digits=2):
            self.state = 'needs_review'
            return 'needs review: order total changed since the payment started'
        try:
            with self.env.cr.savepoint():
                order._validate_order()
        except Exception:
            _logger.exception('AblePay: could not confirm order %s for %s', order.name, self.reference)
            self.state = 'needs_review'
            return 'needs review: order could not be confirmed'
        order.message_post(body=_(
            'Paid online with AblePay. Reference %(ref)s, AblePay transaction %(txn)s.',
            ref=self.reference, txn=self.ablepay_transaction_id or '-',
        ))
        self._close_other_open_carts(order)
        return 'paid, order confirmed'

    @api.model
    def _close_other_open_carts(self, order):
        """The customer's other open shop carts are closed once this order is paid. Otherwise the cart page shows
        an old cart with the same products again, and the customer can pay for them twice."""
        customer = order.partner_id
        if not customer.user_ids.filtered(lambda user: not user._is_public()):
            return
        older = self.env['sale.order'].sudo().search([
            ('partner_id', '=', customer.id), ('state', '=', 'draft'),
            ('website_id', '!=', False), ('id', '!=', order.id),
        ])
        older.action_cancel()

    # ---- status check (cron, and the fallback when the browser and the webhook both fail) ----

    def _check_status_remote(self):
        self.ensure_one()
        config = self.env['umaswadam.ablepay.config']._get_config()
        if not (config.api_key and config.salt):
            return
        salt = clean(config.salt)
        params = {'api_key': clean(config.api_key), 'order_id': self.reference}
        params['hash'] = sign_fields(salt, params)
        body = config._api_post('/v2/paymentstatus', params)
        if body is None:
            self._log_event('status', False, {}, 'no readable answer from AblePay')
            return
        if 'error' in body:
            error = body['error'] or {}
            self._log_event('status', False, body, f"error {error.get('code')}: {error.get('message')}")
            return
        if not hash_matches(body.get('hash'), sign_json(salt, body)):
            self._log_event('status', False, body, 'ignored: status hash not matching')
            return
        for entry in body.get('data') or []:
            if clean(entry.get('order_id')) == self.reference:
                self._apply_ablepay_answer(entry, 'status', True)
                return
        self._log_event('status', True, body, 'no entry for this reference yet')

    @api.model
    def _cron_check_pending(self):
        now = fields.Datetime.now()
        pending = self.sudo().search([
            ('state', '=', 'pending'),
            ('create_date', '<', now - timedelta(minutes=5)),
            ('create_date', '>', now - timedelta(hours=48)),
        ], order='create_date', limit=100)
        for attempt in pending:
            try:
                with self.env.cr.savepoint():
                    attempt._check_status_remote()
            except Exception:
                _logger.exception('AblePay status check failed for %s', attempt.reference)
