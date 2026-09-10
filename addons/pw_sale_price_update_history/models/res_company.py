# -*- coding: utf-8 -*-

from odoo import fields, models, api

class ResCompany(models.Model):
    _inherit = 'res.company'

    sale_record_limit = fields.Integer("No of Records", default='10')
