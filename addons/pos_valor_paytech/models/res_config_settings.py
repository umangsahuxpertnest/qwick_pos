# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    valor_app_id = fields.Char(
        string='Valor APP ID',
        config_parameter='valor_paytech.app_id',
        help='32-character APP ID from Valor merchant portal.',
    )
    valor_app_key = fields.Char(
        string='Valor APP Key',
        config_parameter='valor_paytech.app_key',
        help='32-character APP Key from Valor merchant portal. '
             'Stored encrypted as a system parameter.',
    )
    valor_channel_id = fields.Char(
        string='Valor Channel ID',
        config_parameter='valor_paytech.channel_id',
        help='32-character Channel ID for the Wrapper API messaging channel.',
    )
    valor_isv_cert_id = fields.Char(
        string='Valor ISV Certificate ID',
        config_parameter='valor_paytech.isv_cert_id',
        help='Required for production environment.',
    )
    valor_environment = fields.Selection([
        ('sandbox', 'Sandbox'),
        ('production', 'Production'),
    ], string='Valor Environment',
        config_parameter='valor_paytech.environment',
        default='sandbox',
    )
