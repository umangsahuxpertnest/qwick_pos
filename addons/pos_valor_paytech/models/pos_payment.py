# -*- coding: utf-8 -*-
from odoo import models, fields


class PosPayment(models.Model):
    _inherit = 'pos.payment'

    valor_transaction_id = fields.Many2one(
        'valor.transaction', string='Valor Transaction',
        copy=False,
        help='The Valor transaction record that backs this payment.',
    )
    valor_txn_id = fields.Char(
        related='valor_transaction_id.txn_id',
        store=True, string='Valor Txn ID',
    )
    valor_rrn = fields.Char(
        related='valor_transaction_id.rrn',
        store=True, string='RRN',
    )
    valor_approval_code = fields.Char(
        related='valor_transaction_id.approval_code',
        store=True, string='Approval Code',
    )
    valor_card_brand = fields.Char(
        related='valor_transaction_id.card_brand',
        store=True, string='Card Brand',
    )
    valor_pan_masked = fields.Char(
        related='valor_transaction_id.pan_masked',
        store=True, string='Card (Masked)',
    )
