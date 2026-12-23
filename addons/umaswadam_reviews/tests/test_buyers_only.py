# -*- coding: utf-8 -*-
import re

from odoo.tests import HttpCase, new_test_user, tagged

# The form's hidden field, or the page script's token when the form is not shown (signed out, nothing bought).
CSRF = re.compile(r'(?:name="csrf_token" value="|csrf_token: ")([^"]+)"')


@tagged('post_install', '-at_install')
class TestBuyersOnly(HttpCase):
    """Only a signed-in customer who bought a product can review it."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Product = cls.env['product.template']
        cls.bought = Product.create({'name': 'RV Bought Chevdo', 'list_price': 100, 'is_published': True, 'sale_ok': True})
        cls.draft_only = Product.create({'name': 'RV Draft Gathiya', 'list_price': 100, 'is_published': True, 'sale_ok': True})
        cls.hidden = Product.create({'name': 'RV Hidden Sev', 'list_price': 100, 'is_published': False, 'sale_ok': True})
        cls.buyer = new_test_user(cls.env, login='rv.buyer@example.com', email='rv.buyer@example.com',
                                  name='RV Buyer', groups='base.group_portal', password='RvBuyer#2026')
        cls.stranger = new_test_user(cls.env, login='rv.stranger@example.com', email='rv.stranger@example.com',
                                     name='RV Stranger', groups='base.group_portal', password='RvStranger#2026')
        SaleOrder = cls.env['sale.order']
        cls.order = SaleOrder.create({
            'partner_id': cls.buyer.partner_id.id,
            'order_line': [
                (0, 0, {'product_id': cls.bought.product_variant_id.id, 'product_uom_qty': 1}),
                (0, 0, {'product_id': cls.hidden.product_variant_id.id, 'product_uom_qty': 1}),
            ],
        })
        cls.order.action_confirm()
        # A cart (draft order) is not a purchase.
        SaleOrder.create({
            'partner_id': cls.buyer.partner_id.id,
            'order_line': [(0, 0, {'product_id': cls.draft_only.product_variant_id.id, 'product_uom_qty': 1})],
        })
        cls.Review = cls.env['uma.review']

    # Purchase rule.

    def test_bought_products(self):
        bought = self.Review._uma_bought_products(self.buyer.partner_id)
        self.assertEqual(set(bought), {self.bought}, 'confirmed and published only; a cart and a hidden product do not count')
        self.assertEqual(bought[self.bought], self.order.name)
        self.assertEqual(self.Review._uma_bought_products(self.stranger.partner_id), {})

    def test_same_email_contact_counts(self):
        # A shop customer recorded with the same email before signing up.
        walk_in = self.env['res.partner'].create({'name': 'Walk-in RV', 'email': 'RV.Stranger@example.com'})
        order = self.env['sale.order'].create({
            'partner_id': walk_in.id,
            'order_line': [(0, 0, {'product_id': self.draft_only.product_variant_id.id, 'product_uom_qty': 1})],
        })
        order.action_confirm()
        self.assertEqual(set(self.Review._uma_bought_products(self.stranger.partner_id)), {self.draft_only})

    # Website.

    def _page(self):
        response = self.url_open('/reviews')
        self.assertEqual(response.status_code, 200)
        return response.text

    def _submit(self, product, **extra):
        token = CSRF.search(self._page()).group(1)
        data = {
            'csrf_token': token, 'review_type': 'written', 'rating': '5', 'customer_name': 'RV Name',
            'product_id': str(product.id), 'consent_publish': 'on',
            'review_text': 'Fresh and crunchy, just like the shop. Will buy again.',
        }
        data.update(extra)
        return self.url_open('/reviews/submit', data=data, allow_redirects=False)

    def _count(self):
        return self.Review.sudo().search_count([('product_id', 'in', (self.bought | self.draft_only | self.hidden).ids)])

    def test_signed_out_sees_sign_in_and_cannot_submit(self):
        html = self._page()
        self.assertIn('Sign in to write a review', html)
        self.assertNotIn('name="product_id"', html)
        response = self._submit(self.bought)
        self.assertIn(response.status_code, (302, 303))
        self.assertIn('/account/login', response.headers['Location'])
        self.assertEqual(self._count(), 0)

    def test_customer_who_bought_nothing_cannot_review(self):
        self.authenticate('rv.stranger@example.com', 'RvStranger#2026')
        html = self._page()
        self.assertIn('no completed orders yet', html)
        self.assertNotIn('name="product_id"', html)
        # Posted by hand anyway: refused, and the page explains why.
        response = self._submit(self.bought)
        self.assertEqual(response.status_code, 200)
        self.assertIn('no completed orders yet', response.text)
        self.assertEqual(self._count(), 0)

    def test_buyer_reviews_what_they_bought_once(self):
        self.authenticate('rv.buyer@example.com', 'RvBuyer#2026')
        html = self._page()
        self.assertIn('RV Bought Chevdo', html)
        self.assertNotIn('RV Draft Gathiya', html)
        self.assertNotIn('RV Hidden Sev', html)

        # A product not bought is refused even when posted by hand.
        response = self._submit(self.draft_only)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Please choose a product you have bought', response.text)
        self.assertEqual(self._count(), 0)

        response = self._submit(self.bought)
        self.assertIn(response.status_code, (302, 303))
        self.assertIn('submitted=1', response.headers['Location'])
        review = self.Review.sudo().search([('product_id', '=', self.bought.id)])
        self.assertEqual(len(review), 1)
        self.assertEqual(review.partner_id, self.buyer.partner_id)
        self.assertEqual(review.customer_email, 'rv.buyer@example.com')
        self.assertEqual(review.purchase_reference, self.order.name)
        self.assertEqual(review.state, 'submitted')

        # The same product cannot be reviewed twice.
        self.assertIn('already reviewed every product you bought', self._page())
        response = self._submit(self.bought)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self._count(), 1)

        # After a rejection the customer may write again.
        review.action_reject()
        self.assertIn('RV Bought Chevdo', self._page())
