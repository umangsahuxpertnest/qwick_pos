# -*- coding: utf-8 -*-
import base64
import calendar
from datetime import date
from urllib.parse import quote

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from .gstr1_builder import GSTIN_RE, Gstr1Builder
from . import gstr1_xlsx

MONTHS = [(str(m), calendar.month_name[m]) for m in range(1, 13)]


class Gstr1Wizard(models.TransientModel):
    _name = 'umaswadam.gstr1.wizard'
    _description = 'GSTR-1 Return (Excel)'

    @api.model
    def _default_month(self):
        today = fields.Date.context_today(self)
        return str(12 if today.month == 1 else today.month - 1)

    @api.model
    def _default_year(self):
        today = fields.Date.context_today(self)
        return today.year - 1 if today.month == 1 else today.year

    company_id = fields.Many2one('res.company', string='Company', required=True,
                                 default=lambda self: self.env.company,
                                 domain=lambda self: [('id', 'in', self.env.companies.ids)])
    month = fields.Selection(MONTHS, string='Month', required=True, default=_default_month)
    year = fields.Integer(string='Year', required=True, default=_default_year)
    hsn_min_digits = fields.Selection(
        [('4', '4 digits (turnover up to Rs 5 crore)'), ('6', '6 digits (turnover above Rs 5 crore)')],
        string='Minimum HSN digits', required=True, default='4',
        help='Last financial year\'s aggregate turnover decides how many HSN digits the return needs.')
    file_data = fields.Binary(string='File', readonly=True, attachment=False)
    file_name = fields.Char(string='File name', readonly=True)

    def _gstr1_check_access(self):
        user = self.env.user
        if not (user.has_group('point_of_sale.group_pos_manager') or user.has_group('account.group_account_manager')):
            raise AccessError(_('Only Point of Sale administrators and accounting managers can download the GSTR-1 return.'))

    def _period(self):
        self.ensure_one()
        month = int(self.month)
        if not 2017 <= self.year <= 2100:
            raise UserError(_('Enter a valid year.'))
        last_day = calendar.monthrange(self.year, month)[1]
        return date(self.year, month, 1), date(self.year, month, last_day)

    def _build(self):
        self.ensure_one()
        self._gstr1_check_access()
        company = self.company_id
        gstin = (company.vat or '').strip().upper()
        if not gstin:
            raise UserError(_(
                'The company "%s" has no GSTIN yet. Enter it first: Settings > Companies > %s > Tax ID (GSTIN).',
                company.name, company.name))
        if not GSTIN_RE.match(gstin):
            raise UserError(_('The company GSTIN "%s" is not a valid 15-character GSTIN.', gstin))
        date_from, date_to = self._period()
        tz_name = self.env.user.tz or company.partner_id.tz or 'Asia/Kolkata'
        # Read-only report: sudo so a POS administrator without accounting
        # rights can read invoices and journal items. Every search in the
        # builder is limited to this company.
        env = self.sudo().with_company(company).env
        return Gstr1Builder(env, company.sudo(), date_from, date_to,
                            hsn_min_digits=self.hsn_min_digits, tz_name=tz_name).build()

    def action_download(self):
        self.ensure_one()
        builder = self._build()
        date_from, _date_to = self._period()
        period_label = date_from.strftime('%b-%Y')
        now = fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime('%d-%b-%Y %H:%M')
        content = gstr1_xlsx.write(builder, period_label, now)
        name = 'GSTR-1 %s %s.xlsx' % (self.company_id.name, date_from.strftime('%b-%y'))
        self.write({'file_data': base64.b64encode(content), 'file_name': name})
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s/%s/file_data/%s?download=true' % (self._name, self.id, quote(name)),
            'target': 'self',
        }
