# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ProductSalePriceHistory(models.Model):
    _name = 'product.sale.price.history'
    _description = 'Product Sale Price History'
    _order = 'id desc'

    user_id = fields.Many2one("res.users", string="Updated By")
    product_id = fields.Many2one("product.template", string="Product")
    date = fields.Datetime("Date")
    old_price = fields.Float("Previous Price")
    new_price = fields.Float("Current Price")
    variant_old_price = fields.Float(string="Previous Price", compute="_compute_variant_price")
    variant_new_price = fields.Float(string="Current Price", compute="_compute_variant_price")
    cr_packaging_name = fields.Char(string="Packaging")

    def _compute_variant_price(self):
        for line in self:
            params = self._context.get('params')
            if params != None and params.get('model') == 'product.product' and self._context.get('rec_id'):
                variant_id = self.env['product.product'].browse(self._context.get('rec_id'))
                line.variant_old_price = line.old_price + variant_id.price_extra
                line.variant_new_price = line.new_price + variant_id.price_extra
            else:
                line.variant_old_price = line.old_price
                line.variant_new_price = line.new_price
