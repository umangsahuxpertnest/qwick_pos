# -*- coding: utf-8 -*-

from odoo import fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    allow_open_cash_d = fields.Boolean(
        'Open Cash Drawer Button', default=True,
        help="Show the 'Open Cash Drawer' button on the POS product and "
             "payment screens. The button calls the cash-drawer agent running "
             "on the cashier's own counter PC.")
    cash_drawer_agent_url = fields.Char(
        'Cash Drawer Agent URL', default='',
        help="Optional. Leave EMPTY to use the local agent at "
             "http://localhost:8080/open. Set this only if the counter agent "
             "listens on a different port/path.")
    auto_open_cash_drawer_on_cash = fields.Boolean(
        'Auto-open Drawer on Cash Payment', default=True,
        help="Automatically open the cash drawer (same agent as the button) "
             "when the cashier selects a Cash payment method on the payment "
             "screen.")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    allow_open_cash_d = fields.Boolean(
        related='pos_config_id.allow_open_cash_d', readonly=False)
    cash_drawer_agent_url = fields.Char(
        related='pos_config_id.cash_drawer_agent_url', readonly=False)
    auto_open_cash_drawer_on_cash = fields.Boolean(
        related='pos_config_id.auto_open_cash_drawer_on_cash', readonly=False)
