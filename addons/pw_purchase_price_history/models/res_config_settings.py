# -*- coding: utf-8 -*-

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    group_cost_price_history = fields.Boolean(string="Show Cost on Product",
        implied_group='pw_purchase_price_history.group_cost_price_history')
    record_limit = fields.Integer(related="company_id.record_limit", string="No of Records", readonly=False)
    based_on = fields.Selection(readonly=False, related="company_id.based_on")
