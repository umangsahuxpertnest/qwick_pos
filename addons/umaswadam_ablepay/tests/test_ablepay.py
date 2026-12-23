# -*- coding: utf-8 -*-
import hashlib
from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

from ..ablepay_utils import hash_matches, money, sign_fields, sign_json

SALT = 'SALT'


@tagged('post_install', '-at_install', 'umaswadam_ablepay')
class TestAblepayHash(TransactionCase):

    def test_request_hash_sorts_trims_and_skips_empty_values(self):
        # Sorted by name: a, b (trimmed), c is empty and skipped, hash ignored.
        fields = {'b': ' 2 ', 'a': '1', 'c': '', 'hash': 'IGNORED'}
        expected = 'SALT|1|2'
        self.assertEqual(
            sign_fields(SALT, fields),
            hashlib.sha512(expected.encode()).hexdigest().upper(),
        )

    def test_response_hash_round_trip_and_tamper(self):
        data = {'order_id': 'S0001ABCD', 'amount': '100.00', 'response_code': '0', 'currency': 'INR'}
        data['hash'] = sign_fields(SALT, data)
        self.assertTrue(hash_matches(data['hash'], sign_fields(SALT, data)))
        tampered = dict(data, amount='1.00')
        self.assertFalse(hash_matches(data['hash'], sign_fields(SALT, tampered)))
        self.assertFalse(hash_matches('', sign_fields(SALT, data)))

    def test_json_hash_ignores_hash_field(self):
        body = {'data': [{'order_id': 'X', 'response_code': 0}]}
        digest = sign_json(SALT, body)
        self.assertEqual(digest, sign_json(SALT, dict(body, hash='anything')))

    def test_money_format(self):
        self.assertEqual(money(100), '100.00')
        self.assertEqual(money(None), '0.00')


@tagged('post_install', '-at_install', 'umaswadam_ablepay')
class TestAblepayFlow(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Attempt = cls.env['umaswadam.ablepay.transaction']
        cls.config = cls.env['umaswadam.ablepay.config']._get_config()
        cls.config.write({
            'enabled': True, 'mode': 'test', 'merchant_id': '1001', 'api_key': 'KEY', 'salt': SALT,
        })
        cls.partner = cls.env['res.partner'].create({
            'name': 'Test Customer', 'email': 'customer@example.com', 'phone': '9876543210',
            'street': '1 Test Road', 'city': 'Gandhinagar', 'zip': '382721',
        })
        cls.inr = cls.env.ref('base.INR')
        cls.inr.active = True
        cls.inr_pricelist = cls.env['product.pricelist'].create({'name': 'INR test', 'currency_id': cls.inr.id})

    def _make_order(self, amount=100.0):
        product = self.env['product.product'].create({'name': 'Test pack', 'list_price': amount, 'type': 'consu'})
        return self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'pricelist_id': self.inr_pricelist.id,
            'order_line': [(0, 0, {'product_id': product.id, 'product_uom_qty': 1, 'price_unit': amount})],
        })

    def _answer(self, attempt, **changes):
        data = {
            'order_id': attempt.reference,
            'amount': money(attempt.amount),
            'currency': 'INR',
            'response_code': '0',
            'response_message': 'SUCCESS',
            'transaction_id': 'HDVISC1299876438',
            'payment_mode': 'Credit Card',
            'payment_channel': 'Visa',
        }
        data.update(changes)
        data['hash'] = sign_fields(SALT, data)
        return data

    def test_start_payment_builds_signed_form(self):
        order = self._make_order(250.5)
        attempt, url, params = self.Attempt._start_payment(order)
        self.assertEqual(url, 'https://pgbiz.ablepay.co.in/v2/paymentrequest')
        self.assertLessEqual(len(params['order_id']), 30)
        self.assertEqual(params['order_id'], attempt.reference)
        self.assertEqual(params['amount'], '250.50')
        self.assertEqual(params['currency'], 'INR')
        self.assertEqual(params['mode'], 'TEST')
        self.assertTrue(hash_matches(params['hash'], sign_fields(SALT, params)))
        self.assertEqual(attempt.state, 'pending')

    def test_start_payment_refuses_non_inr_order(self):
        usd_pricelist = self.env['product.pricelist'].create({
            'name': 'USD test', 'currency_id': self.env.ref('base.USD').id,
        })
        order = self._make_order()
        order.pricelist_id = usd_pricelist
        with self.assertRaises(UserError):
            self.Attempt._start_payment(order)

    def test_paid_answer_confirms_order_once(self):
        order = self._make_order()
        attempt = self.Attempt._start_payment(order)[0]
        attempt._receive_answer(self._answer(attempt), 'webhook')
        self.assertEqual(attempt.state, 'paid')
        self.assertEqual(order.state, 'sale')
        # The browser return arrives after the webhook: nothing changes, the answer is still logged.
        attempt._receive_answer(self._answer(attempt), 'return')
        self.assertEqual(attempt.state, 'paid')
        self.assertEqual(len(attempt.event_ids), 2)

    def test_bad_hash_changes_nothing(self):
        order = self._make_order()
        attempt = self.Attempt._start_payment(order)[0]
        data = self._answer(attempt)
        data['hash'] = 'BAD'
        attempt._receive_answer(data, 'webhook')
        self.assertEqual(attempt.state, 'pending')
        self.assertEqual(order.state, 'draft')
        self.assertFalse(attempt.event_ids.hash_ok)

    def test_amount_mismatch_goes_to_review(self):
        order = self._make_order()
        attempt = self.Attempt._start_payment(order)[0]
        attempt._receive_answer(self._answer(attempt, amount='1.00'), 'webhook')
        self.assertEqual(attempt.state, 'needs_review')
        self.assertEqual(order.state, 'draft')

    def test_declined_code_marks_failed_and_keeps_cart_open(self):
        order = self._make_order()
        attempt = self.Attempt._start_payment(order)[0]
        attempt._receive_answer(self._answer(attempt, response_code='1072', response_message='Declined'), 'return')
        self.assertEqual(attempt.state, 'failed')
        self.assertEqual(order.state, 'draft')

    def test_second_payment_for_same_order_goes_to_review(self):
        order = self._make_order()
        first = self.Attempt._start_payment(order)[0]
        first._receive_answer(self._answer(first), 'webhook')
        second = self.Attempt._start_payment(order)[0]
        second._receive_answer(self._answer(second), 'webhook')
        self.assertEqual(first.state, 'paid')
        self.assertEqual(second.state, 'needs_review')

    def test_status_check_applies_signed_answer(self):
        order = self._make_order()
        attempt = self.Attempt._start_payment(order)[0]
        entry = {
            'transaction_id': 'HDVISC1299876438', 'order_id': attempt.reference, 'response_code': 0,
            'response_message': 'SUCCESS', 'amount': money(attempt.amount), 'currency': 'INR',
            'payment_mode': 'Credit Card', 'payment_channel': 'Visa',
        }
        body = {'data': [entry]}
        body['hash'] = sign_json(SALT, body)
        with patch.object(type(self.config), '_api_post', return_value=body):
            attempt._check_status_remote()
        self.assertEqual(attempt.state, 'paid')
        self.assertEqual(order.state, 'sale')
