# -*- coding: utf-8 -*-
from odoo import fields, models
from odoo.tools import float_compare

from odoo.addons.umaswadam_pincode.tools import squash, state_words


def _norm(text):
    """Lower case, no spaces: 'Gandhinagar', 'gandhinagar ' and 'Gandhi Nagar' are the same city."""
    return squash(text)


class DeliveryCarrier(models.Model):
    _inherit = 'delivery.carrier'

    delivery_type = fields.Selection(
        selection_add=[('uma_zone', 'Zone charge (PIN code zone, order weight)')],
        ondelete={'uma_zone': 'set default'},
    )
    uma_rate_same_city = fields.Float(string='Same city as the company', default=30.0)
    uma_rate_same_state = fields.Float(string='Another city, same state', default=35.0)
    uma_rate_other_state = fields.Float(string='Another state', default=90.0)
    uma_double_from_kg = fields.Float(
        string='Double the charge from (kg)',
        default=1.0,
        digits=(12, 3),
        help="An order that weighs this much or more pays twice its zone's charge; a lighter order pays the "
             "charge once. With 1 kg: 900 g pays the charge, 1 kg and 3 kg pay double. 0 never doubles.",
    )
    uma_same_city_districts = fields.Char(
        string='Same-city districts',
        help="Postal districts charged the same-city rate, separated by commas, spelled as India Post spells "
             "them (for example: Ahmedabad, Gandhi Nagar). Empty means the company's city.",
    )

    # === Zone ===

    def _uma_same_city_keys(self, company_partner):
        """The same-city districts, compared without case or spaces."""
        self.ensure_one()
        company_partner = company_partner.sudo()  # a signed-in customer may not read the company's contact
        names = (self.uma_same_city_districts or '').split(',')
        keys = {squash(name) for name in names if squash(name)}
        if not keys and squash(company_partner.city):
            keys = {squash(company_partner.city)}
        return keys

    def _uma_same_city_label(self, company_partner):
        """How the same-city zone is named to customers: the districts as typed, or the company's city."""
        self.ensure_one()
        company_partner = company_partner.sudo()
        names = [name.strip() for name in (self.uma_same_city_districts or '').split(',') if name.strip()]
        return ', '.join(names) or (company_partner.city or '')

    def _uma_zone_for_place(self, districts, state_name, company_partner):
        """Zone of a place India Post gave: same city when any of its districts is a same-city district (a
        pincode can span two districts), same state when its state is the company's, otherwise another state."""
        self.ensure_one()
        company_partner = company_partner.sudo()
        keys = self._uma_same_city_keys(company_partner)
        if any(squash(district) in keys for district in districts or []):
            return 'same_city'
        company_state = company_partner.state_id.name
        if state_name and company_state and state_words(state_name) == state_words(company_state):
            return 'same_state'
        return 'other_state'

    def _uma_zone_for_partner(self, partner, company_partner):
        """Zone of a delivery address. An Indian pincode decides it, from India Post's district and state, so
        a mistyped city does not change the charge. Without a usable pincode (another country, or India Post
        cannot be reached), the typed city and state decide, as before."""
        self.ensure_one()
        company_partner = company_partner.sudo()
        if partner.country_id.code == 'IN' or (not partner.country_id and company_partner.country_id.code == 'IN'):
            place = self.env['umaswadam.pincode.place'].sudo()._uma_place(partner.zip)
            if place:
                return self._uma_zone_for_place(place['districts'], place['state'], company_partner)
        if _norm(partner.city) and _norm(partner.city) in self._uma_same_city_keys(company_partner):
            return 'same_city'
        if partner.state_id and partner.state_id == company_partner.state_id:
            return 'same_state'
        return 'other_state'

    def _uma_zone_price(self, zone):
        self.ensure_one()
        return {
            'same_city': self.uma_rate_same_city,
            'same_state': self.uma_rate_same_state,
            'other_state': self.uma_rate_other_state,
        }[zone]

    def _uma_zone_rate(self, partner, company_partner):
        """The zone's charge for a delivery address, before the weight rule."""
        return self._uma_zone_price(self._uma_zone_for_partner(partner, company_partner))

    def _uma_weight_factor(self, weight_kg):
        """2 for an order of the 'Double the charge from' weight or more, otherwise 1. Grams decide, so four
        250 g packs (1.000 kg) are doubled and 990 g is not."""
        self.ensure_one()
        limit = self.uma_double_from_kg
        if limit > 0 and float_compare(weight_kg or 0.0, limit, precision_digits=3) >= 0:
            return 2
        return 1

    # === Delivery provider hooks ===

    def uma_zone_rate_shipment(self, order):
        self.ensure_one()
        partner = order.partner_shipping_id or order.partner_id
        company_partner = order.company_id.partner_id
        factor = self._uma_weight_factor(order._get_estimated_weight())
        price = self._uma_zone_rate(partner, company_partner) * factor
        return {'success': True, 'price': price, 'error_message': False, 'warning_message': False}

    def uma_zone_send_shipping(self, pickings):
        return [{'exact_price': False, 'tracking_number': False} for _picking in pickings]

    def uma_zone_get_tracking_link(self, picking):
        return False

    def uma_zone_cancel_shipment(self, pickings):
        return True
