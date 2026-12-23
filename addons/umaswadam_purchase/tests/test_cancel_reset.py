# -*- coding: utf-8 -*-
from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPurchaseCancelReset(TransactionCase):
    """Cancel after a full return, Reset to Draft, and the received-goods guard on draft lines."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.po_double_validation = 'one_step'
        cls.vendor = cls.env['res.partner'].create({'name': 'UMA Test Vendor'})
        Product = cls.env['product.product']
        cls.khakhra = Product.create({'name': 'UMA Test Khakhra', 'type': 'consu', 'is_storable': True,
                                      'purchase_method': 'receive', 'standard_price': 50})
        cls.chikki = Product.create({'name': 'UMA Test Chikki', 'type': 'consu', 'is_storable': True,
                                     'purchase_method': 'receive', 'standard_price': 40})

    def _order(self, qty_khakhra=10, qty_chikki=5):
        po = self.env['purchase.order'].create({
            'partner_id': self.vendor.id,
            'order_line': [
                (0, 0, {'product_id': self.khakhra.id, 'product_qty': qty_khakhra, 'price_unit': 75}),
                (0, 0, {'product_id': self.chikki.id, 'product_qty': qty_chikki, 'price_unit': 45}),
            ],
        })
        po.button_confirm()
        self.assertEqual(po.state, 'purchase')
        return po

    def _line(self, po, product):
        return po.order_line.filtered(lambda line: line.product_id == product)

    def _receive(self, picking, quantities=None, backorder=False):
        """quantities: {product: qty}; the rest of each move is received in full."""
        quantities = quantities or {}
        for move in picking.move_ids:
            move.quantity = quantities.get(move.product_id, move.product_uom_qty)
            move.picked = True
        result = picking.button_validate()
        if isinstance(result, dict) and result.get('res_model') == 'stock.backorder.confirmation':
            wizard = self.env['stock.backorder.confirmation'].with_context(result['context'])
            wizard = wizard.create({'pick_ids': [(4, picking.id)]})
            wizard.process() if backorder else wizard.process_cancel_backorder()
        self.assertEqual(picking.state, 'done')

    def _return(self, picking, quantities):
        """Return {product: qty} of a done receipt to the vendor, the way the Return button does."""
        wizard = self.env['stock.return.picking'].with_context(
            active_id=picking.id, active_ids=picking.ids, active_model='stock.picking').create({})
        for line in wizard.product_return_moves:
            line.quantity = quantities.get(line.product_id, 0)
        wizard.product_return_moves.filtered(lambda line: not line.quantity).unlink()
        result = wizard.action_create_returns()
        returned = self.env['stock.picking'].browse(result['res_id'])
        self._receive(returned)
        return returned

    def _cancelled_bill(self, po):
        po.action_create_invoice()
        bill = po.invoice_ids
        bill.invoice_date = fields.Date.today()
        bill.action_post()
        bill.button_draft()
        bill.button_cancel()
        self.assertEqual(bill.state, 'cancel')
        return bill

    # Cancel.

    def test_cancel_after_full_return(self):
        po = self._order()
        receipt = po.picking_ids
        self._receive(receipt)
        self._cancelled_bill(po)
        returned = self._return(receipt, {self.khakhra: 10, self.chikki: 5})
        self.assertEqual(po.order_line.mapped('qty_received'), [0.0, 0.0])

        po.button_cancel()
        self.assertEqual(po.state, 'cancel')
        self.assertEqual((receipt | returned).mapped('state'), ['done', 'done'], 'stock history is kept')

        # Odoo's own Set to Draft, then confirm again: a new receipt for the full quantities.
        po.button_draft()
        po.button_confirm()
        new = po.picking_ids.filtered(lambda picking: picking.state not in ('done', 'cancel'))
        self.assertEqual(len(new), 1)
        self.assertEqual(sorted(new.move_ids.mapped('product_uom_qty')), [5.0, 10.0])

    def test_cancel_refused_while_goods_kept(self):
        po = self._order()
        receipt = po.picking_ids
        self._receive(receipt)
        self._return(receipt, {self.khakhra: 6, self.chikki: 5})
        with self.assertRaises(UserError) as error:
            po.button_cancel()
        message = str(error.exception)
        self.assertIn('UMA Test Khakhra: 4', message)
        self.assertNotIn('UMA Test Chikki', message)
        self.assertEqual(po.state, 'purchase')

    def test_cancel_refused_with_posted_bill(self):
        po = self._order()
        receipt = po.picking_ids
        self._receive(receipt)
        po.action_create_invoice()
        bill = po.invoice_ids
        bill.invoice_date = fields.Date.today()
        bill.action_post()
        self._return(receipt, {self.khakhra: 10, self.chikki: 5})
        with self.assertRaises(UserError):
            po.button_cancel()
        with self.assertRaises(UserError):
            po.action_uma_reset_to_draft()
        self.assertEqual(po.state, 'purchase')

    def test_cancel_without_receipt_unchanged(self):
        po = self._order()
        receipt = po.picking_ids
        po.button_cancel()
        self.assertEqual(po.state, 'cancel')
        self.assertEqual(receipt.state, 'cancel')

    # Reset to Draft.

    def test_reset_to_draft_keeps_received_goods(self):
        po = self._order()
        receipt = po.picking_ids
        self._receive(receipt)
        self._cancelled_bill(po)
        self._return(receipt, {self.khakhra: 6, self.chikki: 5})

        po.action_uma_reset_to_draft()
        self.assertEqual(po.state, 'draft')
        self.assertEqual(self._line(po, self.khakhra).qty_received, 4.0, 'kept goods still count as received')
        self.assertIn('UMA Test Khakhra: 4', po.message_ids[0].body)

        po.button_confirm()
        new = po.picking_ids.filtered(lambda picking: picking.state not in ('done', 'cancel'))
        quantities = {move.product_id: move.product_uom_qty for move in new.move_ids}
        self.assertEqual(quantities, {self.khakhra: 6.0, self.chikki: 5.0}, 'a receipt only for the rest')

        # The bill charges what was received.
        self._receive(new)
        self.assertEqual(self._line(po, self.khakhra).qty_received, 10.0)
        po.action_create_invoice()
        bill = po.invoice_ids.filtered(lambda move: move.state == 'draft')
        self.assertEqual(sorted(bill.invoice_line_ids.filtered('product_id').mapped('quantity')), [5.0, 10.0])

    def test_reset_to_draft_cancels_waiting_backorder(self):
        po = self._order()
        receipt = po.picking_ids
        self._receive(receipt, {self.khakhra: 4, self.chikki: 5}, backorder=True)
        backorder = po.picking_ids - receipt
        self.assertEqual(backorder.state, 'assigned')

        po.action_uma_reset_to_draft()
        self.assertEqual(po.state, 'draft')
        self.assertEqual(backorder.state, 'cancel')
        self.assertEqual(receipt.state, 'done')

        po.button_confirm()
        new = po.picking_ids.filtered(lambda picking: picking.state not in ('done', 'cancel'))
        self.assertEqual({move.product_id: move.product_uom_qty for move in new.move_ids}, {self.khakhra: 6.0})

    def test_reset_to_draft_only_from_confirmed(self):
        po = self._order()
        po.button_done()
        with self.assertRaises(UserError):
            po.action_uma_reset_to_draft()

    def test_received_lines_protected_in_draft(self):
        po = self._order()
        self._receive(po.picking_ids, {self.khakhra: 4, self.chikki: 5})
        po.action_uma_reset_to_draft()
        khakhra_line = self._line(po, self.khakhra)
        with self.assertRaises(UserError):
            khakhra_line.unlink()
        with self.assertRaises(UserError):
            khakhra_line.product_id = self.chikki
        khakhra_line.product_qty = 12  # the quantity can change
        self.assertEqual(khakhra_line.product_qty, 12)
