# -*- coding: utf-8 -*-
from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    # Stored on the order, so the totals widget (computed on the fly) and the
    # stored Total (lists, reports) always agree, and changing the company
    # setting later never re-rounds orders that already exist.
    cash_rounding_id = fields.Many2one(
        'account.cash.rounding',
        string='Round Off',
        default=lambda self: self.env.company.purchase_cash_rounding_id,
        help='Rounds the order total (nearest rupee: 0.50 and above up, below 0.50 down). '
             'The difference shows as a Round Off line. Bills made from this order use the same rounding.',
    )

    def _round_off_delta(self, total):
        """Signed amount that takes `total` (order currency) to the rounded total."""
        self.ensure_one()
        rounding = self.cash_rounding_id
        if not rounding or not total:
            return 0.0
        currency = self.currency_id or self.company_id.currency_id
        return currency.round(rounding.round(total) - total)

    @api.depends('cash_rounding_id')
    def _amount_all(self):
        # Core sets untaxed / tax / total from the tax summary; only the total moves.
        super()._amount_all()
        for order in self:
            before = order.amount_total
            delta = order._round_off_delta(before)
            if delta:
                order.amount_total = before + delta
                order.amount_total_cc = order.company_currency_id.round(
                    order.amount_total_cc * (before + delta) / before)

    @api.depends('cash_rounding_id')
    def _compute_tax_totals(self):
        """Add the Round Off line the way account's tax summary does for a bill
        with an "Add a rounding line" cash rounding: untaxed and taxes stay,
        `cash_rounding_base_amount_currency` holds the difference and the total
        includes it. The form widget and the PDF both print that line."""
        super()._compute_tax_totals()
        for order in self:
            totals = order.tax_totals
            if not totals or 'cash_rounding_base_amount_currency' in totals:
                continue
            total_cur = totals.get('total_amount_currency') or 0.0
            delta = order._round_off_delta(total_cur)
            if not delta:
                continue
            total_cc = totals.get('total_amount', total_cur)
            delta_cc = order.company_currency_id.round(delta * total_cc / total_cur) if total_cur else delta
            order.tax_totals = dict(
                totals,
                cash_rounding_base_amount_currency=delta,
                cash_rounding_base_amount=delta_cc,
                total_amount_currency=total_cur + delta,
                total_amount=total_cc + delta_cc,
            )

    def _prepare_invoice(self):
        # The bill rounds the same way as its order (or not at all, when the order doesn't).
        vals = super()._prepare_invoice()
        vals['invoice_cash_rounding_id'] = self.cash_rounding_id.id
        return vals
