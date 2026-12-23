# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    purchase_cash_rounding_id = fields.Many2one(
        related='company_id.purchase_cash_rounding_id',
        readonly=False,
    )
