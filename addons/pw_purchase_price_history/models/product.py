# -*- coding: utf-8 -*-

from odoo import fields, models, api


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    history_ids = fields.Many2many("product.cost.price.history", string="Cost Price History", compute="_compute_cost_price_history") 
 
    def _compute_cost_price_history(self):
        for tmpl in self:
            based_on = self.env.user.company_id.based_on
            limit = self.env.user.company_id.record_limit
            purchase_line_ids = self.env['purchase.order.line']
            history_ids = []
            if based_on == 'all':
                purchase_line_ids = self.env['purchase.order.line'].sudo().search([
                    ('product_id', 'in', self.product_variant_ids.ids),
                    ('state', 'in', ('purchase', 'done'))
                ], limit=limit, order='create_date desc')
            else :
                purchase_line_ids = self.env['purchase.order.line'].sudo().search([('product_id', 'in', self.product_variant_ids.ids), ('state', '=', based_on)], limit=limit, order='create_date desc')
            
            for line in purchase_line_ids:
                history_id = self.env['product.cost.price.history'].create({
                    'purchase_line_id': line.id,
                    'partner_id': line.order_id.partner_id.id,
                    'product_id': line.product_id.id,
                    'order_id': line.order_id.id,
                    'product_uom': line.product_uom.id,
                    'date_order': line.order_id.date_order,
                    'product_qty': line.product_qty,
                    'price_unit': line.price_unit,
                    'price_subtotal': line.price_subtotal,
                })
                history_ids.append(history_id.id)
            tmpl.history_ids = history_ids

class ProductProduct(models.Model):
    _inherit = 'product.product'

    history_ids = fields.Many2many("product.cost.price.history", string="Cost Price History", compute="_compute_cost_price_history")

    def _compute_cost_price_history(self):
        for product in self:
            based_on = self.env.user.company_id.based_on
            limit = self.env.user.company_id.record_limit
            purchase_line_ids = self.env['purchase.order.line']
            history_ids = []
            if based_on == 'all':
                purchase_line_ids = self.env['purchase.order.line'].sudo().search([
                    ('product_id', '=', product.id),
                    ('state', 'in', ('purchase', 'done'))
                ], limit=limit, order='create_date desc')
            else :
                purchase_line_ids = self.env['purchase.order.line'].sudo().search([('product_id', '=', product.id), ('state', '=', based_on)], limit=limit, order='create_date desc')
            
            for line in purchase_line_ids:
                history_id = self.env['product.cost.price.history'].create({
                    'purchase_line_id': line.id,
                    'partner_id': line.order_id.partner_id.id,
                    'product_id': line.product_id.id,
                    'order_id': line.order_id.id,
                    'date_order': line.order_id.date_order,
                    'product_qty': line.product_qty,
                    'product_uom': line.product_uom.id,
                    'price_unit': line.price_unit,
                    'price_subtotal': line.price_subtotal,
                })
                history_ids.append(history_id.id)
            product.history_ids = history_ids
