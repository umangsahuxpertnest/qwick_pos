# -*- coding: utf-8 -*-

from odoo import fields, models, api


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    sale_history_ids = fields.One2many("product.sale.price.history",
        'product_id',
        string="Sale Price History") 
 
    def write(self, vals):
        if 'list_price' in vals:
            history_ids = self.env['product.sale.price.history'].search([
                ('product_id', '=', self.id)
            ], order='id desc')
            company_id = self.env.user.company_id
            limit = company_id.sale_record_limit
            if len(history_ids) >= limit:
                history_ids[limit-1:].sudo().unlink()
            rec = self.env['product.sale.price.history'].create({
                'product_id': self.id,
                'new_price': vals.get('list_price'),
                'old_price': self.list_price, 
                'user_id': self.env.user.id,
                'date': fields.Datetime.now(),
            })
        return super(ProductTemplate, self).write(vals)



class ProductPackaging(models.Model):
    _inherit = 'product.packaging'

    def write(self, vals):
        # Iterate through each record in `self` to handle multiple records
        for record in self:
            
            if 'list_price' in vals:  # Check if 'list_price' is in the vals dictionary
                self.env['product.sale.price.history'].create({
                    'product_id': record.product_id.product_tmpl_id.id,
                    'new_price': vals.get('list_price'),  # Same for all records
                    'old_price': record.list_price,  # Specific to each record
                    'user_id': self.env.user.id,
                    'date': fields.Datetime.now(),
                    'cr_packaging_name': record.name
                })
        return super(ProductPackaging, self).write(vals)
