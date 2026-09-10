# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.


from collections import defaultdict
from odoo import api, fields, models, _
from odoo.http import request
from odoo.tools import float_is_zero, float_compare
from odoo.exceptions import UserError, ValidationError


class POSorder(models.Model):
    _inherit = 'pos.order'

    total_bank_charge = fields.Float("Bnk Charge")
    currency_amount = fields.Float("currency amount")

    def _process_payment_lines(self, pos_order, order, pos_session, draft):
        prec_acc = order.currency_id.decimal_places

        order.with_context(backend_recomputation=True).write({'amount_paid': sum(order.payment_ids.mapped('amount')) + order.total_bank_charge})

        if not draft and not float_is_zero(pos_order['amount_return'], prec_acc):
            cash_payment_method = pos_session.payment_method_ids.filtered('is_cash_count')[:1]
            if not cash_payment_method:
                raise UserError(_("No cash statement found for this session. Unable to record returned cash."))
            return_payment_vals = {
                'name': _('return'),
                'pos_order_id': order.id,
                'amount': -pos_order['amount_return'],
                'payment_date': fields.Datetime.now(),
                'payment_method_id': cash_payment_method.id,
            }
            order.add_payment(return_payment_vals)

class ExchangeRate(models.Model):
    _inherit = "pos.payment"

    total_bank_charge = fields.Float("Bank Charge")
    currency_amount = fields.Float("currency amount")





class POSConfig(models.Model):
    _inherit = 'pos.payment.method'


    is_bank_charge = fields.Boolean("POS Bank Charges")

    journal_type = fields.Selection(string='Journal Type', related='journal_id.type', readonly=True)
    cahrges_type = fields.Selection([
        ('percentage', 'Percentage'),
        ], string="Bank Charge Type",default='percentage')

    cahrges_amount = fields.Float(string="Bank Charge Amount")

    bank_charge_prod_id = fields.Many2one('product.product', domain = [('type', '=', 'service'),
        ('available_in_pos', '=', True)],string="Bank Charge Product")

    currency_amount = fields.Float("currency amount")

    @api.onchange('bank_charge_prod_id')
    def onc_bank_charge_prod_id(self):
        for prod in self:
            if prod.bank_charge_prod_id.taxes_id:
                raise ValidationError(_("Add Product without taxes. !!!"))





    @api.model
    def _load_pos_data_fields(self, config_id):
        params = super()._load_pos_data_fields(config_id)
        params += ['is_bank_charge','cahrges_type','cahrges_amount','bank_charge_prod_id']
        return params
    #
    # @api.model
    # def _load_pos_data_fields(self, config_id):
    #     data = super()._load_pos_data_fields(config_id)
    #     data += ['is_ebt']
    #     return data

    @api.onchange('journal_id')
    def onc_journal_id(self):
        for pm in self:
            pm.is_bank_charge = False
