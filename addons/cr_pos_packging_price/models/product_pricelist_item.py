from odoo import models, api, fields, _
from datetime import date, datetime
from odoo.exceptions import AccessError, UserError, ValidationError


class ProductPricelistItem(models.Model):
    _inherit = 'product.pricelist.item'

    min_quantity = fields.Float(
        compute="_compute_min_quantity", store=True, readonly=False)
    package_id = fields.Many2one(
        'product.packaging',
        string='Package',
        domain="[('product_id','=',product_id)]")
    cr_product_id = fields.Many2one('product.product', "Package Product",)

    display_applied_on = fields.Selection(
        selection_add=[
            ('4_package', 'Product Pack'),
        ],ondelete={'4_package': 'cascade'})

    @api.depends('package_id', 'package_id.qty')
    def _compute_min_quantity(self):
        for item in self:
            item.min_quantity = item.package_id.qty

    @api.onchange('display_applied_on')
    def _onchange_display_applied_on(self):
        super()._onchange_display_applied_on()
        for rec in self:
            if rec.display_applied_on == '4_package':
                rec.update(dict(
                    product_id=None,
                    product_tmpl_id=None,
                    applied_on='1_product',
                    categ_id=None,
                ))
            else:
                rec.update(dict(
                    cr_product_id=None,
                    package_id=None
                ))

    @api.onchange('cr_product_id')
    def _onchange_cr_product_id(self):
        for rec in self:
            if rec.cr_product_id:
                rec.update(dict(
                    product_tmpl_id=rec.cr_product_id.product_tmpl_id.id,
                    product_id=rec.cr_product_id.id
                ))
