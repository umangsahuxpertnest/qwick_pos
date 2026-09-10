# Copyright (C) Softhealer Technologies.
# Part of Softhealer Technologies.

from odoo import  api, models

class Product(models.Model):
    _inherit = "product.template"

    @api.onchange('pos_categ_ids')
    def _update_pos_categ_ids(self):
        all_tax_ids = self.pos_categ_ids.mapped('tax_id').ids
        if all_tax_ids:
            self.taxes_id = [(6, 0, all_tax_ids)]
            self.supplier_taxes_id = [(6, 0, all_tax_ids)]
        else:
            self.taxes_id = False
            self.supplier_taxes_id = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            res = super().create(vals)
            if self.env.user.company_id.auto_sync_product_with_pos_category == True and vals.get('categ_id'):
                related_pos_category = self.env['pos.category'].search(
                    [('product_category_id', '=', vals.get('categ_id'))], limit=1)
                if related_pos_category:
                    res.write({'pos_categ_ids': [(4, related_pos_category.id)]})
                # assign pos category if sync boolean is true in config
        return res

    def write(self, vals):
        for rec in vals:
            if self.env.user.company_id.auto_sync_product_with_pos_category == True and vals.get('categ_id'):
                pos_category = self.env['pos.category'].search(
                    [('product_category_id', '=', vals.get('categ_id'))], limit=1)
                if pos_category:
                    # assign pos category if sync boolean is true in config
                    self.pos_categ_ids = [(4, pos_category.id)]
        return super().write(vals)
