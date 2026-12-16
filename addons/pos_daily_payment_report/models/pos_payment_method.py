# -*- coding: utf-8 -*-
"""Which column of the Daily Payment Report a POS payment method adds to."""

import re

from odoo import api, fields, models

DAILY_REPORT_COLUMNS = [
    ('cash', 'Cash'),
    ('card', 'Card'),
    ('online', 'Online'),
    ('credit', 'On credit (not collected)'),
]

# Names that mean money received online: UPI apps, QR, bank transfers,
# payment gateways. Matched as whole words, case ignored, so "Card" or
# "Cash 2" never match by accident.
ONLINE_NAME = re.compile(
    r'\b(upi|online|qr|paytm|phone ?pe|g ?pay|google ?pay|bhim|neft|imps|rtgs'
    r'|net ?banking|bank ?transfer|razorpay|wallet)\b',
    re.IGNORECASE,
)


class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    daily_report_column = fields.Selection(
        DAILY_REPORT_COLUMNS,
        string='Daily Payment Report column',
        help='The column of Reports > Daily Payment Report this method adds to. '
             'Leave empty to choose automatically: cash-counted methods are Cash, '
             'customer-account methods are On credit, QR-code methods and methods '
             'named UPI, Online, Paytm, PhonePe, GPay, NEFT, IMPS and the like are '
             'Online, every other bank method is Card.',
    )
    daily_report_column_auto = fields.Selection(
        DAILY_REPORT_COLUMNS,
        string='Automatic column',
        compute='_compute_daily_report_column_auto',
    )

    def _daily_report_column_depends(self):
        names = ['name', 'split_transactions', 'journal_id', 'journal_id.type',
                 'is_cash_count', 'payment_method_type']
        if 'is_online_payment' in self._fields:
            names.append('is_online_payment')
        return names

    @api.depends(lambda self: self._daily_report_column_depends())
    def _compute_daily_report_column_auto(self):
        for method in self:
            method.daily_report_column_auto = method._daily_report_column_guess()

    def _daily_report_column_guess(self):
        """The column chosen when ``daily_report_column`` is left empty.

        Odoo's own "Online Payment" methods (pos_online_payment) come first:
        they have no journal, which would otherwise read as a customer
        account. Customer account next: a "Customer Account" method can also
        be cash-counted on older setups, and it is money owed, not received.
        """
        self.ensure_one()
        if self._fields.get('is_online_payment') and self.is_online_payment:
            return 'online'
        if self.split_transactions or not self.journal_id:
            return 'credit'
        if self.is_cash_count or self.journal_id.type == 'cash':
            return 'cash'
        if self.payment_method_type == 'qr_code':
            return 'online'
        names = {self.name or '', self.with_context(lang='en_US').name or ''}
        if any(ONLINE_NAME.search(name) for name in names):
            return 'online'
        return 'card'

    def _is_write_forbidden(self, fields):
        # Core refuses any change to a method while a session uses it. This
        # field only steers a report, never the till or the accounting, so it
        # may be set without closing every counter first.
        return super()._is_write_forbidden(set(fields) - {'daily_report_column'})

    def _daily_report_column_resolved(self):
        """(column, chosen automatically?) for the report."""
        self.ensure_one()
        if self.daily_report_column:
            return self.daily_report_column, False
        return self._daily_report_column_guess(), True
