# -*- coding: utf-8 -*-

from odoo import fields, models, api
    
class ProductCostPriceHistory(models.Model):
    _name = 'product.cost.price.history'
    _description = 'Product Cost Price History'
    _rec_name = 'purchase_line_id'

    purchase_line_id = fields.Many2one("purchase.order.line", string="Purchase Order Line")
    partner_id = fields.Many2one("res.partner", related="purchase_line_id.partner_id", string="Vendor")
    product_id = fields.Many2one("product.product", related="purchase_line_id.product_id", string="Product")
    order_id = fields.Many2one("purchase.order", related="purchase_line_id.order_id", string="Order#")
    date_order = fields.Datetime("Order Date", related="purchase_line_id.order_id.date_order")
    product_qty = fields.Float("Quantity", related="purchase_line_id.product_qty")
    product_uom = fields.Many2one('uom.uom', related="purchase_line_id.product_uom", string='UoM')
    price_unit = fields.Float("Unit Price", related="purchase_line_id.price_unit")
    currency_id = fields.Many2one("res.currency", string="Currency Id", related="purchase_line_id.currency_id")
    price_subtotal = fields.Monetary(string="Subtotal", related="purchase_line_id.price_subtotal")
