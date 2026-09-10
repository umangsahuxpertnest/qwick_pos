from odoo import models,fields, api,_

class StockMove(models.Model):
    _inherit = "stock.move"

    updated_price = fields.Float(string="Updated Price")
    product_cost = fields.Float(string="Cost Price",readonly=True)
