# -*- coding: utf-8 -*-

from odoo import api, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    sale_record_limit = fields.Integer(related="company_id.sale_record_limit", string="No of Records", readonly=False)
