# -*- coding: utf-8 -*-

from odoo import fields, models, _, api
from odoo.tools.translate import _


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    current_price = fields.Char(string='Current Price', readonly=True)

    price_calculation_type = fields.Selection([
        ('fixed', 'Fixed'),
        ('percentage', 'Discount'),
        ('formula', 'Formula')
    ], string='Computation', default=False)

    tarifa = fields.Many2one('product.pricelist', 'Pricelist', default=False)

    fixed_price_amount = fields.Float(string='Fixed Price')
    discounted_price_amount = fields.Float(string='Discount')

    based_on_formula = fields.Selection([
        ('list_price', 'Sales Price'),
        ('standard_price', 'Cost'),
        ('pricelist', 'Other Pricelist'),
    ], string='Based on', default='list_price')
    base_pricelist_id = fields.Many2one('product.pricelist', 'Other Pricelist', default=False)
    extra_fee_formula = fields.Float(string='Extra Fee')
    rounding_formula = fields.Float(string='Rounding Method')
    min_margin_formula = fields.Float(
        string='Min. Price Margin',
        digits='Product Price',
        help="Specify the minimum amount of margin over the base price.")
    max_margin_formula = fields.Float(
        string="Max. Price Margin",
        digits='Product Price',
        help="Specify the maximum amount of margin over the base price.")

    rrm_pricelist_ids = fields.One2many('rrm.pricelist.line', 'rrm_pricelist_id', compute="compute_rrm_pricelist")

    @api.model
    def create(self, values):
        product = super(ProductTemplate, self).create(values)

        product.compute_rrm_pricelist()

        return product

    def compute_rrm_pricelist(self):
        for rec in self:
            try:
                product_pricelist_items = self.env['product.pricelist.item'].search([])

                product_pricelist_item = []

                for item in product_pricelist_items:
                    if ((item.product_tmpl_id and item.product_tmpl_id.id == rec.id) or not item.product_tmpl_id) and item.display_applied_on == '1_product':

                        product_pricelist_item.append(item)

                    if ((item.categ_id and item.categ_id.id == rec.categ_id.id) or not item.categ_id) and item.display_applied_on == '2_product_category':

                        product_pricelist_item.append(item)

                if not product_pricelist_item:
                    rec.rrm_pricelist_ids = [(5, 0, 0)]
                    continue

                vals = []
                for line in product_pricelist_item:
                    pricelist_vals = {
                        'pricelist_id': line.pricelist_id.id,
                        'price': line.pricelist_id.currency_id.round(
                            line.pricelist_id._price_get(rec.product_variant_id, line.min_quantity)[
                                line.pricelist_id.id]
                        ),
                        'product_tmpl_id': rec.id,
                        'price_type': line.compute_price,
                        'discount': line.percent_price if line.compute_price == 'percentage' else 0.0,
                        'min_qty': line.min_quantity,
                        'date_start': line.date_start,
                        'base_pricelist_id': line.base_pricelist_id.id,
                        'rrm_pricelist_id': rec.id,
                        'price_discount': line.price_discount or 0.0,
                        'price_round': line.price_round or 0.0,
                        'price_surcharge': line.price_surcharge or 0.0,
                        'price_min_margin': line.price_min_margin or 0.0,
                        'base': line.base if line.base else None,
                    }

                    vals.append(pricelist_vals)

                if vals:
                    rec.rrm_pricelist_ids = [(5, 0, 0)]
                    for val in vals:
                        self.env['rrm.pricelist.line'].create(val)

            except Exception as e:
                continue

    @api.onchange('tarifa')
    def campos_base_tarifas(self):
        pricelist = self.tarifa
        id_pricelist = pricelist.id
        record_id = self._origin.id if self._origin.id else self.id

        if record_id:
            pricelist = self.env['product.pricelist'].search([('active', '=', True), ('id', '=', id_pricelist)])
            obj_id_tarifa = self.env['product.pricelist.item'].search(
                [('product_tmpl_id', '=', record_id), ('pricelist_id', '=', id_pricelist)])

            if pricelist:
                if not obj_id_tarifa:
                    self.current_price = None
                    self.price_calculation_type = None
                elif len(obj_id_tarifa) > 1:
                    self.current_price = None
                    self.price_calculation_type = None
                    return {
                        'warning': {
                            'title': "More than one price for same product",
                            'message': f"The price for this product is specified more than one time in {self.tarifa.name}"
                        }
                    }

                if pricelist._context.get('product_temp_id', False):
                    product_variant_id = \
                        self.env['product.template'].browse(
                            pricelist._context.get('product_temp_id')).product_variant_ids[
                            0]
                    result = pricelist._price_get(product_variant_id, 1)

                    self.current_price = str(pricelist.currency_id.round(result[pricelist.id]))
                    if pricelist.currency_id.position == 'after':
                        self.current_price = str(
                            round(float(self.current_price), 2)) + ' ' + pricelist.currency_id.symbol
                    else:
                        self.current_price = pricelist.currency_id.symbol + ' ' + str(
                            round(float(self.current_price), 2))

                elif pricelist._context.get('product_id', False):
                    product_id = pricelist._context.get('product_id')
                    product_variant_id = self.env['product.product'].browse(product_id)
                    result = pricelist._price_get(product_variant_id, 1.0)

                    self.current_price = str(obj_id_tarifa.currency_id.round(result[pricelist.id]))
                    if pricelist.currency_id.position == 'after':
                        self.current_price = str(
                            round(float(self.current_price), 2)) + ' ' + pricelist.currency_id.symbol
                    else:
                        self.current_price = pricelist.currency_id.symbol + ' ' + str(
                            round(float(self.current_price), 2))

                else:
                    self.current_price = 0

                self.price_calculation_type = obj_id_tarifa.compute_price

                if obj_id_tarifa.compute_price == 'fixed':
                    self.fixed_price_amount = obj_id_tarifa.fixed_price
                elif obj_id_tarifa.compute_price == 'percentage':
                    self.discounted_price_amount = obj_id_tarifa.percent_price
                elif obj_id_tarifa.compute_price == 'formula':
                    self.based_on_formula = obj_id_tarifa.base
                    if self.based_on_formula == 'pricelist':
                        self.base_pricelist_id = obj_id_tarifa.base_pricelist_id
                    self.discounted_price_amount = obj_id_tarifa.price_discount
                    self.extra_fee_formula = obj_id_tarifa.price_surcharge
                    self.rounding_formula = obj_id_tarifa.price_round
                    self.max_margin_formula = obj_id_tarifa.price_max_margin
                    self.min_margin_formula = obj_id_tarifa.price_min_margin
            else:
                self.current_price = None
                self.price_calculation_type = None

    def change_price(self):
        id_tarifa = int(self.tarifa)
        obj_tarifa_prod = self.env['product.pricelist.item'].search(
            [('pricelist_id', '=', id_tarifa), ('product_tmpl_id', '=', self.id)])
        if obj_tarifa_prod:
            if self.price_calculation_type == 'fixed':
                obj_tarifa_prod.update({
                    'compute_price': self.price_calculation_type,
                    'fixed_price': self.fixed_price_amount,
                    'base_pricelist_id': False,
                    'base': 'list_price',
                    'applied_on': '1_product'
                })

            elif self.price_calculation_type == 'percentage':
                obj_tarifa_prod.update({
                    'compute_price': self.price_calculation_type,
                    'percent_price': self.discounted_price_amount,
                    'base_pricelist_id': False,
                    'base': 'list_price',
                    'applied_on': '1_product',
                })

            elif self.price_calculation_type == 'formula':
                obj_tarifa_prod.update({
                    'compute_price': self.price_calculation_type,
                    'price_discount': self.discounted_price_amount,
                    'base_pricelist_id': self.base_pricelist_id.id if self.base_pricelist_id else False,
                    'base': self.based_on_formula,
                    'price_surcharge': self.extra_fee_formula,
                    'price_round': self.rounding_formula,
                    'price_max_margin': self.max_margin_formula,
                    'price_min_margin': self.min_margin_formula,
                    'applied_on': '1_product',
                })


        else:
            creation_dict = {
                'pricelist_id': id_tarifa,
                'product_tmpl_id': self.id,
                'applied_on': '1_product',
                'base': self.based_on_formula,
                'compute_price': self.price_calculation_type,
            }

            if self.price_calculation_type == 'fixed':
                creation_dict.update({
                    'fixed_price': self.fixed_price_amount,
                })
                self.env['product.pricelist.item'].create(creation_dict)

            elif self.price_calculation_type == 'percentage':
                creation_dict.update({
                    'percent_price': self.discounted_price_amount
                })
                self.env['product.pricelist.item'].create(creation_dict)

            elif self.price_calculation_type == 'formula':
                creation_dict.update({
                    'price_discount': self.discounted_price_amount,
                    'price_surcharge': self.extra_fee_formula,
                    'price_round': self.rounding_formula,
                    'price_max_margin': self.max_margin_formula,
                    'price_min_margin': self.min_margin_formula,
                    'base_pricelist_id': self.base_pricelist_id.id if self.base_pricelist_id else False
                })
                self.env['product.pricelist.item'].create(creation_dict)

        self.campos_base_tarifas()


class RrmPricelistLine(models.Model):
    _name = 'rrm.pricelist.line'

    rrm_pricelist_id = fields.Many2one('product.template')
    pricelist_id = fields.Many2one('product.pricelist')
    price = fields.Float(string="Price")
    product_tmpl_id = fields.Many2one('product.template', string='Product')
    price_type = fields.Selection([
        ('fixed', 'Fixed Price'),
        ('percentage', 'Discount'),
        ('formula', 'Formula')
    ], string="Price Type")
    discount = fields.Float(string="Discount (%)")
    min_qty = fields.Float(string="Min Quantity")
    date_start = fields.Char(string="Validity Period")
    base_pricelist_id = fields.Many2one('product.pricelist', string="Base Pricelist")
    base =  fields.Selection([
        ('list_price', 'Fixed Price'),
        ('standard_price', 'Discount'),
        ('pricelist', 'Formula')
    ], string="Based Price")
    price_discount = fields.Float( string="Price Discount")
    price_round = fields.Float(string="Round off to")
    price_surcharge = fields.Float(string="Extra Fee")
    price_min_margin = fields.Float(string="Margins")
