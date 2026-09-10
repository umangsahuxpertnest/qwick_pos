# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models, tools, _


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    product_barcode = fields.One2many('product.barcode', 'product_tmpl_id',string='Product Multi Barcodes')
    company_barcode_id = fields.Many2one('res.company', 'company', default=lambda self: self.env.user.company_id)
    multi_barcode_for_product = fields.Boolean(related='company_barcode_id.multi_barcode_for_product', string="Multi Barcode For Product")
    pos_data_text = fields.Char('pos data')


    def _sync_barcode_record(self):
        Barcode = self.env['product.barcode']
        for rec in self:
            if not rec.barcode:
                continue
            existing = Barcode.search([
                ('product_tmpl_id', '=', rec.id),
                ('barcode', '=', rec.barcode),
            ], limit=1)
            if not existing:
                Barcode.create({
                    'barcode': rec.barcode,
                    'product_tmpl_id': rec.id,
                })

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._sync_barcode_record()
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'barcode' in vals:
            self._sync_barcode_record()
        return res


    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        products = super(ProductTemplate, self).name_search(name=name, args=args, operator=operator, limit=limit)
        if name:
            barcodes = self.env['product.barcode'].sudo().search([('barcode', operator, name)])
            if barcodes:
                barcode_products = barcodes.mapped('product_tmpl_id')
                if barcode_products:
                    return [(product.id, product.name) for product in barcode_products] + products
        return products

class ProductInherit(models.Model):
    _inherit = 'product.product'

    pos_data_text = fields.Char('pos data')


    def _sync_barcode_record(self):
        Barcode = self.env['product.barcode']
        for rec in self:
            if not rec.barcode:
                continue
            existing = Barcode.search([
                ('product_tmpl_id', '=', rec.product_tmpl_id.id),
                ('barcode', '=', rec.barcode),
            ], limit=1)
            if not existing:
                Barcode.create({
                    'barcode': rec.barcode,
                    'product_tmpl_id': rec.product_tmpl_id.id,
                })

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._sync_barcode_record()
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'barcode' in vals:
            self._sync_barcode_record()
        return res



    @api.model
    def name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        products = super(ProductInherit, self).name_search(name=name, args=args, operator=operator, limit=limit)
        if name:
            barcodes = self.env['product.barcode'].sudo().search([('barcode', operator, name)])
            if barcodes:
                barcode_products = barcodes.mapped('product_id')
                if barcode_products:
                    return [(product.id, product.name) for product in barcode_products] + products
        return products


class Barcode(models.Model):
    _name = 'product.barcode'
    _description = "Product Barcode"

    product_id = fields.Many2one('product.product', related='product_tmpl_id.product_variant_id')
    barcode = fields.Char(string='Barcode',required=True)
    product_tmpl_id = fields.Many2one('product.template')
    company_id = fields.Many2one('res.company', 'Company', default=lambda self: self.env.user.company_id)
    multi_barcode_for_product = fields.Boolean(related='company_id.multi_barcode_for_product', string="Multi Barcode For Product")
    model_ids = fields.Many2one('ir.model',string ='Used For')
    packaging_id = fields.Many2one(
        'product.packaging',
        string="Product Packages",
        domain="[('product_id', '=', product_id)]"
    )

    @api.onchange('product_id')
    def _onchange_product_id(self):
        if self.product_id:
            self = self.with_context(current_product_id=self.product_id.id)



    @api.constrains('barcode')
    def _update_barcode(self):
        for rec in self:
            rec.product_id.product_tmpl_id.description = rec.barcode
            rec.product_id.description = rec.barcode

    # _sql_constraints = [
    #     ('uniq_barcode', 'unique(barcode)', "A barcode can only be assigned to one product !"),
    # ]
