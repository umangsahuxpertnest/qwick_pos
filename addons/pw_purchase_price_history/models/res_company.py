# -*- coding: utf-8 -*-

from odoo import fields, models, api


class ResCompany(models.Model):
    _inherit = 'res.company'

    record_limit = fields.Integer("No of Records", default='10')
    based_on = fields.Selection([('purchase', 'Confirmed'), ('done', 'Locked'), ('all', 'Both')], string="Based On", default="purchase")
