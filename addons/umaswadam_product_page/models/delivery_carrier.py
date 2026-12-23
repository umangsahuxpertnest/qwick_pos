# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import fields, models
from odoo.tools import format_date


class DeliveryCarrier(models.Model):
    _inherit = 'delivery.carrier'

    uma_eta_same_city = fields.Integer(
        string='Same city: days',
        help='Business days until delivery (Sundays are skipped). The product page shows the date. Leave 0 to show no date.',
    )
    uma_eta_same_state = fields.Integer(string='Another city, same state: days')
    uma_eta_other_state = fields.Integer(string='Another state: days')

    def _uma_expected_date(self, days):
        """The date `days` business days from today, or False when no time is set."""
        self.ensure_one()
        if not days:
            return False
        day = fields.Date.context_today(self)
        left = days
        while left:
            day += timedelta(days=1)
            if day.weekday() != 6:  # Sunday
                left -= 1
        return day

    def _uma_expected_label(self, days):
        """Short label for the expected date, for example "Fri 6 Nov". Empty when no time is set."""
        self.ensure_one()
        date = self._uma_expected_date(days)
        return format_date(self.env, date, date_format='EEE d MMM') if date else ''
