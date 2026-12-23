# -*- coding: utf-8 -*-
from odoo import Command
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestProductTaxes(TransactionCase):
    """A tax chosen on a new product must not get the store's default added on top."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        Tax = cls.env['account.tax']

        def tax(name, use, amount):
            return Tax.create({'name': name, 'amount_type': 'percent', 'amount': amount, 'type_tax_use': use})

        cls.sale5, cls.sale18 = tax('TEST 5% GST S', 'sale', 5), tax('TEST 18% GST S', 'sale', 18)
        cls.purch5, cls.purch18 = tax('TEST 5% GST P', 'purchase', 5), tax('TEST 18% GST P', 'purchase', 18)
        cls.company.write({'account_sale_tax_id': cls.sale5.id, 'account_purchase_tax_id': cls.purch5.id})

    def _mine(self, taxes):
        return taxes.filtered(lambda t: t.company_id == self.company)

    def test_form_replacing_the_default_keeps_only_the_choice(self):
        # Jay's "Small Square Photo": the form starts at 5 %, 18 % is picked instead.
        with Form(self.env['product.template']) as form:
            form.name = 'TEST Small Square Photo'
            self.assertEqual(form.taxes_id[:], self.sale5)
            form.taxes_id.clear()
            form.taxes_id.add(self.sale18)
            form.supplier_taxes_id.clear()
            form.supplier_taxes_id.add(self.purch18)
        product = form.record
        self.assertEqual(self._mine(product.taxes_id), self.sale18)
        self.assertEqual(self._mine(product.supplier_taxes_id), self.purch18)

    def test_create_with_chosen_taxes(self):
        product = self.env['product.template'].create({
            'name': 'TEST chosen', 'taxes_id': [Command.set(self.sale18.ids)],
            'supplier_taxes_id': [Command.link(self.purch18.id)]})
        self.assertEqual(self._mine(product.taxes_id), self.sale18)
        self.assertEqual(self._mine(product.supplier_taxes_id), self.purch18)

    def test_variant_create_with_chosen_taxes(self):
        variant = self.env['product.product'].create({
            'name': 'TEST variant', 'taxes_id': [Command.set(self.sale18.ids)],
            'supplier_taxes_id': [Command.set(self.purch18.ids)]})
        self.assertEqual(self._mine(variant.taxes_id), self.sale18)
        self.assertEqual(self._mine(variant.supplier_taxes_id), self.purch18)

    def test_no_tax_given_gets_store_defaults(self):
        product = self.env['product.template'].create({'name': 'TEST defaults'})
        self.assertEqual(self._mine(product.taxes_id), self.sale5)
        self.assertEqual(self._mine(product.supplier_taxes_id), self.purch5)

    def test_choosing_the_default_keeps_it_once(self):
        product = self.env['product.template'].create({
            'name': 'TEST default chosen', 'taxes_id': [Command.set(self.sale5.ids)]})
        self.assertEqual(self._mine(product.taxes_id), self.sale5)

    def test_empty_choice_still_gets_store_defaults(self):
        # Unchanged hn_utility behaviour: a product saved with no tax gets the store's default.
        product = self.env['product.template'].create({
            'name': 'TEST empty', 'taxes_id': [Command.set([])], 'supplier_taxes_id': []})
        self.assertEqual(self._mine(product.taxes_id), self.sale5)
        self.assertEqual(self._mine(product.supplier_taxes_id), self.purch5)

    def test_copy_keeps_the_original_taxes(self):
        product = self.env['product.template'].create({
            'name': 'TEST original', 'taxes_id': [Command.set(self.sale18.ids)],
            'supplier_taxes_id': [Command.set(self.purch18.ids)]})
        copy = product.copy()
        self.assertEqual(self._mine(copy.taxes_id), self.sale18)
        self.assertEqual(self._mine(copy.supplier_taxes_id), self.purch18)

    def test_other_store_default_is_kept(self):
        # hn_utility's purpose: a shared product carries every store's default.
        # Only the store whose tax was chosen loses its default.
        store2 = self.env['res.company'].create({'name': 'TEST Store 2', 'country_id': self.company.country_id.id})
        group = self.env['account.tax.group'].create({'name': 'TEST GST 2', 'company_id': store2.id})
        store2_sale = self.env['account.tax'].create({
            'name': 'TEST Store 2 sale', 'amount_type': 'percent', 'amount': 5, 'type_tax_use': 'sale',
            'company_id': store2.id, 'tax_group_id': group.id, 'country_id': self.company.country_id.id})
        store2.account_sale_tax_id = store2_sale
        product = self.env['product.template'].create({
            'name': 'TEST shared', 'taxes_id': [Command.set(self.sale18.ids)]})
        self.assertEqual(self._mine(product.taxes_id), self.sale18)
        self.assertIn(store2_sale, product.sudo().taxes_id)

    def test_chosen_taxes_reads_commands(self):
        chosen = self.env['product.template']._umaswadam_chosen_taxes
        self.assertEqual(chosen([self.sale5.id, self.sale18.id]), self.sale5 | self.sale18)
        self.assertEqual(chosen([Command.link(self.sale5.id), Command.link(self.sale18.id),
                                 Command.unlink(self.sale5.id)]), self.sale18)
        self.assertEqual(chosen([Command.link(self.sale5.id), Command.clear()]), self.env['account.tax'])
        self.assertEqual(chosen([Command.set([])]), self.env['account.tax'])
        self.assertEqual(chosen(self.sale18), self.sale18)
        self.assertEqual(chosen(False), self.env['account.tax'])
