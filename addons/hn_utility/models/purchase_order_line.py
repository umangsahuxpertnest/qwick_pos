from odoo import models, fields, api

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    packaging_price = fields.Float(
        string="pkg Price",
        help="Price for the product package"
    )
    markup = fields.Float(
        string="Markup",
        compute='_compute_markup',
        help="Markup based on packaging price"
    )
    margin = fields.Float(
        string="Margin",
        compute='_compute_margin',
        help="Margin percentage based on packaging price"
    )
    on_hand_quantity = fields.Float(
        string="On-Hand Quantity",
        related='product_id.qty_available',
        store=True,
        help="Current available quantity in stock"
    )
    product_packaging_id=fields.Many2one('product.packaging',string='pkg ')
    product_packaging_qty=fields.Float('pkg Quantity')
    is_above_cost = fields.Boolean(
        compute="_compute_is_above_cost",
        string="Above Cost",
        store=False,
    )

    def _compute_is_above_cost(self):
        for line in self:
            line.is_above_cost = line.price_unit > line.product_cost

    @api.onchange('product_packaging_id', 'packaging_price','product_template_id','product_packaging_qty')
    def cr_onchange_packaging_price(self):
        if self.packaging_price and self.product_packaging_id.qty:
            price_unit = self.packaging_price / self.product_packaging_id.qty
            self.update({
                'price_unit': price_unit
            })
        else:
            self.price_unit = self.product_template_id.standard_price
    
    def _compute_price_unit_and_date_planned_and_name(self):

        super(PurchaseOrderLine,self)._compute_price_unit_and_date_planned_and_name()

        for line in self:
            line.cr_onchange_packaging_price()

    @api.depends('product_template_id')
    def _compute_markup(self):
        for rec in self:
            rec.markup = (
                rec.product_packaging_id.cost_markup_percentage
                if rec.product_packaging_id
                else rec.product_template_id.cost_markup_percentage
            )

    @api.depends('product_template_id')
    def _compute_margin(self):
        for rec in self:
            rec.margin = (
                rec.product_packaging_id.sale_markup_percentage
                if rec.product_packaging_id
                else rec.product_template_id.sale_markup_percentage
            )
