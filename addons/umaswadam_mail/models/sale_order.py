# -*- coding: utf-8 -*-
import logging

from odoo import _, models
from odoo.tools import format_amount

from ..common import uma_money

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _uma_paid_online(self):
        """The AblePay payments that paid this order."""
        return self.env['umaswadam.ablepay.transaction'].sudo().search([
            ('order_id', 'in', self.ids), ('state', '=', 'paid'),
        ], order='paid_at, id')

    def _send_order_confirmation_mail(self):
        # An order paid through AblePay gets one mail, the payment mail with the invoice. Skip the plain
        # confirmation for it.
        unpaid = self.filtered(lambda order: not order._uma_paid_online())
        return super(SaleOrder, unpaid)._send_order_confirmation_mail()

    def _uma_post_invoice(self):
        """The posted invoice of this paid order: an existing one, or a new one. Empty if it can't be made."""
        self.ensure_one()
        invoice = self.invoice_ids.filtered(
            lambda move: move.move_type == 'out_invoice' and move.state == 'posted'
        )[:1]
        if invoice:
            return invoice
        try:
            with self.env.cr.savepoint():
                self._force_lines_to_invoice_policy_order()
                invoices = self._create_invoices(final=True)
                invoices.action_post()
                return invoices[:1]
        except Exception:
            _logger.exception('UmaPrasad: could not invoice the paid order %s', self.name)
            return self.env['account.move']

    def _uma_send_payment_mail(self, transaction):
        """Invoice a paid order, then mail the customer the invoice PDF, the amount paid and the payment details."""
        self.ensure_one()
        invoice = self._uma_post_invoice()
        attachments = []
        if invoice:
            try:
                pdf, _format = self.env['ir.actions.report']._render_qweb_pdf(
                    'umaswadam_mail.action_report_uma_invoice', invoice.ids,
                )
                attachments.append(('%s.pdf' % invoice.name.replace('/', '-'), pdf))
            except Exception:
                _logger.exception('UmaPrasad: could not render the invoice PDF for %s', invoice.name)
        else:
            self.message_post(body=_(
                'Paid online with AblePay, but the invoice could not be created. Please check the order.'
            ))

        currency = self.currency_id
        paid_total = sum(self._uma_paid_online().mapped('amount'))
        balance = max(self.amount_total - paid_total, 0.0)
        lines = [{
            'name': line.name or line.product_id.display_name,
            'qty': '{:g}'.format(line.product_uom_qty),
            'amount': uma_money(self.env, line.price_total, currency),
        } for line in self.order_line.filtered(lambda line: not line.display_type)]
        values = {
            'partner_name': self.partner_id.name,
            'order_name': self.name,
            'invoice_name': invoice.name if invoice else False,
            'invoice_date': invoice._uma_date(invoice.invoice_date) if invoice and invoice.invoice_date else False,
            'amount_paid': uma_money(self.env, paid_total, currency),
            'balance_due': uma_money(self.env, balance, currency),
            'order_total': uma_money(self.env, self.amount_total, currency),
            'method': transaction._uma_method_text(),
            'txn_id': transaction.ablepay_transaction_id or '-',
            'txn_ref': transaction.reference,
            'paid_on': transaction._uma_paid_on_text(),
            'lines': lines,
            'company': self.company_id,
        }
        body = self.env['ir.qweb']._render('umaswadam_mail.mail_paid_order', values)
        subject = _(
            'Thank you for your order %(order)s: payment of %(amount)s received',
            order=self.name, amount=format_amount(self.env, paid_total, currency).replace('\xa0', ' '),
        )
        self.message_post(
            body=body,
            subject=subject,
            message_type='comment',
            subtype_xmlid='mail.mt_comment',
            author_id=self.company_id.partner_id.id,
            partner_ids=self.partner_id.ids,
            attachments=attachments,
            email_layout_xmlid='umaswadam_mail.mail_layout_uma',
        )
