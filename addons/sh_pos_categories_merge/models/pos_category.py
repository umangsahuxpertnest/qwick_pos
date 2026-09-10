# Copyright (C) Softhealer Technologies.
# Part of Softhealer Technologies.

from odoo import  fields, models, api, _

class POSCategory(models.Model):
    _inherit = "pos.category"

    product_category_id = fields.Many2one(
        'product.category', string="product Category")





    tax_id = fields.Many2one('account.tax', string='Tax')


    @api.onchange('parent_id')
    def data_parent_id(self):
        if self.parent_id:
            self.tax_id = self.parent_id.tax_id.id