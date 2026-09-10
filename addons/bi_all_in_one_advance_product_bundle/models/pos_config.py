# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _

class POSConfig(models.Model):
    _inherit = 'pos.config'
    
    pos_invoice_option_pack = fields.Selection([('main_pack','Only main Bundle product Pack'),
                                            ('main_budle_items','Main Bundle With Pack Item On Invoice Line')],
                                            string="POS Invoice Option For Pack Item.",default="main_pack")

    pos_stock_option_pack = fields.Selection([('bundle_items','Deduct Stock Of Only Bundle Items'),
                                            ('both','Deduct Stock of Main Bundle and Bundle Items Both')],
                                            string="POS Stock Management For Bundle Product Pack.",default="both" )
    

    


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_invoice_option_pack = fields.Selection(related='pos_config_id.pos_invoice_option_pack', readonly=False)
    pos_stock_option_pack = fields.Selection(related='pos_config_id.pos_stock_option_pack', readonly=False)