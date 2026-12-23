# -*- coding: utf-8 -*-
from datetime import date

from odoo import Command, fields
from odoo.tests import TransactionCase, tagged
from odoo.tools.barcode import get_barcode_check_digit

# A valid EAN-13 in the in-store range (prefix 2), so it cannot clash with a real product barcode.
TEST_EAN = '299876543210'
TEST_EAN += str(get_barcode_check_digit(TEST_EAN + '0'))


@tagged('post_install', '-at_install')
class TestSticker(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tax5 = cls.env['account.tax'].create({
            'name': 'Sticker test GST 5%', 'amount': 5.0, 'amount_type': 'percent',
            'type_tax_use': 'sale', 'price_include_override': 'tax_excluded',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Sticker Test Chawana',
            'type': 'consu',
            'list_price': 70.0,
            'is_manual_price': True,             # hn_utility: without it a zero-cost product saves price 0
            'barcode': TEST_EAN,          # valid EAN-13
            'taxes_id': [Command.set(cls.tax5.ids)],
            'uma_net_qty': 200.0, 'uma_net_uom': 'g',
            'uma_shelf_life_qty': 6, 'uma_shelf_life_unit': 'months',
            'uma_ingredients': 'Gram flour, groundnut oil, salt, spices.',
            'uma_nf_protein': '12.5', 'uma_nf_protein_pct': '22',
            'uma_nf_vit_c_pct': '3',
        })
        cls.service = cls.env['product.product'].create({'name': 'Sticker Test Freight', 'type': 'service'})
        cls.vendor = cls.env['res.partner'].create({'name': 'Sticker Test Vendor'})

    def _wizard(self, action):
        self.assertEqual(action['res_model'], 'umaswadam.sticker.wizard')
        return self.env['umaswadam.sticker.wizard'].browse(action['res_id'])

    def test_net_and_unit_sale_price(self):
        template = self.product.product_tmpl_id
        self.assertEqual(template._uma_sticker_net_label(), '200 g')
        self.assertEqual(self.product._uma_sticker_usp(70.0), '0.35 per g')
        template.write({'uma_net_qty': 2.0, 'uma_net_uom': 'kg'})
        self.assertEqual(template._uma_sticker_net_label(), '2 kg')
        self.assertEqual(self.product._uma_sticker_usp(700.0), '350.00 per kg')
        template.write({'uma_net_qty': 1000.0, 'uma_net_uom': 'g'})
        self.assertEqual(self.product._uma_sticker_usp(120.0), '120.00 per kg')   # 1 kg: per kg
        template.write({'uma_net_qty': 500.0, 'uma_net_uom': 'ml'})
        self.assertEqual(self.product._uma_sticker_usp(50.0), '0.10 per ml')
        template.write({'uma_net_qty': 1.5, 'uma_net_uom': 'l'})
        self.assertEqual(self.product._uma_sticker_usp(150.0), '100.00 per L')
        template.write({'uma_net_qty': 0.0})
        self.assertEqual(self.product._uma_sticker_usp(70.0), '')

    def test_expiry_from_shelf_life(self):
        template = self.product.product_tmpl_id
        self.assertEqual(template._uma_sticker_exp_date(date(2026, 11, 17)), date(2027, 5, 17))
        template.write({'uma_shelf_life_qty': 90, 'uma_shelf_life_unit': 'days'})
        self.assertEqual(template._uma_sticker_exp_date(date(2026, 11, 17)), date(2027, 2, 15))
        template.write({'uma_shelf_life_qty': 0})
        self.assertFalse(template._uma_sticker_exp_date(date(2026, 11, 17)))

    def test_mrp_includes_tax_unless_fixed(self):
        self.assertAlmostEqual(self.product._uma_sticker_mrp(), 73.5, places=2)
        self.product.product_tmpl_id.uma_mrp = 75.0
        self.assertAlmostEqual(self.product._uma_sticker_mrp(), 75.0, places=2)

    def test_from_product(self):
        wizard = self._wizard(self.product.product_tmpl_id.action_uma_print_stickers())
        line = wizard.line_ids
        self.assertEqual(len(line), 1)
        self.assertEqual(line.quantity, 1)
        self.assertEqual(line.mfg_date, fields.Date.context_today(line))
        self.assertEqual(line.exp_date, self.product.product_tmpl_id._uma_sticker_exp_date(line.mfg_date))
        self.assertAlmostEqual(line.mrp, 73.5, places=2)
        self.assertEqual(line.usp, '0.37 per g')
        self.assertNotIn('nutrition', line.missing or '')  # one nutrient typed counts as entered
        self.assertNotIn('barcode', line.missing or '')

    def test_from_purchase_order_and_receipt(self):
        order = self.env['purchase.order'].create({
            'partner_id': self.vendor.id,
            'order_line': [
                Command.create({'product_id': self.product.id, 'product_qty': 3, 'price_unit': 40}),
                Command.create({'product_id': self.product.id, 'product_qty': 2.5, 'price_unit': 40}),
                Command.create({'product_id': self.service.id, 'product_qty': 1, 'price_unit': 100}),
            ],
        })
        wizard = self._wizard(order.action_uma_print_stickers())
        self.assertEqual(wizard.line_ids.product_id, self.product)      # the service is left out
        self.assertEqual(wizard.line_ids.quantity, 6)                    # 5.5 rounded up

        order.button_confirm()
        picking = order.picking_ids
        self.assertEqual(len(picking), 1)
        picking.move_ids.quantity = 0
        wizard = self._wizard(picking.action_uma_print_stickers())
        self.assertEqual(wizard.line_ids.quantity, 6)                    # nothing received yet: demand
        first, second = picking.move_ids.sorted('id')
        first.quantity = 4
        second.quantity = 0
        wizard = self._wizard(picking.action_uma_print_stickers())
        self.assertEqual(wizard.line_ids.quantity, 4)                    # received only, not the 2.5 still due

    def test_report_content(self):
        wizard = self._wizard(self.product.action_uma_print_stickers())
        wizard.line_ids.write({'quantity': 3, 'batch_no': 'B-17', 'mfg_date': date(2026, 11, 17)})
        html = self.env['ir.actions.report']._render_qweb_html(
            'umaswadam_product_label.report_sticker', wizard.ids)[0].decode()
        self.assertEqual(html.count('class="uma-in"'), 3)              # one sticker per page
        self.assertEqual(html.count('class="uma-stk uma-stk--last"'), 1)
        for text in ('Sticker Test Chawana', 'Protein - 12.5 g', 'Total Fat - g', 'Vitamin C - 3 %',
                     'Rs. 73.50', '0.37 per g', '200 g', '17/11/2026', '17/05/2027', 'B-17',
                     TEST_EAN, 'Lic. No. 10724998001073', 'Gram flour, groundnut oil'):
            self.assertIn(text, html, text)
        self.assertIn('data:image/png;base64,', html)      # logos and barcode are embedded
        self.assertNotIn('Protein - b', html)
