# -*- coding: utf-8 -*-
from odoo import fields, models


class UmaAblepayEvent(models.Model):
    _name = 'umaswadam.ablepay.event'
    _description = 'AblePay notification or check'
    _order = 'id desc'

    transaction_id = fields.Many2one('umaswadam.ablepay.transaction', required=True, ondelete='cascade', index=True)
    source = fields.Selection([
        ('return', 'Browser return'),
        ('webhook', 'Server webhook'),
        ('status', 'Status check'),
    ], required=True, readonly=True)
    hash_ok = fields.Boolean(readonly=True)
    outcome = fields.Char(readonly=True)
    payload = fields.Text(readonly=True, help='What AblePay sent, without the API key.')
