# -*- coding: utf-8 -*-
from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def action_uma_print_stickers(self):
        """One sticker per ordered unit of each goods line (services and section lines are skipped)."""
        entries = []
        for line in self.order_line:
            product = line.product_id
            if line.display_type or not product or product.type == 'service':
                continue
            entries.append((product, line.product_uom_qty, ''))
        return self.env['umaswadam.sticker.wizard']._open_for(
            entries, source=', '.join(self.mapped('name')))


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def action_uma_print_stickers(self):
        """One sticker per received unit. A receipt with no quantity filled in yet counts its expected
        quantities instead. Mfg. Date is the receipt's date; the batch is the lot number when the
        product is tracked by lots."""
        entries = []
        for picking in self:
            entries += picking._uma_sticker_entries()
        done_dates = [d for d in self.mapped('date_done') if d]
        mfg_date = fields.Date.context_today(self, max(done_dates)) if done_dates else False
        return self.env['umaswadam.sticker.wizard']._open_for(
            entries, source=', '.join(self.mapped('name')), mfg_date=mfg_date)

    def _uma_sticker_entries(self):
        self.ensure_one()
        moves = self.move_ids.filtered(lambda m: m.state != 'cancel' and m.product_id)
        use_received = any(move.quantity > 0 for move in moves)
        entries = []
        for move in moves:
            qty = move.quantity if use_received else move.product_uom_qty
            if move.product_uom != move.product_id.uom_id:
                qty = move.product_uom._compute_quantity(qty, move.product_id.uom_id)
            lots = move.move_line_ids.mapped(lambda ml: ml.lot_id.name or ml.lot_name or '')
            entries.append((move.product_id, qty, ', '.join(sorted({lot for lot in lots if lot}))))
        return entries
