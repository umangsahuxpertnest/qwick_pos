# -*- coding: utf-8 -*-
import logging

from odoo import _, models
from odoo.tools import format_datetime

_logger = logging.getLogger(__name__)


class UmaAblepayTransaction(models.Model):
    _inherit = 'umaswadam.ablepay.transaction'

    def _mark_paid(self, data):
        result = super()._mark_paid(data)
        if self.state == 'paid':
            # Only a payment that confirmed the order gets here. The order is invoiced and mailed once.
            # The payment is already confirmed: a failure here must not roll it back.
            try:
                with self.env.cr.savepoint():
                    self.order_id.sudo()._uma_send_payment_mail(self.sudo())
            except Exception:
                _logger.exception('UmaPrasad: payment mail failed for AblePay reference %s', self.reference)
                self.order_id.sudo().message_post(body=_(
                    'AblePay payment %s was received and the order is confirmed, but the payment mail to the '
                    'customer failed. Please send it from this order.', self.reference,
                ))
        return result

    def _uma_method_text(self):
        """How the customer paid, from AblePay's payment mode and channel, e.g. 'UPI - UPI'."""
        self.ensure_one()
        return ' - '.join(part for part in (self.payment_mode, self.payment_channel) if part) or '-'

    def _uma_paid_on_text(self):
        self.ensure_one()
        if not self.paid_at:
            return '-'
        # The shop is in India: show the time in Indian time unless the company has its own time zone.
        tz = self.order_id.sudo().company_id.partner_id.tz or 'Asia/Kolkata'
        return format_datetime(self.env, self.paid_at, tz=tz, dt_format='d MMM y, h:mm a')
