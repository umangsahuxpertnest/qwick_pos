# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _

class POSConfig(models.Model):
    _inherit = 'pos.config'
    
    enable_keyboard_shortcut = fields.Boolean('Enable Keyboard Shortcut')
    shortcut_screen_ids = fields.Many2many('pos.shortcut.screen', string='Pos Shortcut Screen')
    payment_shortcut_screen_ids = fields.Many2many('pos.payment.method.shortcut.screen', string='Pos Payment Method Shortcut Screen')


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_enable_keyboard_shortcut = fields.Boolean(related='pos_config_id.enable_keyboard_shortcut', readonly=False)
    pos_shortcut_screen_ids = fields.Many2many(related='pos_config_id.shortcut_screen_ids', readonly=False)
    pos_payment_shortcut_screen_ids = fields.Many2many(related='pos_config_id.payment_shortcut_screen_ids', readonly=False)


class POSSession(models.Model):
    _inherit = 'pos.session'

    @api.model
    def _load_pos_data_models(self, config_id):
        data = super()._load_pos_data_models(config_id)
        data += ["pos.shortcut.screen","pos.payment.method.shortcut.screen","shortcut.value"]
        return data
