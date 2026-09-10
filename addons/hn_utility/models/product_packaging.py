from odoo import models, fields, api
from odoo.tools import float_compare


class ProductPackaging(models.Model):
    _inherit = 'product.packaging'

    cost = fields.Float(
        string='Cost',
        compute='compute_cost',
        inverse='inverse_cost',
        store=True,
        readonly=False,
        help='Cost of one package. Calculated from quantity and product standard '
             'price until a different figure is typed in, which is then kept.'
    )
    is_manual_cost = fields.Boolean(
        string='Manual Cost',
        copy=False,
        help='Set when the package cost was typed in rather than calculated from '
             'the product standard price. Clears itself as soon as the typed cost '
             'matches the calculation again.'
    )
    manual_cost = fields.Float(
        string='Typed Cost',
        copy=False,
        help='The hand-typed package cost that `cost` is held at while '
             '`is_manual_cost` is set.'
    )
    cost_markup_percentage = fields.Float(
        string='Markup %',
        store=True,
        help='Percentage to calculate sale price based on cost.'
    )
    sale_markup_percentage = fields.Float(
        string='Margin %',
        compute='compute_sale_markup_percentage',
        store=True,
        readonly=True,
        help='Margin percentage based on sale price and cost.'
    )
    list_price = fields.Float(
        string='Sale Price',
        store=True,
        help='Editable field for setting the sale price.'
    )
    
    cr_is_case = fields.Boolean(string='Is Case')

    @api.depends('qty', 'product_id.standard_price', 'is_manual_cost', 'manual_cost')
    def compute_cost(self):
        """
        Calculates the total cost of the package based on the product's single unit cost and quantity.

        A package whose cost was typed in by hand (`is_manual_cost`) keeps that
        figure instead: the calculation is the default, not a ceiling.
        """
        for rec in self:
            if rec.is_manual_cost:
                rec.cost = rec.manual_cost
            else:
                rec.cost = rec._calculated_cost()
            rec.onchange_cost_markup_percentage()

    def _calculated_cost(self):
        """The cost this package would have if nobody had typed one in."""
        self.ensure_one()
        return (self.product_id.standard_price or 0) * self.qty

    def inverse_cost(self):
        """
        Stores a hand-typed package cost.

        A write only counts as manual when the figure differs from the
        calculation, which is what keeps the flag off in the two cases where the
        client posts a cost it never really edited: the create payload of a new
        line (every writable field is sent) and a re-save of an untouched one.
        Typing the calculated figure back in hands the package to the
        calculation again.
        """
        digits = self.env['decimal.precision'].precision_get('Product Price')
        for rec in self:
            if float_compare(rec.cost, rec._calculated_cost(), precision_digits=digits) == 0:
                rec.is_manual_cost = False
                rec.manual_cost = 0
            else:
                rec.manual_cost = rec.cost
                rec.is_manual_cost = True

    @api.onchange('cost')
    def onchange_cost(self):
        """
        Re-prices the package the moment a cost is typed, so the drawer shows
        the same Sale price / Margin the save would produce.
        """
        for rec in self:
            rec.onchange_cost_markup_percentage()

    @api.onchange('cost_markup_percentage')
    def onchange_cost_markup_percentage(self):
        """
        Recalculates the sale price and margin when the markup percentage changes.
        """
        for rec in self:
            if rec.cost > 0:
                rec.list_price = rec.cost * (1 + (rec.cost_markup_percentage / 100))
                rec.sale_markup_percentage = ((rec.list_price - rec.cost) / rec.list_price) * 100 if rec.list_price > 0 else 0
            else:
                rec.list_price = 0
                rec.sale_markup_percentage = 0

    @api.onchange('list_price')
    def onchange_list_price(self):
        """
        Recalculates the markup and margin when the sale price changes.
        """
        for rec in self:
            if rec.cost > 0:
                rec.cost_markup_percentage = ((rec.list_price - rec.cost) / rec.cost) * 100
                rec.sale_markup_percentage = ((rec.list_price - rec.cost) / rec.list_price) * 100 if rec.list_price > 0 else 0
            else:
                rec.cost_markup_percentage = 0
                rec.sale_markup_percentage = 0

    @api.depends('cost', 'list_price')
    def compute_sale_markup_percentage(self):
        """
        Computes the margin percentage based on the sale price and cost.
        """
        for rec in self:
            if rec.cost > 0 and rec.list_price > 0:
                rec.sale_markup_percentage = ((rec.list_price - rec.cost) / rec.list_price) * 100
            else:
                rec.sale_markup_percentage = 0
    
    @api.model_create_multi
    def create(self, vals_list):
        """
        Overrides the create method to trigger recalculations after record creation.
        """
        records = super().create(vals_list)
        for rec in records:
            rec._recalculate_fields()
        return records

    def _recalculate_fields(self):
        """
        Triggers recalculations for dependent fields.
        """
        for rec in self:
            if rec.cost > 0:
                if rec.cost_markup_percentage > 0:
                    rec.list_price = rec.cost * (1 + (rec.cost_markup_percentage / 100))
                rec.sale_markup_percentage = ((rec.list_price - rec.cost) / rec.list_price) * 100 if rec.list_price > 0 else 0


    