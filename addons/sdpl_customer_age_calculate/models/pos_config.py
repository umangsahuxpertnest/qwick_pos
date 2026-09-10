# -*- coding: utf-8 -*-
from odoo import fields, models, api


class PosConfig(models.Model):
    _inherit = 'pos.config'
    
    enable_customer_age = fields.Boolean(string="Enable Customer Age")
    
    

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'
    #
    enable_customer_age = fields.Boolean(string="Enable Customer Age", related="pos_config_id.enable_customer_age",readonly=False)