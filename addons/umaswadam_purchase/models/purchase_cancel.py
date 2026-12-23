# -*- coding: utf-8 -*-
"""Cancel and Reset to Draft for purchase orders that already have a done receipt.

Odoo refuses to cancel any purchase order with a done receipt, even when every product received
was sent back to the vendor with a return, and a confirmed order has no way back to draft.

- Cancel: allowed when everything received has been returned to the vendor (each line's Received
  is 0) and the bills are cancelled. The done receipt and the return stay as they are: they are the
  stock history. Receipts still waiting are cancelled. When some goods are still counted as
  received, the message names them.
- Reset to Draft (confirmed orders, purchase administrators): allowed when the bills are cancelled.
  Receipts still waiting are cancelled; goods already received stay on the order and keep counting
  as received, so confirming again makes a receipt only for the rest, and the bill charges what was
  received.
- In a draft order, a line with received goods cannot be deleted or given another product, so the
  received stock never loses its order.
"""
from odoo import Command, _, models
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, format_list

from odoo.addons.purchase.models.purchase_order import PurchaseOrder as PurchaseOrderBase


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def _uma_has_done_moves(self):
        self.ensure_one()
        return any(move.state == 'done' for move in self.order_line.move_ids)

    def _uma_kept_lines(self):
        """Lines that still count goods as received: received minus returned to the vendor."""
        self.ensure_one()
        return self.order_line.filtered(
            lambda line: not line.display_type
            and not float_is_zero(line.qty_received, precision_rounding=line.product_uom.rounding or 0.01))

    @staticmethod
    def _uma_kept_text(lines):
        return ', '.join('%s: %g %s' % (line.product_id.display_name, line.qty_received, line.product_uom.name)
                         for line in lines)

    def _uma_check_bills(self):
        """The same rule as Odoo's Cancel: every bill of the order is cancelled or still a draft."""
        with_bills = self.filtered(lambda po: any(bill.state not in ('cancel', 'draft') for bill in po.invoice_ids))
        if with_bills:
            raise UserError(_(
                "Unable to cancel purchase order(s): %s. You must first cancel their related vendor bills.",
                format_list(self.env, with_bills.mapped('display_name'))))

    def _uma_cancel_open_receipts(self):
        """Cancel what is still waiting to be received. Done receipts and returns are left as they are."""
        open_moves = self.order_line.move_ids.filtered(lambda move: move.state not in ('done', 'cancel'))
        if open_moves:
            open_moves._action_cancel()
        open_pickings = self.picking_ids.filtered(lambda picking: picking.state not in ('done', 'cancel'))
        if open_pickings:
            open_pickings.action_cancel()

    def button_cancel(self):
        received = self.filtered(lambda po: po._uma_has_done_moves())
        kept = received.filtered(lambda po: po._uma_kept_lines())
        if kept:
            raise UserError('\n\n'.join(
                _("Unable to cancel %(order)s: goods received on it have not all been returned to the vendor.\n"
                  "Still received: %(lines)s.\n"
                  "Return them to the vendor first. To change the order instead, use Reset to Draft: "
                  "goods already received stay on the order.",
                  order=po.display_name, lines=self._uma_kept_text(po._uma_kept_lines()))
                for po in kept))
        result = super(PurchaseOrder, self - received).button_cancel()
        if received:
            received._uma_cancel_returned()
        return result

    def _uma_cancel_returned(self):
        """Cancel orders whose received goods have all gone back to the vendor. Odoo's purchase_stock
        Cancel refuses any order with a done receipt and would try to cancel the done moves, so the open
        part of its work is done here, then the base purchase Cancel (bill check, state)."""
        self._uma_check_bills()
        self._uma_cancel_open_receipts()
        for line in self.order_line:
            waiting = line.move_dest_ids.filtered(lambda move: move.state not in ('done', 'cancel') and not move.scrapped)
            if waiting:
                waiting.write({'procure_method': 'make_to_stock'})
                waiting._recompute_state()
            if line.group_id:
                line.group_id.purchase_line_ids = [Command.unlink(line.id)]
        self.order_line.write({'move_dest_ids': [Command.clear()]})
        PurchaseOrderBase.button_cancel(self)
        if hasattr(self, '_activity_cancel_on_sale'):
            # sale_purchase: tell the sales orders the purchase was for.
            self.sudo()._activity_cancel_on_sale()
        for po in self:
            po.message_post(body=_("Cancelled after all received goods were returned to the vendor."))

    def action_uma_reset_to_draft(self):
        """Put a confirmed order back to draft so it can be changed and confirmed again."""
        not_confirmed = self.filtered(lambda po: po.state != 'purchase')
        if not_confirmed:
            raise UserError(_(
                "Only a confirmed purchase order can be reset to draft: %s. Unlock a locked order first.",
                format_list(self.env, not_confirmed.mapped('display_name'))))
        self._uma_check_bills()
        self._uma_cancel_open_receipts()
        for po in self:
            kept = po._uma_kept_lines()
            if kept:
                po.message_post(body=_(
                    "Reset to draft. Goods already received stay on this order: %s. "
                    "Confirming it again makes a receipt only for the rest.", self._uma_kept_text(kept)))
            else:
                po.message_post(body=_("Reset to draft."))
        self.button_draft()
        return True


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    def _uma_done_lines(self):
        return self.filtered(lambda line: any(move.state == 'done' for move in line.move_ids))

    def unlink(self):
        done = self._uma_done_lines()
        if done:
            raise UserError(_(
                "These lines already have goods received or returned, so they cannot be deleted: %s. "
                "Set the quantity instead.", ', '.join(done.mapped('product_id.display_name'))))
        return super().unlink()

    def write(self, vals):
        if 'product_id' in vals:
            changed = self._uma_done_lines().filtered(lambda line: line.product_id.id != vals['product_id'])
            if changed:
                raise UserError(_(
                    "These lines already have goods received or returned, so their product cannot be changed: %s. "
                    "Add a new line for the other product.", ', '.join(changed.mapped('product_id.display_name'))))
        return super().write(vals)
