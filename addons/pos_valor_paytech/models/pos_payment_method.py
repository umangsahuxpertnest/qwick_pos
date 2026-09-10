# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    # ------------------------------------------------------------------
    # Odoo 18: use_payment_terminal uses a CALLABLE selection method,
    # so we cannot use `selection_add`. The method Odoo actually calls is
    # _get_payment_terminal_selection() (see point_of_sale/models/
    # pos_payment_method.py) — override THAT, not _selection_payment_terminal.
    # ------------------------------------------------------------------
    def _get_payment_terminal_selection(self):
        """Add 'valor' to the list of supported payment terminals."""
        selection = super()._get_payment_terminal_selection()
        if ('valor', 'Valor Paytech') not in selection:
            selection.append(('valor', 'Valor Paytech'))
        return selection

    # Valor-specific configuration on the payment method
    valor_terminal_id = fields.Many2one(
        'valor.terminal', string='Valor Terminal',
        help='Physical Valor terminal device to drive this payment method.',
    )

    valor_partial_approval_mode = fields.Selection([
        ('auto_reverse', 'Auto-reverse (decline if not fully approved)'),
        ('split_tender', 'Split tender (accept partial, keep order open)'),
    ], string='Partial Approval Handling', default='auto_reverse',
        help='What to do when Valor approves less than the requested amount. '
             'Auto-reverse is recommended for retail. Split-tender is useful '
             'for restaurants and high-ticket retail.')

    valor_poll_interval_ms = fields.Integer(
        string='Poll Interval (ms)', default=2000,
        help='How often POS polls the terminal for transaction status.',
    )
    valor_timeout_seconds = fields.Integer(
        string='Transaction Timeout (s)', default=90,
        help='If no response from terminal after this many seconds, '
             'mark as timed out and cancel.',
    )

    # ------------------------------------------------------------------
    # Transaction routing — each Valor payment method maps to ONE
    # TRAN_MODE (spec p.14). Create one method per tender you accept
    # (e.g. "Card (Valor)" = credit, "EBT Food (Valor)" = ebt_food).
    # The POS driver reads this to build the correct (TRAN_MODE, TRAN_CODE)
    # pair: a positive amount -> SALE, a negative amount (refund order)
    # -> REFUND, automatically.
    # ------------------------------------------------------------------
    valor_tran_mode = fields.Selection([
        ('credit', 'Credit'),
        ('debit', 'Debit'),
        ('ebt_food', 'EBT Food'),
        ('ebt_cash', 'EBT Cash'),
        ('gift', 'Gift Card'),
        ('cash', 'Cash (on terminal)'),
    ], string='Valor Transaction Mode', default='credit',
        help='Which tender this Valor payment method drives on the terminal. '
             'Credit/Debit are the common retail choices; EBT/Gift/Cash map to '
             'the matching TRAN_MODE in the Valor spec.')

    # Tip prompted ON the terminal (customer-facing), distinct from Odoo's
    # own tipping. When enabled we send TIP_ENTRY and read TIP_AMOUNT back.
    valor_tip_on_terminal = fields.Boolean(
        string='Prompt Tip on Terminal', default=False,
        help='Ask the customer for a tip on the Valor terminal during the '
             'sale and add the approved tip to the payment.')
    valor_tip_editable = fields.Boolean(
        string='Tip Amount Editable', default=True,
        help='Allow the customer to edit/enter a custom tip on the terminal.')

    # Receipt handling (spec PAPER_RECEIPT, p.16).
    valor_paper_receipt = fields.Selection([
        ('0', 'Follow terminal (TMS) setting'),
        ('1', 'Electronic / SMS only'),
        ('2', 'Print on terminal only'),
    ], string='Terminal Receipt', default='0',
        help='How the Valor terminal handles the cardholder receipt.')

    # Signature capture on terminal (spec SIGNATURE).
    valor_signature = fields.Boolean(
        string='Capture Signature on Terminal', default=False)

    @api.model
    def _load_pos_data_fields(self, config_id):
        """Expose Valor config to the POS frontend.

        Without this the JS PaymentInterface cannot read poll interval,
        timeout, tran mode, tip flags, etc. (they default to undefined).
        """
        result = super()._load_pos_data_fields(config_id)
        result.extend([
            'valor_terminal_id', 'valor_partial_approval_mode',
            'valor_poll_interval_ms', 'valor_timeout_seconds',
            'valor_tran_mode', 'valor_tip_on_terminal', 'valor_tip_editable',
            'valor_paper_receipt', 'valor_signature',
        ])
        return result
