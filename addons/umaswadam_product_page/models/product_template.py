# -*- coding: utf-8 -*-
from odoo import _, fields, models
from odoo.osv import expression

# The shop's "Bestselling Products" (theme landing page) takes the top eight by units sold.
BESTSELLER_COUNT = 8


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    uma_ingredients = fields.Text(string='Ingredients')
    uma_nutrition = fields.Html(
        string='Nutritional facts',
        help='Shown in the Nutritional Facts tab. A table works well.',
    )
    uma_faq = fields.Html(
        string='FAQ',
        help='Shown in the FAQ tab. Put each question in bold, with its answer below it.',
    )
    uma_shelf_life = fields.Char(string='Shelf life', help='For example "6 months from packing".')
    uma_storage_instructions = fields.Text(string='Storage instructions')

    def _uma_review_summary(self):
        """Approved reviews of this product: count, average stars, written and video reviews."""
        self.ensure_one()
        reviews = self.env['uma.review'].sudo().search(
            [('product_id', '=', self.id), ('state', '=', 'approved')])
        count = len(reviews)
        average = sum(reviews.mapped('rating')) / float(count) if count else 0.0
        return {
            'count': count,
            'average': average,
            'average_label': '%.1f' % average,
            'stars': int(round(average)),
            'written': reviews.filtered(lambda r: r.review_type == 'written'),
            'videos': reviews.filtered(lambda r: r.review_type == 'video'),
        }

    def _uma_is_bestseller(self):
        """In the top sellers of the shop and sold at least once. Public visitors cannot read sales_count."""
        self.ensure_one()
        product = self.sudo()
        if not product.sales_count:
            return False
        website = self.env['website'].get_current_website()
        top = self.env['product.template'].sudo().search(
            website.sale_product_domain(), order='website_sequence, id',
        ).sorted(key=lambda p: -p.sales_count)[:BESTSELLER_COUNT]
        return product in top

    def _uma_badges(self, has_discount):
        """Labels for the product badges: special offer and bestseller. Nothing else is automatic."""
        self.ensure_one()
        badges = []
        if has_discount:
            badges.append(_('Special offer'))
        if self._uma_is_bestseller():
            badges.append(_('Bestseller'))
        return badges

    def _uma_related_products(self, limit=8):
        """Published products from the same eCommerce category, for "You may also like"."""
        self.ensure_one()
        if not self.public_categ_ids:
            return self.browse()
        website = self.env['website'].get_current_website()
        domain = expression.AND([
            [('id', '!=', self.id), ('public_categ_ids', 'in', self.public_categ_ids.ids)],
            website.sale_product_domain(),
        ])
        return self.env['product.template'].search(domain, limit=limit, order='website_sequence, id')

    def _uma_zone_carrier(self):
        """The published zone-charge method ("Delivery charge"), if any."""
        return self.env['delivery.carrier'].sudo().search(
            [('delivery_type', '=', 'uma_zone'), ('is_published', '=', True)], limit=1)

    def _uma_zone_for_place(self, districts, state_name):
        """Which delivery zone a pincode's postal districts and state fall in: the checkout's own rule
        (umaswadam_delivery), so the product page and the checkout always agree."""
        self.ensure_one()
        company_partner = (self.company_id or self.env.company).partner_id
        carrier = self._uma_zone_carrier()
        if not carrier:
            return 'other_state'
        return carrier._uma_zone_for_place(districts, state_name, company_partner)

    def _uma_delivery_double_from(self):
        """The weight from which delivery costs double, as text for the charge table ("1", "1.5"). Empty when
        the method never doubles (its "Double the charge from" weight is 0)."""
        self.ensure_one()
        carrier = self._uma_zone_carrier()
        if not carrier or carrier.uma_double_from_kg <= 0:
            return ''
        return ('%.3f' % carrier.uma_double_from_kg).rstrip('0').rstrip('.')

    def _uma_delivery_options(self):
        """Delivery charges in each zone, from the 'Delivery charge' method: 'price' for an order under the
        doubling weight (None when this product alone reaches it), 'heavy_price' for an order of that weight or
        more (None when the method never doubles).

        Empty when no published zone-charge method exists, which hides the delivery card's charge table.
        """
        self.ensure_one()
        carrier = self._uma_zone_carrier()
        if not carrier:
            return []
        company_partner = (self.company_id or self.env.company).partner_id
        city = carrier._uma_same_city_label(company_partner)
        state = company_partner.state_id.name or ''
        doubles = carrier.uma_double_from_kg > 0
        light = carrier._uma_weight_factor(self.weight) == 1  # one unit of this product stays under the weight
        zones = [
            ('same_city',
             _('Same city (%s)', city) if city else _('Same city'),
             carrier.uma_rate_same_city, carrier.uma_eta_same_city),
            ('same_state',
             _('Another city in %s', state) if state else _('Another city in the same state'),
             carrier.uma_rate_same_state, carrier.uma_eta_same_state),
            ('other_state',
             _('Another state'),
             carrier.uma_rate_other_state, carrier.uma_eta_other_state),
        ]
        return [{
            'zone': zone,
            'label': label,
            'price': rate if light else None,
            'heavy_price': rate * 2 if doubles else None,
            'days': days,
            'date_label': carrier._uma_expected_label(days),
        } for zone, label, rate, days in zones]
