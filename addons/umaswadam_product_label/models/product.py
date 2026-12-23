# -*- coding: utf-8 -*-
from dateutil.relativedelta import relativedelta

from odoo import fields, models

# The nutrition rows of the sticker, in its order: (field key, printed name, unit printed after the value).
# Staff type the number only; the unit comes from here, so the row reads "Protein - 12.5 g".
NUTRIENTS = [
    ('energy', 'Energy / Calories', 'kcal'),
    ('protein', 'Protein', 'g'),
    ('fat', 'Total Fat', 'g'),
    ('sat_fat', 'Saturated Fat', 'g'),
    ('trans_fat', 'Trans Fat', 'g'),
    ('cholesterol', 'Cholesterol', 'mg'),
    ('sodium', 'Sodium', 'mg'),
    ('carbs', 'Carbohydrates', 'g'),
    ('fibre', 'Dietary Fibre', 'g'),
    ('sugar', 'Total Sugar', 'g'),
]
# The vitamin and mineral line: (field key, printed name). Values are a % only.
MINERALS = [
    ('vit_a', 'Vitamin A'),
    ('vit_c', 'Vitamin C'),
    ('calcium', 'Calcium'),
    ('iron', 'Iron'),
]
# Net quantity units, and the base unit each one is counted in for the unit sale price.
NET_UOMS = [('g', 'g'), ('kg', 'kg'), ('ml', 'ml'), ('l', 'L')]
NET_BASE = {'g': ('g', 1.0), 'kg': ('g', 1000.0), 'ml': ('ml', 1.0), 'l': ('ml', 1000.0)}
BULK_UNIT = {'g': 'kg', 'ml': 'L'}

_VALUE_HELP = 'Number only, per 100 g, as it should print. The unit is added on the sticker.'
_PCT_HELP = 'The % value column, as it should print (number only). Leave empty for none.'


