# -*- coding: utf-8 -*-
import logging

import requests

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..ablepay_utils import clean, sign_fields

_logger = logging.getLogger(__name__)


class UmaAblepayConfig(models.Model):
    _name = 'umaswadam.ablepay.config'
    _description = 'AblePay settings'

    name = fields.Char(default='AblePay', readonly=True)
    enabled = fields.Boolean(string='Show AblePay on the shop', default=False)
    mode = fields.Selection([('test', 'Test'), ('live', 'Live')], default='test', required=True)
    staff_only = fields.Boolean(
        string='Test mode: show the button to staff only', default=True,
        help='Customers do not see the button until AblePay is switched to live.',
    )
    merchant_id = fields.Char(string='Merchant ID (MID)')
    api_key = fields.Char(string='API key', groups='base.group_system')
    salt = fields.Char(string='Salt', groups='base.group_system')
    api_host = fields.Char(string='API host', default='pgbiz.ablepay.co.in', required=True)
    return_url = fields.Char(string='Return URL', compute='_compute_urls')
    webhook_url = fields.Char(string='Webhook URL (give this to AblePay)', compute='_compute_urls')

    @api.depends('api_host')
    def _compute_urls(self):
        for config in self:
            base_url = config.get_base_url()
            config.return_url = base_url + '/shop/ablepay/return'
            config.webhook_url = base_url + '/shop/ablepay/webhook'

    @api.constrains('enabled', 'merchant_id', 'api_key', 'salt')
    def _check_credentials(self):
        for config in self.filtered('enabled'):
            if not (config.merchant_id and config.api_key and config.salt):
                raise ValidationError(_('Enter the merchant ID, API key and salt before switching AblePay on.'))

    @api.model
    def _get_config(self):
        config = self.sudo().search([], limit=1)
        if not config:
            config = self.sudo().create({})
        return config

    @api.model
    def _show_button(self, user):
        config = self._get_config()
        if not (config.enabled and config.merchant_id and config.api_key and config.salt):
            return False
        if config.mode == 'live':
            return True
        return not config.staff_only or user.has_group('base.group_user')

    def action_open(self):
        """Open the single settings record (the menu action calls this)."""
        config = self._get_config()
        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': config.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def _api_post(self, path, params):
        """POST a signed form to AblePay. Returns the decoded JSON answer, or None if it cannot be read."""
        self.ensure_one()
        url = f'https://{clean(self.api_host)}{path}'
        try:
            response = requests.post(url, data=params, timeout=20)
            return response.json()
        except (requests.RequestException, ValueError):
            _logger.exception('AblePay call to %s failed', path)
            return None

    def action_check_connection(self):
        self.ensure_one()
        if not (self.api_key and self.salt):
            raise UserError(_('Enter the API key and salt first.'))
        params = {'api_key': clean(self.api_key), 'order_id': 'CONNECTION-TEST'}
        params['hash'] = sign_fields(clean(self.salt), params)
        body = self._api_post('/v2/paymentstatus', params)
        if body is None:
            message = _('AblePay did not answer. Check the API host.')
        elif 'error' in body:
            error = body['error'] or {}
            message = _('AblePay answered %(code)s: %(text)s', code=error.get('code'), text=error.get('message'))
        else:
            message = _('AblePay answered and accepted the request.')
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {'title': _('AblePay'), 'message': message, 'type': 'info', 'sticky': False},
        }
