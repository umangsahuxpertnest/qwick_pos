# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'umaswadam_delivery')
class TestWeightRule(TransactionCase):
    """Client rule (2026-12-23): an order of 1 kg or more pays double its zone's charge; a lighter order pays it
    once. Example from the client: Rs 30 below 1 kg, Rs 60 from 1 kg."""

    def setUp(self):
        super().setUp()
        india = self.env['res.country'].search([('code', '=', 'IN')], limit=1)
        gj = self.env['res.country.state'].search([('country_id', '=', india.id), ('code', '=', 'GJ')], limit=1)
        self.env.company.partner_id.write({'city': 'Ahmedabad', 'state_id': gj.id, 'country_id': india.id})
        # A PIN code-free address in another country: the typed city decides, so no India Post lookup.
        usa = self.env['res.country'].search([('code', '=', 'US')], limit=1)
        self.customer = self.env['res.partner'].create({
            'name': 'Weight test customer', 'city': 'Ahmedabad', 'country_id': usa.id,
        })
        service = self.env['product.product'].create({'name': 'Weight test service', 'type': 'service'})
        self.carrier = self.env['delivery.carrier'].create({
            'name': 'Weight test', 'delivery_type': 'uma_zone', 'product_id': service.id, 'is_published': True,
            'uma_same_city_districts': 'Ahmedabad',
            'uma_rate_same_city': 30, 'uma_rate_same_state': 30, 'uma_rate_other_state': 60,
        })
        self.pack_250 = self._goods('Weight test 250 g', 0.25)
        self.pack_500 = self._goods('Weight test 500 g', 0.5)

    def _goods(self, name, weight):
        return self.env['product.product'].create({'name': name, 'type': 'consu', 'weight': weight})

    def _price(self, *lines):
        order = self.env['sale.order'].create({
            'partner_id': self.customer.id,
            'order_line': [(0, 0, {'product_id': product.id, 'product_uom_qty': qty}) for product, qty in lines],
        })
        rate = self.carrier.uma_zone_rate_shipment(order)
        self.assertTrue(rate['success'])
        return rate['price']

    def test_new_method_doubles_from_1_kg(self):
        self.assertEqual(self.carrier.uma_double_from_kg, 1.0)

    def test_under_1_kg_pays_the_charge_once(self):
        self.assertEqual(self._price((self.pack_250, 1)), 30)
        self.assertEqual(self._price((self.pack_250, 3)), 30)  # 750 g
        self.assertEqual(self._price((self.pack_250, 1), (self.pack_500, 1)), 30)  # 750 g, two products

    def test_exactly_1_kg_pays_double(self):
        self.assertEqual(self._price((self.pack_250, 4)), 60)
        self.assertEqual(self._price((self.pack_500, 2)), 60)
        self.assertEqual(self._price((self.pack_250, 2), (self.pack_500, 1)), 60)

    def test_heavier_orders_still_pay_double_not_more(self):
        self.assertEqual(self._price((self.pack_500, 3)), 60)  # 1.5 kg
        self.assertEqual(self._price((self.pack_500, 10)), 60)  # 5 kg

    def test_just_under_1_kg_is_not_doubled(self):
        # Product weights are kept to 10 g (decimal precision "Stock Weight" = 2), so 990 g is the heaviest
        # weight under 1 kg; 0.999 kg would be saved as 1.00 kg.
        self.assertEqual(self._price((self._goods('Weight test 990 g', 0.99), 1)), 30)
        self.assertEqual(self.carrier._uma_weight_factor(0.999), 1)

    def test_products_without_weight_count_as_nothing(self):
        self.assertEqual(self._price((self._goods('Weight test no weight', 0.0), 20)), 30)

    def test_every_zone_doubles(self):
        self.assertEqual(self.carrier._uma_weight_factor(0.75), 1)
        self.assertEqual(self.carrier._uma_weight_factor(1.0), 2)
        self.carrier.uma_rate_same_city = 25
        self.assertEqual(self._price((self.pack_500, 2)), 50)
        self.customer.city = 'Surat'  # not the same city; the US address has no Indian state: another state
        self.assertEqual(self._price((self.pack_250, 1)), 60)
        self.assertEqual(self._price((self.pack_500, 2)), 120)

    def test_limit_is_a_field(self):
        self.carrier.uma_double_from_kg = 2.0
        self.assertEqual(self._price((self.pack_500, 2)), 30)  # 1 kg
        self.assertEqual(self._price((self.pack_500, 4)), 60)  # 2 kg
        self.carrier.uma_double_from_kg = 0.0  # 0 never doubles
        self.assertEqual(self._price((self.pack_500, 10)), 30)
