from odoo import _, api, fields, models


class StockScrap(models.Model):
    _inherit = 'stock.scrap'

    standard_price = fields.Float(related='product_id.standard_price', string='Cost')