# -*- coding: utf-8 -*-
from odoo import models
from odoo.tools import format_date

from ..common import uma_money


class AccountMove(models.Model):
    _inherit = 'account.move'

    def _uma_online_payments(self):
        """The AblePay payments that paid the sales orders behind this invoice, oldest first."""
        orders = self.sudo().line_ids.sale_line_ids.order_id
        return self.env['umaswadam.ablepay.transaction'].sudo().search([
            ('order_id', 'in', orders.ids), ('state', '=', 'paid'),
        ], order='paid_at, id')

    def _uma_balance(self):
        """(amount still due, amount paid online) for this invoice, in its currency."""
        self.ensure_one()
        paid = sum(self._uma_online_payments().mapped('amount'))
        return max(self.amount_total - paid, 0.0), paid

    def _uma_money(self, amount):
        return uma_money(self.env, amount, self.currency_id)

    def _uma_date(self, value):
        # Day, month name and year: 03/11/2026 reads two ways in India and the US.
        return format_date(self.env, value, date_format='d MMM y')
