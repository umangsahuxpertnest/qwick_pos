# -*- coding: utf-8 -*-
from odoo import api, fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    pw_allow_product_cost = fields.Boolean(string="Show Product Cost")
    pw_cost_restrict = fields.Boolean(string="Restrict to Sale below Cost")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pw_allow_product_cost = fields.Boolean(related='pos_config_id.pw_allow_product_cost', readonly=False)
    pw_cost_restrict = fields.Boolean(related='pos_config_id.pw_cost_restrict', readonly=False)
