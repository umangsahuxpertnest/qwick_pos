# -*- coding: utf-8 -*-
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

FETCH = 'odoo.addons.umaswadam_pincode.models.pincode_place.fetch_place'


@tagged('post_install', '-at_install', 'umaswadam_delivery')
class TestPincodeZone(TransactionCase):
    """The delivery zone comes from the PIN code's postal district and state. No network: the India Post answers
    are saved places, and fetches are replaced."""

    def setUp(self):
        super().setUp()
        from odoo.addons.umaswadam_pincode.models import pincode_place
        pincode_place._not_found.clear()
        india = self.env['res.country'].search([('code', '=', 'IN')], limit=1)
        State = self.env['res.country.state']
        self.india = india
        self.gj = State.search([('country_id', '=', india.id), ('code', '=', 'GJ')], limit=1)
        self.mh = State.search([('country_id', '=', india.id), ('code', '=', 'MH')], limit=1)
        self.company_partner = self.env.company.partner_id
        self.company_partner.write({'city': 'Ahmedabad', 'state_id': self.gj.id, 'country_id': india.id,
                                    'zip': '382721'})
        Place = self.env['umaswadam.pincode.place']
        Place.search([]).unlink()  # start from no saved answers (the database may hold real ones)
        for pincode, districts, state in (
            ('380001', 'Ahmedabad', 'Gujarat'),
            ('382721', 'Gandhi Nagar', 'Gujarat'),
            ('382424', 'Ahmedabad, Gandhi Nagar', 'Gujarat'),
            ('395003', 'Surat', 'Gujarat'),
            ('400001', 'Mumbai', 'Maharashtra'),
        ):
            Place.create({'pincode': pincode, 'districts': districts, 'state_name': state})
        product = self.env['product.product'].create({'name': 'Zone test service', 'type': 'service'})
        self.carrier = self.env['delivery.carrier'].create({
            'name': 'Zone test', 'delivery_type': 'uma_zone', 'product_id': product.id, 'is_published': True,
            'uma_same_city_districts': 'Ahmedabad',
            'uma_rate_same_city': 25, 'uma_rate_same_state': 30, 'uma_rate_other_state': 60,
        })

    def _address(self, zip_code, city, state=None, country=None):
        return self.env['res.partner'].create({
            'name': 'Zone test %s' % zip_code, 'zip': zip_code, 'city': city,
            'state_id': (state or self.gj).id, 'country_id': (country or self.india).id,
        })

    def _rate(self, partner):
        return self.carrier._uma_zone_rate(partner, self.company_partner)

    def test_ahmedabad_pincode_is_same_city(self):
        self.assertEqual(self._rate(self._address('380001', 'Ahmedabad')), 25)

    def test_mistyped_city_is_charged_by_its_pincode(self):
        # The live cart S00049 typed "AHEMDABAD". The PIN code decides now.
        self.assertEqual(self._rate(self._address('380001', 'AHEMDABAD')), 25)

    def test_gandhinagar_pincode_is_same_state_even_if_typed_ahmedabad(self):
        # 382721 is in Gandhi Nagar district (India Post). Only Ahmedabad district is same city.
        self.assertEqual(self._rate(self._address('382721', 'Ahmedabad')), 30)

    def test_pincode_in_two_districts_counts_as_same_city(self):
        self.assertEqual(self._rate(self._address('382424', 'Chandkheda')), 25)

    def test_other_city_same_state(self):
        self.assertEqual(self._rate(self._address('395003', 'Surat')), 30)

    def test_pincode_state_wins_over_typed_state(self):
        self.assertEqual(self._rate(self._address('400001', 'Ahmedabad', state=self.gj)), 60)

    def test_districts_list_can_add_gandhinagar(self):
        self.carrier.uma_same_city_districts = 'Ahmedabad, Gandhi Nagar'
        self.assertEqual(self._rate(self._address('382721', 'Ahmedabad')), 25)
        self.carrier.uma_same_city_districts = 'ahmedabad,gandhinagar'  # case and spaces do not matter
        self.assertEqual(self._rate(self._address('382721', 'Ahmedabad')), 25)

    def test_empty_districts_list_means_company_city(self):
        self.carrier.uma_same_city_districts = False
        self.assertEqual(self._rate(self._address('380001', 'Ahmedabad')), 25)
        self.assertEqual(self._rate(self._address('382721', 'Ahmedabad')), 30)
        self.assertEqual(self.carrier._uma_same_city_label(self.company_partner), 'Ahmedabad')

    def test_postal_service_down_falls_back_to_typed_city(self):
        with patch(FETCH, return_value=False):
            self.assertEqual(self._rate(self._address('380015', 'Ahmedabad')), 25)
            self.assertEqual(self._rate(self._address('380016', 'Surat')), 30)
            self.assertEqual(self._rate(self._address('380017', 'Mumbai', state=self.mh)), 60)

    def test_unknown_pincode_falls_back_to_typed_city(self):
        # Checkout refuses such an address before this point; the charge still never fails.
        with patch(FETCH, return_value=None):
            self.assertEqual(self._rate(self._address('387622', 'Ahmedabad')), 25)

    def test_other_country_uses_typed_city(self):
        usa = self.env['res.country'].search([('code', '=', 'US')], limit=1)
        partner = self.env['res.partner'].create({'name': 'Zone test US', 'zip': '380001', 'city': 'Ahmedabad',
                                                  'country_id': usa.id})
        with patch(FETCH) as fetch:
            self.assertEqual(self._rate(partner), 25)
        fetch.assert_not_called()

    def test_order_rate_uses_the_delivery_address(self):
        customer = self._address('395003', 'Surat')
        delivery = self._address('380001', 'Ahmedabad')
        goods = self.env['product.product'].create({'name': 'Zone test goods', 'type': 'consu', 'weight': 1.5})
        order = self.env['sale.order'].create({
            'partner_id': customer.id, 'partner_shipping_id': delivery.id,
            'order_line': [(0, 0, {'product_id': goods.id, 'product_uom_qty': 1})],
        })
        rate = self.carrier.uma_zone_rate_shipment(order)
        self.assertTrue(rate['success'])
        self.assertEqual(rate['price'], 50)  # 1.5 kg is 1 kg or more: double the same-city charge
