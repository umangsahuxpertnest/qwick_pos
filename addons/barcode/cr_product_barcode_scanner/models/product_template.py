from odoo import models, fields, api

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    reserved_qty = fields.Float(
        string="Reserved Quantity",
        compute="_compute_reserved_qty",
        digits="Product Unit of Measure"
    )

    @api.depends('product_variant_ids.stock_quant_ids.reserved_quantity')
    def _compute_reserved_qty(self):
        for template in self:
            total_reserved_qty = sum(template.product_variant_ids.mapped('stock_quant_ids.reserved_quantity'))
            template.reserved_qty = total_reserved_qty

    def action_view_reserved_quantities(self):
        self.ensure_one()


        quants = self.env['stock.quant'].search([
            ('product_id', 'in', self.product_variant_ids.ids),
            ('reserved_quantity', '>', 0)
        ])


        action = self.env.ref('cr_product_barcode_scanner.action_view_reserved_quantities_custom').read()[0]
        action['domain'] = [('id', 'in', quants.ids)]
        action['context'] = {'search_default_groupby_product': 1}

        return action
