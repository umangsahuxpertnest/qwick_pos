# -*- coding: utf-8 -*-
# Part of Creyox Technologies
from odoo import models, fields,api,_


class ProductRestock(models.Model):
    _name = "cr.product.restock"
    _description = "Product Restock"

    cr_product_id = fields.Many2one("product.product", string="Product")
    cr_name = fields.Char(string="Product Name")
    cr_quantity = fields.Float(string="Quantity")
    cr_state = fields.Selection([("draft", "Draft"), ("done", "Done")], string="State", default="draft")
    cr_create_datetime = fields.Datetime('Create Date')
    cr_sequence = fields.Char("Sequence")

    def action_mark_done(self):
        """Mark the restock entry as Done"""
        for record in self:
            record.cr_state = "done"

    @api.model
    def create(self, vals):
        """Overrides to add create datetime and sequence"""
        vals['cr_create_datetime'] = fields.Datetime.now()
        vals['cr_sequence'] = self.env['ir.sequence'].next_by_code('cr.product.restock')

        return super(ProductRestock, self).create(vals)

