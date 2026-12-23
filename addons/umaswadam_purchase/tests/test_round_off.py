# -*- coding: utf-8 -*-
from odoo import Command, fields
from odoo.tests import Form, TransactionCase, tagged

# PO P00031 (umaswadam, 2026-12-10): (qty, unit price including 5 % GST)
P00031 = [(24, 45.03), (16, 45.003), (42, 55.03), (20, 45.03), (15, 44.03),
          (14, 43.77), (14, 48.78), (20, 48.78), (20, 48.78), (10, 34.0),
          (10, 68.0), (20, 47.52), (20, 95.04)]


@tagged('post_install', '-at_install')
class TestUmaswadamPurchase(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.rounding = cls.env.ref('umaswadam_purchase.cash_rounding_round_off')
        if not cls.rounding.loss_account_id:
            expense = cls.env['account.account'].search(
                [*cls.env['account.account']._check_company_domain(cls.company), ('account_type', '=', 'expense')], limit=1)
            cls.rounding.write({'loss_account_id': expense.id, 'profit_account_id': expense.id})
        cls.company.purchase_cash_rounding_id = cls.rounding

        Tax = cls.env['account.tax']

        def child(name, included):
            return Tax.create({'name': name, 'amount_type': 'percent', 'amount': 2.5, 'type_tax_use': 'none',
                               'price_include_override': 'tax_included' if included else 'tax_excluded'})

        cls.gst_incl = Tax.create({
            'name': 'TEST 5% GST incl', 'amount_type': 'group', 'type_tax_use': 'purchase',
            'children_tax_ids': [Command.set([child('TEST SGST incl', True).id, child('TEST CGST incl', True).id])]})
        cls.gst_excl = Tax.create({
            'name': 'TEST 5% GST excl', 'amount_type': 'group', 'type_tax_use': 'purchase',
            'children_tax_ids': [Command.set([child('TEST SGST excl', False).id, child('TEST CGST excl', False).id])]})
        cls.vendor = cls.env['res.partner'].create({'name': 'TEST Namkeen Vendor'})
        cls.product = cls.env['product.product'].create({
            'name': 'TEST Navratna Chavana 250g', 'type': 'consu', 'standard_price': 42.86,
            'purchase_method': 'purchase'})
        # hn_utility links the store's default purchase tax on create: set ours afterwards.
        cls.product.supplier_taxes_id = cls.gst_incl

    def _po(self, lines, tax=None):
        tax = tax or self.gst_incl
        po = self.env['purchase.order'].create({
            'partner_id': self.vendor.id,
            'order_line': [Command.create({'product_id': self.product.id, 'product_qty': q, 'price_unit': p,
                                           'taxes_id': [Command.set(tax.ids)]}) for q, p in lines]})
        # hn_utility resets the price to the cost when the line is computed: type the prices again.
        for line, (q, p) in zip(po.order_line, lines):
            line.write({'product_qty': q, 'price_unit': p})
        return po

    @staticmethod
    def _groups(totals):
        return {g['group_name']: g['tax_amount_currency'] for s in totals['subtotals'] for g in s['tax_groups']}

    # ------------------------------------------------------------ round off
    def test_p00031_rounds_down(self):
        po = self._po(P00031)
        self.assertEqual(po.cash_rounding_id, self.rounding)
        self.assertAlmostEqual(po.amount_untaxed, 12182.06, 2)
        self.assertAlmostEqual(po.amount_tax, 609.12, 2)
        self.assertAlmostEqual(po.amount_total, 12791.00, 2)
        tt = po.tax_totals
        self.assertAlmostEqual(tt['cash_rounding_base_amount_currency'], -0.18, 2)
        self.assertAlmostEqual(tt['total_amount_currency'], 12791.00, 2)
        self.assertAlmostEqual(tt['base_amount_currency'], 12182.06, 2)
        groups = list(self._groups(tt).values())
        self.assertEqual(len(groups), 1, 'both test children share the default tax group')

    def test_half_rounds_up_and_049_rounds_down(self):
        for price, total, delta in [(100.50, 101.0, 0.50), (100.49, 100.0, -0.49),
                                    (100.51, 101.0, 0.49), (100.00, 100.0, 0.0)]:
            po = self._po([(1, price)])
            self.assertAlmostEqual(po.amount_total, total, 2, 'price %s' % price)
            self.assertAlmostEqual(po.tax_totals.get('cash_rounding_base_amount_currency', 0.0), delta, 2)

    def test_tax_excluded_prices_round_the_total(self):
        po = self._po([(3, 33.33)], tax=self.gst_excl)  # 99.99 + 2.50 + 2.50 = 104.99
        self.assertAlmostEqual(po.amount_untaxed, 99.99, 2)
        self.assertAlmostEqual(po.amount_total, 105.00, 2)

    def test_no_rounding_on_order(self):
        po = self._po(P00031)
        po.cash_rounding_id = False
        self.assertAlmostEqual(po.amount_total, 12791.18, 2)
        self.assertNotIn('cash_rounding_base_amount_currency', po.tax_totals)

    def test_bill_from_po_rounds_like_the_po(self):
        po = self._po(P00031)
        po.button_confirm()
        po.action_create_invoice()
        bill = po.invoice_ids
        self.assertEqual(bill.invoice_cash_rounding_id, self.rounding)
        self.assertAlmostEqual(bill.amount_total, po.amount_total, 2)
        rounding_line = bill.line_ids.filtered(lambda l: l.display_type == 'rounding')
        self.assertAlmostEqual(rounding_line.balance, -0.18, 2)
        bill.invoice_date = fields.Date.today()
        bill.action_post()
        self.assertEqual(bill.state, 'posted')
        self.assertAlmostEqual(bill.amount_total, 12791.00, 2)
        taxes = bill.line_ids.filtered('tax_line_id')
        self.assertEqual(len(taxes), 2)
        self.assertAlmostEqual(taxes[0].balance, taxes[1].balance, 2)
        self.assertAlmostEqual(sum(taxes.mapped('balance')), 609.12, 2)

    def test_manual_vendor_bill_defaults_customer_invoice_does_not(self):
        Move = self.env['account.move']
        defaults = Move.with_context(default_move_type='in_invoice').default_get(['invoice_cash_rounding_id', 'move_type'])
        self.assertEqual(defaults.get('invoice_cash_rounding_id'), self.rounding.id)
        defaults = Move.with_context(default_move_type='out_invoice').default_get(['invoice_cash_rounding_id', 'move_type'])
        self.assertFalse(defaults.get('invoice_cash_rounding_id'))

        line = {'product_id': self.product.id, 'quantity': 1, 'price_unit': 100.49,
                'tax_ids': [Command.set(self.gst_incl.ids)]}
        bill = Move.create({'move_type': 'in_invoice', 'partner_id': self.vendor.id,
                            'invoice_line_ids': [Command.create(line)]})
        self.assertEqual(bill.invoice_cash_rounding_id, self.rounding)
        self.assertAlmostEqual(bill.amount_total, 100.00, 2)
        refund = Move.create({'move_type': 'in_refund', 'partner_id': self.vendor.id,
                              'invoice_line_ids': [Command.create(line)]})
        self.assertEqual(refund.invoice_cash_rounding_id, self.rounding)
        kept = Move.create({'move_type': 'in_invoice', 'partner_id': self.vendor.id, 'invoice_cash_rounding_id': False,
                            'invoice_line_ids': [Command.create(line)]})
        self.assertFalse(kept.invoice_cash_rounding_id)
        self.assertAlmostEqual(kept.amount_total, 100.49, 2)
        invoice = Move.create({'move_type': 'out_invoice', 'partner_id': self.vendor.id,
                               'invoice_line_ids': [Command.create({'name': 'x', 'quantity': 1, 'price_unit': 100.49})]})
        self.assertFalse(invoice.invoice_cash_rounding_id)

    def test_company_without_rounding(self):
        self.company.purchase_cash_rounding_id = False
        po = self._po([(1, 100.49)])
        self.assertFalse(po.cash_rounding_id)
        self.assertAlmostEqual(po.amount_total, 100.49, 2)

    # --------------------------------------------- GST-inclusive line price
    def test_new_line_starts_at_cost_plus_gst(self):
        with Form(self.env['purchase.order']) as po_form:
            po_form.partner_id = self.vendor
            with po_form.order_line.new() as line:
                line.product_id = self.product
                self.assertEqual(line.taxes_id[:], self.gst_incl)
                self.assertAlmostEqual(line.price_unit, 45.00, 2)  # 42.86 + 1.07 + 1.07

    def test_new_line_tax_excluded_starts_at_cost(self):
        self.product.supplier_taxes_id = self.gst_excl
        with Form(self.env['purchase.order']) as po_form:
            po_form.partner_id = self.vendor
            with po_form.order_line.new() as line:
                line.product_id = self.product
                self.assertAlmostEqual(line.price_unit, 42.86, 2)

    def test_above_cost_compares_price_before_gst(self):
        po = self._po([(24, 45.00), (24, 45.10), (24, 42.00)])
        self.assertEqual(po.order_line.mapped('is_above_cost'), [False, True, False])
        po_excl = self._po([(1, 42.86), (1, 43.00)], tax=self.gst_excl)
        self.assertEqual(po_excl.order_line.mapped('is_above_cost'), [False, True])
