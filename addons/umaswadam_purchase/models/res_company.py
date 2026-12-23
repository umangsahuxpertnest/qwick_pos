# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    purchase_cash_rounding_id = fields.Many2one(
        'account.cash.rounding',
        string='Round Off Totals',
        help='Rounds the total of purchase orders and vendor bills (for example to the nearest rupee). '
             'The difference shows as its own Round Off line. Leave empty for no rounding.',
    )
