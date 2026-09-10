from odoo import models, fields,api

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    is_override_price = fields.Boolean(string="Override Price", default=False)
    product_cost = fields.Float(string="Current Unit Cost", related='product_id.standard_price', readonly=True,)

    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Automatically fetch the product cost when the product is selected."""
        if self.product_id:
            self.product_cost = self.product_id.standard_price