def _plain_number(value):
    """200.0 -> '200', 1.5 -> '1.5'."""
    return ('%.3f' % value).rstrip('0').rstrip('.')


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # Same definition as in umaswadam_product_page (the website shows it there): one column,
    # whichever of the two modules is installed.
    uma_ingredients = fields.Text(string='Ingredients')

    uma_veg_mark = fields.Selection(
        [('veg', 'Vegetarian (green mark)'), ('nonveg', 'Non-vegetarian (brown mark)'), ('none', 'No mark')],
        string='Food mark', default='veg', required=True)
    uma_net_qty = fields.Float(
        string='Net quantity', digits=(12, 3),
        help='Net weight or volume of one pack, printed as "Net wt." and used for the unit sale price (USP).')
    uma_net_uom = fields.Selection(NET_UOMS, string='Net quantity unit', default='g', required=True)
    uma_shelf_life_qty = fields.Integer(
        string='Shelf life on sticker',
        help='Exp. Date on the sticker = Mfg. Date + this. Leave 0 to type the Exp. Date when printing.')
    uma_shelf_life_unit = fields.Selection(
        [('days', 'days'), ('months', 'months')], string='Shelf life unit', default='months', required=True)
    uma_mrp = fields.Float(
        string='MRP (fixed)', digits=(12, 2),
        help='Maximum retail price, including all taxes, printed on the sticker. '
             'Leave 0 to use the sales price with its sales taxes.')

    # Nutrition per 100 g, and the % value column.
    uma_nf_energy = fields.Char('Energy / Calories (kcal)', help=_VALUE_HELP)
    uma_nf_energy_pct = fields.Char('Energy %', help=_PCT_HELP)
    uma_nf_protein = fields.Char('Protein (g)', help=_VALUE_HELP)
    uma_nf_protein_pct = fields.Char('Protein %', help=_PCT_HELP)
    uma_nf_fat = fields.Char('Total Fat (g)', help=_VALUE_HELP)
    uma_nf_fat_pct = fields.Char('Total Fat %', help=_PCT_HELP)
    uma_nf_sat_fat = fields.Char('Saturated Fat (g)', help=_VALUE_HELP)
    uma_nf_sat_fat_pct = fields.Char('Saturated Fat %', help=_PCT_HELP)
    uma_nf_trans_fat = fields.Char('Trans Fat (g)', help=_VALUE_HELP)
    uma_nf_trans_fat_pct = fields.Char('Trans Fat %', help=_PCT_HELP)
    uma_nf_cholesterol = fields.Char('Cholesterol (mg)', help=_VALUE_HELP)
    uma_nf_cholesterol_pct = fields.Char('Cholesterol %', help=_PCT_HELP)
    uma_nf_sodium = fields.Char('Sodium (mg)', help=_VALUE_HELP)
    uma_nf_sodium_pct = fields.Char('Sodium %', help=_PCT_HELP)
    uma_nf_carbs = fields.Char('Carbohydrates (g)', help=_VALUE_HELP)
    uma_nf_carbs_pct = fields.Char('Carbohydrates %', help=_PCT_HELP)
    uma_nf_fibre = fields.Char('Dietary Fibre (g)', help=_VALUE_HELP)
    uma_nf_fibre_pct = fields.Char('Dietary Fibre %', help=_PCT_HELP)
    uma_nf_sugar = fields.Char('Total Sugar (g)', help=_VALUE_HELP)
    uma_nf_sugar_pct = fields.Char('Total Sugar %', help=_PCT_HELP)
    uma_nf_vit_a_pct = fields.Char('Vitamin A %', help=_PCT_HELP)
    uma_nf_vit_c_pct = fields.Char('Vitamin C %', help=_PCT_HELP)
    uma_nf_calcium_pct = fields.Char('Calcium %', help=_PCT_HELP)
    uma_nf_iron_pct = fields.Char('Iron %', help=_PCT_HELP)

    # ---------------------------------------------------------------- sticker helpers

    def _uma_sticker_net_label(self):
        """'200 g', '1.5 kg', or '' when no net quantity is set."""
        self.ensure_one()
        if self.uma_net_qty <= 0:
            return ''
        return '%s %s' % (_plain_number(self.uma_net_qty), dict(NET_UOMS)[self.uma_net_uom])

    def _uma_sticker_net_base(self):
        """Net quantity in grams or millilitres: (amount, 'g' or 'ml'), or (0.0, False)."""
        self.ensure_one()
        if self.uma_net_qty <= 0:
            return 0.0, False
        base_unit, factor = NET_BASE[self.uma_net_uom]
        return self.uma_net_qty * factor, base_unit

    def _uma_sticker_exp_date(self, mfg_date):
        """Mfg. Date + shelf life, or False when either is missing."""
        self.ensure_one()
        if not mfg_date or self.uma_shelf_life_qty <= 0:
            return False
        if self.uma_shelf_life_unit == 'days':
            return mfg_date + relativedelta(days=self.uma_shelf_life_qty)
        return mfg_date + relativedelta(months=self.uma_shelf_life_qty)

    def _uma_sticker_nutrition_rows(self):
        """[(row text, % value)] for the ten nutrition rows, e.g. ('Protein - 12.5 g', '22')."""
        self.ensure_one()
        rows = []
        for key, name, unit in NUTRIENTS:
            value = (self['uma_nf_%s' % key] or '').strip()
            text = '%s - %s %s' % (name, value, unit) if value else '%s - %s' % (name, unit)
            rows.append((text, (self['uma_nf_%s_pct' % key] or '').strip()))
        return rows

    def _uma_sticker_minerals(self):
        """[(name, % value)] for the vitamin and mineral line."""
        self.ensure_one()
        return [(name, (self['uma_nf_%s_pct' % key] or '').strip()) for key, name in MINERALS]

    def _uma_sticker_missing(self):
        """What the sticker will print empty, in a short list for the print window."""
        self.ensure_one()
        missing = []
        if self.uma_net_qty <= 0:
            missing.append('net qty')
        if self.uma_shelf_life_qty <= 0:
            missing.append('shelf life')
        if not (self.uma_ingredients or '').strip():
            missing.append('ingredients')
        if not any((self['uma_nf_%s' % key] or '').strip() for key, _name, _unit in NUTRIENTS):
            missing.append('nutrition')
        return missing

    def action_uma_print_stickers(self):
        variants = self.product_variant_ids
        return self.env['umaswadam.sticker.wizard']._open_for(
            [(variant, 1, '') for variant in variants], source=', '.join(self.mapped('name')))


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def _uma_sticker_mrp(self):
        """The fixed MRP, or the sales price with the product's sales taxes (all taxes included)."""
        self.ensure_one()
        template = self.product_tmpl_id
        if template.uma_mrp > 0:
            return template.uma_mrp
        company = self.env.company
        taxes = self.taxes_id._filter_taxes_by_company(company)
        price = self.lst_price
        if not taxes:
            return price
        return taxes.compute_all(price, currency=company.currency_id, quantity=1.0, product=self)['total_included']

    def _uma_sticker_usp(self, mrp):
        """Unit sale price text after "Rs.": '0.37 per g' under 1 kg (1 L), '350.00 per kg' from 1 kg (1 L) up.
        Empty when the MRP or the net quantity is missing."""
        self.ensure_one()
        amount, base_unit = self.product_tmpl_id._uma_sticker_net_base()
        if amount <= 0 or not mrp or mrp <= 0:
            return ''
        if amount < 1000:
            return '%.2f per %s' % (mrp / amount, base_unit)
        return '%.2f per %s' % (mrp / (amount / 1000.0), BULK_UNIT[base_unit])

    def action_uma_print_stickers(self):
        return self.env['umaswadam.sticker.wizard']._open_for(
            [(variant, 1, '') for variant in self], source=', '.join(self.mapped('display_name')))
