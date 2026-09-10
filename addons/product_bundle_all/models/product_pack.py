# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ProductPack(models.Model):
    _name = 'product.pack'
    _description = "Product Pack"

    product_id = fields.Many2one(comodel_name='product.product', string='Product', required=True)
    qty_uom = fields.Float(string='Quantity', required=True, default=1.0)
    bi_product_template = fields.Many2one(comodel_name='product.template', string='Product pack')
    bi_image = fields.Binary(related='product_id.image_1920', string='Image')
    price = fields.Float(related='product_id.lst_price', string='Product Price')
    uom_id = fields.Many2one(related='product_id.uom_id', string="Unit of Measure", readonly=True)
    name = fields.Char(related='product_id.name', readonly=True)

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['product_id', 'qty_uom','bi_product_template','bi_image','price','uom_id','name']
       



    @api.model
    def _load_pos_data(self, data):
        domain =[]
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        data = self.search_read(domain,fields,load=False)
        return {
        'data' : data,
        'fields': fields,
        }

    

    @api.constrains('qty_uom')
    def _check_reconcile(self):
        for product in self:
            if product.qty_uom < 1:
                raise UserError(_('Product Quantity must be 1 or greater than one'))
