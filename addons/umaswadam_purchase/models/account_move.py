# -*- coding: utf-8 -*-
from odoo import api, models

VENDOR_TYPES = ('in_invoice', 'in_refund')


class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.model
    def _vendor_round_off(self, move_type, company_id=None):
        if move_type not in VENDOR_TYPES:
            return self.env['account.cash.rounding']
        company = self.env['res.company'].browse(company_id) if company_id else self.env.company
        return company.purchase_cash_rounding_id

    @api.model
    def default_get(self, fields_list):
        """A vendor bill / refund entered by hand starts with the company's Round Off."""
        res = super().default_get(fields_list)
        if 'invoice_cash_rounding_id' in fields_list and not res.get('invoice_cash_rounding_id'):
            move_type = res.get('move_type') or self.env.context.get('default_move_type')
            rounding = self._vendor_round_off(move_type, res.get('company_id'))
            if rounding:
                res['invoice_cash_rounding_id'] = rounding.id
        return res

    @api.model_create_multi
    def create(self, vals_list):
        """Same default for bills created by code (OCR intake, imports) or from
        a form that does not show the field. An explicit value, even empty, is kept."""
        for vals in vals_list:
            if 'invoice_cash_rounding_id' in vals:
                continue
            move_type = vals.get('move_type') or self.env.context.get('default_move_type')
            rounding = self._vendor_round_off(move_type, vals.get('company_id'))
            if rounding:
                vals['invoice_cash_rounding_id'] = rounding.id
        return super().create(vals_list)
