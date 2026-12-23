# -*- coding: utf-8 -*-
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install', 'umaswadam_delivery')
class TestZoneOnlyDelivery(TransactionCase):

    def setUp(self):
        super().setUp()
        product = self.env['product.product'].create({'name': 'Zone test service', 'type': 'service'})
        Carrier = self.env['delivery.carrier']
        self.zone = Carrier.create({
            'name': 'Zone test', 'delivery_type': 'uma_zone', 'product_id': product.id, 'is_published': True,
        })
        self.fixed = Carrier.create({
            'name': 'Fixed test', 'delivery_type': 'fixed', 'product_id': product.id, 'fixed_price': 0,
            'is_published': True,
        })
        self.order = self.env['sale.order'].create({
            'partner_id': self.env['res.partner'].create({'name': 'Zone test customer'}).id,
        })

    def test_checkout_offers_only_the_zone_charge(self):
        methods = self.order._get_delivery_methods()
        self.assertIn(self.zone, methods)
        self.assertNotIn(self.fixed, methods)

    def test_cart_on_another_method_is_not_ready_for_payment(self):
        self.order.carrier_id = self.fixed
        self.order.order_line = [(0, 0, {
            'product_id': self.env['product.product'].create({'name': 'Goods test', 'type': 'consu'}).id,
            'product_uom_qty': 1,
        })]
        self.assertFalse(self.order._is_delivery_ready())
        self.order.carrier_id = self.zone
        self.assertTrue(self.order._is_delivery_ready())
