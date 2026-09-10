# -*- coding: utf-8 -*-

from odoo import models, fields


class ResPartner(models.Model):
    _inherit = "res.partner"

    product_ids = fields.One2many('product.supplierinfo', 'partner_id', readonly=True)
