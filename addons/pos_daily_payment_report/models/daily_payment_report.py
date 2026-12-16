# -*- coding: utf-8 -*-
"""Read-only figures behind Reports > Daily Payment Report.

What is counted. Every POS payment line of a completed order (paid, posted or
invoiced), on the local day it was taken. Lines are signed: change handed
back and refunds paid out are negative lines, so each day's figure is the
money that actually stayed. These are the same lines Odoo posts to the cash
and bank journals when a session closes, so the report reconciles with the
books and with each counter's expected cash.

Website shop payments (``payment.transaction`` done through a real payment
provider) are added to Online, unless a counter is picked: they belong to no
counter.

Why raw SQL. Grouping by the local day needs ``AT TIME ZONE``, which
``read_group`` cannot do. Raw SQL skips record rules, so every query is scoped
to ``self.env.companies`` and to counters of those companies.
"""

import io
import re
from datetime import datetime, time, timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools.misc import format_date

from .pos_payment_method import DAILY_REPORT_COLUMNS

# POS order states that are money taken. ``draft`` is an order still open on a
# till, ``cancel`` never took money.
POS_DONE_STATES = ('paid', 'done', 'invoiced')

COLLECTED = ('cash', 'card', 'online')
COLUMN_LABELS = dict(DAILY_REPORT_COLUMNS)

# One row per day is returned for the whole range, so the range is capped.
MAX_DAYS = 366

# Old timezone aliases (Asia/Calcutta -> Asia/Kolkata, ...): Odoo's own table
# of the names Ubuntu 24.04's tzdata dropped.
try:
    from odoo._monkeypatches.pytz import _tz_mapping as _TZ_ALIASES
except ImportError:  # pragma: no cover - other Odoo builds
    _TZ_ALIASES = {}

_PG_TZ_CACHE = {}


def _pg_timezone(cr, name):
    """``name`` as a timezone this database server accepts in ``AT TIME ZONE``.

    Users copied from older databases carry alias names such as
    ``Asia/Calcutta``. Python's pytz knows them; a PostgreSQL server on Ubuntu
    24.04 does not, and the query fails. Try the name, then its canonical
    form, and keep the first one Postgres lists; UTC if none.
    """
    name = name or 'UTC'
    key = (cr.dbname, name)
    if key not in _PG_TZ_CACHE:
        candidates = [name]
        try:
            candidates.append(pytz.timezone(name).zone)
        except pytz.UnknownTimeZoneError:
            pass
        if name in _TZ_ALIASES:
            candidates.append(_TZ_ALIASES[name])
        cr.execute("SELECT name FROM pg_timezone_names WHERE name = ANY(%s)", [candidates])
        known = {row[0] for row in cr.fetchall()}
        _PG_TZ_CACHE[key] = next((c for c in candidates if c in known), 'UTC')
    return _PG_TZ_CACHE[key]


def _blank_day():
    return {'cash': 0.0, 'card': 0.0, 'online': 0.0, 'credit': 0.0, 'bills': 0, 'refunds': 0}


# Bill-wise sheet (Daily Sale Report) -----------------------------------------
BILL_MODE_ORDER = ('cash', 'card', 'online', 'credit')
BILL_MODE_LABELS = {'cash': 'Cash', 'card': 'Card', 'online': 'Online', 'credit': 'On credit'}
BILL_TAX_KEYS = ('cgst', 'sgst', 'igst', 'other')
# GST component named by a tag on the tax's repartition lines, or by the tax's name.
GST_COMPONENTS = (('IGST', 'igst'), ('CGST', 'cgst'), ('SGST', 'sgst'), ('UTGST', 'sgst'), ('CESS', 'cess'))


def _gst_component_from_tags(tags):
    for key, value in GST_COMPONENTS:
        if any(tag == key or tag.startswith(key + ' ') for tag in tags):
            return value
    return None


def _gst_component_from_name(name):
    name = (name or '').upper()
    for key, value in GST_COMPONENTS:
        if key in name:
            return value
    return None


def _tax_tag_names(repartition_lines):
    lines = repartition_lines.filtered(lambda line: line.repartition_type == 'tax' and line.document_type == 'invoice')
    return {(tag.name or '').strip().upper() for tag in lines.tag_ids}


def _receipt_number(pos_reference):
    """'Order 00025-004-0010' -> '00025-004-0010', the number the till receipt prints."""
    ref = (pos_reference or '').strip()
    return re.sub(r'^\D*\s(?=\d)', '', ref) or ref


def _qty_text(qty):
    return ('%.3f' % qty).rstrip('0').rstrip('.') or '0'


def _items_text(order):
    """'Ghee 1kg, Sukhdi 500g × 2': the products of a bill, repeated lines merged."""
    qty_by_name = {}
    for line in order.lines:
        if line.product_id.type == 'combo' and not line.price_subtotal_incl:
            continue  # the combo's own items carry the price
        name = (line.full_product_name or line.product_id.display_name or '').strip()
        qty_by_name[name] = qty_by_name.get(name, 0.0) + (line.qty or 0.0)
    parts = []
    for name, qty in qty_by_name.items():
        if not qty:
            continue
        parts.append(name if abs(qty - 1) < 1e-9 else '%s × %s' % (name, _qty_text(qty)))
    return ', '.join(parts)


class PosDailyPaymentReport(models.AbstractModel):
    """Namespace for the report's read-only queries. No table, no records."""

    _name = 'pos.daily.payment.report'
    _description = 'Daily Payment Report (read-only figures)'

    # ------------------------------------------------------------------
    # Public API (RPC from the client action, and the Excel controller)
    # ------------------------------------------------------------------
    @api.model
    def get_filters(self):
        """What the page needs to draw its filter bar."""
        self._dpr_check_access()
        today = self._dpr_today()
        companies = self.env.companies
        configs = self.env['pos.config'].with_context(active_test=False).search(
            [('company_id', 'in', companies.ids)], order='name')
        fy_from = today.replace(month=1, day=1)
        if hasattr(self.env.company, 'compute_fiscalyear_dates'):
            fy_from = self.env.company.compute_fiscalyear_dates(today)['date_from']
            fy_from = fields.Date.to_date(fy_from)
        return {
            'today': today.isoformat(),
            'fy_from': fy_from.isoformat(),
            'stores': companies.mapped('name'),
            'company_ids': companies.ids,
            'currency_id': companies[:1].currency_id.id or self.env.company.currency_id.id,
            'mixed_currency': len(companies.currency_id) > 1,
            'configs': [
                {'id': config.id, 'name': config.name, 'active': config.active,
                 'store': config.company_id.name}
                for config in configs
            ],
            'has_website': self._dpr_has_online_payments(),
            'tz': self._dpr_timezone(),
            'max_days': MAX_DAYS,
            # Month to date: a report that opens empty every morning before
            # the first sale reads as broken. Today is one click away.
            'default_range': {
                'date_from': today.replace(day=1).isoformat(),
                'date_to': today.isoformat(),
            },
        }

    @api.model
    def get_report(self, date_from, date_to, config_ids=None, include_website=True):
        """Day-by-day collection for the period, plus the split by method."""
        self._dpr_check_access()
        companies = self.env.companies
        currency = self._dpr_currency()
        day_from, day_to = self._dpr_dates(date_from, date_to)
        # The queries below are raw SQL: write any pending ORM change first.
        self.env.flush_all()
        tz = self._dpr_timezone()
        start, stop = self._dpr_utc_bounds(day_from, day_to, tz)
        configs = self._dpr_configs(config_ids)

        days = {}
        day = day_from
        while day <= day_to:
            days[day] = _blank_day()
            day += timedelta(days=1)

        sources = []
        sources += self._dpr_pos_payments(days, start, stop, tz, configs, currency)
        website_note = None
        if include_website and not configs and self._dpr_has_online_payments():
            web_sources, website_note = self._dpr_website_payments(days, start, stop, tz, currency)
            sources += web_sources
        self._dpr_bill_counts(days, start, stop, tz, configs)

        rows = []
        totals = _blank_day()
        for day, figures in sorted(days.items()):
            for key in ('cash', 'card', 'online', 'credit'):
                figures[key] = currency.round(figures[key])
                totals[key] += figures[key]
            totals['bills'] += figures['bills']
            totals['refunds'] += figures['refunds']
            figures['total'] = currency.round(figures['cash'] + figures['card'] + figures['online'])
            rows.append(dict(
                figures,
                date=day.isoformat(),
                label=format_date(self.env, day, date_format='EEE dd MMM yyyy'),
                empty=not any(figures[k] for k in ('cash', 'card', 'online', 'credit', 'bills')),
            ))
        for key in ('cash', 'card', 'online', 'credit'):
            totals[key] = currency.round(totals[key])
        totals['total'] = currency.round(totals['cash'] + totals['card'] + totals['online'])

        order = {'cash': 0, 'card': 1, 'online': 2, 'credit': 3}
        sources.sort(key=lambda s: (order[s['column']], -abs(s['amount']), s['name']))
        data = {
            'date_from': day_from.isoformat(),
            'date_to': day_to.isoformat(),
            'period': '%s - %s' % (format_date(self.env, day_from), format_date(self.env, day_to)),
            'stores': companies.mapped('name'),
            'counters': configs.mapped('name'),
            'currency_id': currency.id,
            'tz': tz,
            'rows': rows,
            'totals': totals,
            'sources': sources,
            'has_credit': any(row['credit'] for row in rows),
            'website_included': bool(include_website and not configs and self._dpr_has_online_payments()),
            'website_note': website_note,
            'auto_methods': [s['name'] for s in sources if s.get('auto')],
        }
        data['notes'] = self._dpr_notes(data)
        return data

    @api.model
    def get_xlsx(self, date_from, date_to, config_ids=None, include_website=True):
        """The report as an Excel file: (bytes, file name)."""
        import xlsxwriter

        data = self.get_report(date_from, date_to, config_ids, include_website)
        currency = self.env['res.currency'].browse(data['currency_id'])
        buffer = io.BytesIO()
        book = xlsxwriter.Workbook(buffer, {'in_memory': True})
        sheet = book.add_worksheet(_('Daily Payment Report')[:31])
        bold = book.add_format({'bold': True})
        title = book.add_format({'bold': True, 'font_size': 14})
        head = book.add_format({'bold': True, 'bg_color': '#EFFBF7', 'border': 1, 'text_wrap': True,
                                'valign': 'vcenter'})
        head_r = book.add_format({'bold': True, 'bg_color': '#EFFBF7', 'border': 1, 'align': 'right',
                                  'text_wrap': True, 'valign': 'vcenter'})
        digits = currency.decimal_places
        money_fmt = '#,##0' + ('.' + '0' * digits if digits else '')
        money = book.add_format({'num_format': money_fmt, 'border': 1})
        money_b = book.add_format({'num_format': money_fmt, 'border': 1, 'bold': True, 'bg_color': '#F6F7F9'})
        count = book.add_format({'num_format': '0', 'border': 1})
        count_b = book.add_format({'num_format': '0', 'border': 1, 'bold': True, 'bg_color': '#F6F7F9'})
        date_fmt = book.add_format({'num_format': 'dd-mmm-yyyy ddd', 'border': 1, 'align': 'left'})
        text = book.add_format({'border': 1})
        text_b = book.add_format({'border': 1, 'bold': True, 'bg_color': '#F6F7F9'})
        muted = book.add_format({'font_color': '#667085', 'italic': True})

        sheet.write(0, 0, _('Daily Payment Report'), title)
        sheet.write(1, 0, _('Store'), bold)
        sheet.write(1, 1, ', '.join(data['stores']))
        sheet.write(2, 0, _('Period'), bold)
        sheet.write(2, 1, data['period'])
        sheet.write(3, 0, _('Counter'), bold)
        sheet.write(3, 1, ', '.join(data['counters']) or _('All counters'))
        sheet.write(4, 0, _('Currency'), bold)
        sheet.write(4, 1, currency.name)

        columns = [_('Date'), _('Cash'), _('Card'), _('Online'), _('Total Collection')]
        if data['has_credit']:
            columns.append(_('On credit (not collected)'))
        columns.append(_('Bills'))
        top = 6
        for col, label in enumerate(columns):
            sheet.write(top, col, label, head if col == 0 else head_r)
        line = top + 1
        for row in data['rows']:
            values = [row['cash'], row['card'], row['online'], row['total']]
            if data['has_credit']:
                values.append(row['credit'])
            sheet.write_datetime(line, 0, datetime.combine(fields.Date.to_date(row['date']), time.min), date_fmt)
            for col, value in enumerate(values, start=1):
                sheet.write_number(line, col, value, money)
            sheet.write_number(line, len(values) + 1, row['bills'], count)
            line += 1
        totals = data['totals']
        values = [totals['cash'], totals['card'], totals['online'], totals['total']]
        if data['has_credit']:
            values.append(totals['credit'])
        sheet.write(line, 0, _('Total'), text_b)
        for col, value in enumerate(values, start=1):
            sheet.write_number(line, col, value, money_b)
        sheet.write_number(line, len(values) + 1, totals['bills'], count_b)

        line += 3
        sheet.write(line - 1, 0, _('By payment method'), bold)
        for col, label in enumerate([_('Payment method'), _('Store'), _('Counted as'), _('Lines'), _('Amount')]):
            sheet.write(line, col, label, head_r if col >= 3 else head)
        line += 1
        for source in data['sources']:
            counted = COLUMN_LABELS[source['column']]
            if source.get('auto'):
                counted += ' ' + _('(automatic)')
            sheet.write(line, 0, source['name'], text)
            sheet.write(line, 1, source['store'], text)
            sheet.write(line, 2, counted, text)
            sheet.write_number(line, 3, source['lines'], count)
            sheet.write_number(line, 4, source['amount'], money)
            line += 1

        line += 1
        for note in self._dpr_notes(data):
            sheet.write(line, 0, note, muted)
            line += 1

        sheet.set_column(0, 0, 24)
        sheet.set_column(1, 2, 16)
        sheet.set_column(3, len(columns), 16)
        sheet.freeze_panes(top + 1, 1)
        book.close()
        name = _('Daily Payment Report %(start)s to %(end)s', start=data['date_from'], end=data['date_to'])
        return buffer.getvalue(), '%s.xlsx' % name

    # ------------------------------------------------------------------
    # Bill-wise sheet (Daily Sale Report)
    # ------------------------------------------------------------------
    @api.model
    def get_bills(self, date_from, date_to, config_ids=None):
        """One row per counter bill of the period: the bills the day-wise "Bills"
        count adds up. Bill No., customer, total, CGST / SGST (IGST and other tax
        only when there is any), payment mode and items."""
        self._dpr_check_access()
        companies = self.env.companies
        currency = self._dpr_currency()
        day_from, day_to = self._dpr_dates(date_from, date_to)
        self.env.flush_all()
        tz = self._dpr_timezone()
        configs = self._dpr_configs(config_ids)
        # Numbered over every counter of the store, then filtered: a bill keeps
        # its number when one counter is picked.
        fy_cache = {}
        bills = [bill for bill in self._dpr_bill_serials(day_from, day_to, tz, fy_cache)
                 if not configs or bill['config_id'] in configs.ids]
        company = companies[:1]
        fy_start = self._dpr_fiscal_year(company, day_from, fy_cache)[0]
        fy_next = self._dpr_fiscal_year(company, day_to, fy_cache)[0]
        orders = self.env['pos.order'].browse([bill['order_id'] for bill in bills])
        orders_by_id = {order.id: order for order in orders}
        net_by_order = self._dpr_order_net_amounts(orders)
        caches = {'entry': {}, 'tag': {}}
        rows = []
        for bill in bills:
            order = orders_by_id[bill['order_id']]
            split = self._dpr_order_tax_split(order, caches)
            row = {
                'id': order.id,
                'date': bill['day'].isoformat(),
                'label': bill['day'].strftime('%d-%m-%Y'),
                'serial': bill['serial'],
                'receipt': _receipt_number(order.pos_reference) or order.name,
                'customer': order.partner_id.name or _('Walk-in Customer'),
                'total': currency.round(order.amount_total),
                'mode': self._dpr_mode_text(net_by_order.get(order.id, {})),
                'items': _items_text(order),
                'refund': order.amount_total < 0,
            }
            row.update({key: currency.round(split[key]) for key in BILL_TAX_KEYS})
            rows.append(row)
        data = {
            'date_from': day_from.isoformat(),
            'date_to': day_to.isoformat(),
            'period': '%s - %s' % (format_date(self.env, day_from), format_date(self.env, day_to)),
            'stores': companies.mapped('name'),
            'counters': configs.mapped('name'),
            'currency_id': currency.id,
            'tz': tz,
            'rows': rows,
            'count': len(rows),
            'refunds': sum(1 for row in rows if row['refund']),
            'totals': {key: currency.round(sum(row[key] for row in rows))
                       for key in ('total',) + BILL_TAX_KEYS},
            'has_igst': any(abs(row['igst']) >= 0.005 for row in rows),
            'has_other': any(abs(row['other']) >= 0.005 for row in rows),
            'fy_start': fy_start.isoformat(),
            # A new financial year begins inside the period: Bill No. starts again at 1 there.
            'fy_restart': fy_next.isoformat() if fy_next != fy_start else False,
        }
        data['notes'] = self._dpr_bill_notes(data)
        return data

    @api.model
    def get_bills_xlsx(self, date_from, date_to, config_ids=None):
        """The bill-wise sheet as an Excel file: (bytes, file name)."""
        import xlsxwriter
        from xlsxwriter.utility import xl_range

        data = self.get_bills(date_from, date_to, config_ids)
        currency = self.env['res.currency'].browse(data['currency_id'])
        columns = [
            (_('Date'), 'date'),
            (_('Bill No.'), 'serial'),
            (_('Customer Name'), 'customer'),
            (_('Total Bill Amount'), 'total'),
            (_('CGST'), 'cgst'),
            (_('SGST'), 'sgst'),
        ]
        if data['has_igst']:
            columns.append((_('IGST'), 'igst'))
        if data['has_other']:
            columns.append((_('Other tax'), 'other'))
        columns += [(_('Payment Mode'), 'mode'), (_('Items Purchased'), 'items')]
        money_keys = ('total',) + BILL_TAX_KEYS
        widths = {'date': 12, 'serial': 9, 'customer': 24, 'mode': 18, 'items': 70}

        buffer = io.BytesIO()
        book = xlsxwriter.Workbook(buffer, {'in_memory': True})
        sheet = book.add_worksheet(_('Daily Sale Report')[:31])
        bold = book.add_format({'bold': True})
        money_fmt = '"%s"#,##0.00' % currency.symbol.replace('"', '')
        head = book.add_format({'bold': True, 'border': 1, 'align': 'center', 'valign': 'vcenter',
                                'text_wrap': True})
        cell_date = book.add_format({'num_format': 'dd-mm-yyyy', 'border': 1, 'align': 'left'})
        cell_int = book.add_format({'num_format': '0', 'border': 1, 'align': 'center'})
        cell_money = book.add_format({'num_format': money_fmt, 'border': 1})
        cell_text = book.add_format({'border': 1})
        total_text = book.add_format({'bold': True, 'border': 1, 'bg_color': '#F6F7F9'})
        total_money = book.add_format({'bold': True, 'border': 1, 'bg_color': '#F6F7F9', 'num_format': money_fmt})

        for col, (label, _key) in enumerate(columns):
            sheet.write(0, col, label, head)
        last = len(data['rows'])
        for index, row in enumerate(data['rows'], start=1):
            for col, (_label, key) in enumerate(columns):
                if key == 'date':
                    sheet.write_datetime(index, col,
                                         datetime.combine(fields.Date.to_date(row['date']), time.min), cell_date)
                elif key == 'serial':
                    sheet.write_number(index, col, row['serial'], cell_int)
                elif key in money_keys:
                    sheet.write_number(index, col, row[key], cell_money)
                else:
                    sheet.write_string(index, col, row[key] or '', cell_text)

        # Totals use SUBTOTAL, so they follow whatever the user filters in Excel.
        total_row = last + 1
        sheet.write(total_row, 0, _('Total'), total_text)
        for col, (_label, key) in enumerate(columns):
            if key in money_keys:
                if last:
                    sheet.write_formula(total_row, col, '=SUBTOTAL(109,%s)' % xl_range(1, col, last, col),
                                        total_money, data['totals'][key])
                else:
                    sheet.write_number(total_row, col, 0, total_money)
            elif col:
                sheet.write_blank(total_row, col, None, total_text)
        sheet.autofilter(0, 0, last, len(columns) - 1)
        sheet.freeze_panes(1, 0)
        for col, (_label, key) in enumerate(columns):
            sheet.set_column(col, col, widths.get(key, 14))

        notes_sheet = book.add_worksheet(_('Notes')[:31])
        notes_sheet.set_column(0, 0, 16)
        notes_sheet.set_column(1, 1, 90)
        info = [
            (_('Store'), ', '.join(data['stores'])),
            (_('Period'), data['period']),
            (_('Counter'), ', '.join(data['counters']) or _('All counters')),
            (_('Currency'), currency.name),
        ]
        for line, (label, value) in enumerate(info):
            notes_sheet.write(line, 0, label, bold)
            notes_sheet.write(line, 1, value)
        for line, note in enumerate(data['notes'], start=len(info) + 1):
            notes_sheet.write(line, 0, note)
        book.close()
        name = _('Daily Sale Report %(start)s to %(end)s', start=data['date_from'], end=data['date_to'])
        return buffer.getvalue(), '%s.xlsx' % name

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    @api.model
    def _dpr_pos_payments(self, days, start, stop, tz, configs, currency):
        """Add POS payment lines to ``days``; return one source row per method."""
        query = """
            SELECT (p.payment_date AT TIME ZONE 'UTC' AT TIME ZONE %(tz)s)::date AS day,
                   p.payment_method_id AS method_id,
                   SUM(p.amount) AS amount,
                   COUNT(*) AS lines
              FROM pos_payment p
              JOIN pos_order o ON o.id = p.pos_order_id
             WHERE o.state IN %(states)s
               AND o.company_id IN %(company_ids)s
               AND p.payment_date >= %(start)s
               AND p.payment_date < %(stop)s
               {config_clause}
          GROUP BY 1, 2
        """.format(config_clause='AND o.config_id IN %(config_ids)s' if configs else '')
        self.env.cr.execute(query, {
            'tz': tz,
            'states': POS_DONE_STATES,
            'company_ids': tuple(self.env.companies.ids),
            'start': start,
            'stop': stop,
            'config_ids': tuple(configs.ids) or (0,),
        })
        fetched = self.env.cr.dictfetchall()
        methods = self.env['pos.payment.method'].sudo().with_context(active_test=False).browse(
            sorted({row['method_id'] for row in fetched}))
        resolved = {method.id: method._daily_report_column_resolved() for method in methods}
        sources = {}
        for row in fetched:
            column, auto = resolved[row['method_id']]
            days.setdefault(row['day'], _blank_day())[column] += row['amount'] or 0.0
            source = sources.setdefault(row['method_id'], {'amount': 0.0, 'lines': 0})
            source['amount'] += row['amount'] or 0.0
            source['lines'] += row['lines']
        result = []
        for method in methods:
            column, auto = resolved[method.id]
            result.append({
                'key': 'pos-%s' % method.id,
                'kind': 'pos',
                'res_id': method.id,
                'name': method.name,
                'store': method.company_id.name or '',
                'column': column,
                'column_label': COLUMN_LABELS[column],
                'auto': auto,
                'archived': not method.active,
                'amount': currency.round(sources[method.id]['amount']),
                'lines': sources[method.id]['lines'],
            })
        return result

    @api.model
    def _dpr_bill_counts(self, days, start, stop, tz, configs):
        """Orders (bills) and refunds per day, each on the day of its first payment."""
        query = """
            SELECT (first_paid AT TIME ZONE 'UTC' AT TIME ZONE %(tz)s)::date AS day,
                   COUNT(*) FILTER (WHERE amount_total >= 0) AS bills,
                   COUNT(*) FILTER (WHERE amount_total < 0) AS refunds
              FROM (
                    SELECT o.id, o.amount_total, MIN(p.payment_date) AS first_paid
                      FROM pos_order o
                      JOIN pos_payment p ON p.pos_order_id = o.id
                     WHERE o.state IN %(states)s
                       AND o.company_id IN %(company_ids)s
                       AND p.payment_date >= %(start)s
                       AND p.payment_date < %(stop)s
                       {config_clause}
                  GROUP BY o.id, o.amount_total
                   ) orders
          GROUP BY 1
        """.format(config_clause='AND o.config_id IN %(config_ids)s' if configs else '')
        self.env.cr.execute(query, {
            'tz': tz,
            'states': POS_DONE_STATES,
            'company_ids': tuple(self.env.companies.ids),
            'start': start,
            'stop': stop,
            'config_ids': tuple(configs.ids) or (0,),
        })
        for row in self.env.cr.dictfetchall():
            day = days.setdefault(row['day'], _blank_day())
            day['bills'] += row['bills']
            day['refunds'] += row['refunds']

    @api.model
    def _dpr_website_payments(self, days, start, stop, tz, currency):
        """Add website / online-provider payments to Online.

        Counted: transactions confirmed (``done``) through a real payment
        provider, refunds included (they carry negative amounts). Left out:
        card-saving checks (``validation``), manual providers such as wire
        transfer or cash on delivery (``custom``), the demo provider, providers
        in test mode, and payments made for a POS order (the POS line already
        counts them). A transaction in another currency than the store's is
        left out and reported in the note, never converted silently.
        """
        tx_model = self.env['payment.transaction']
        pos_clause = 'AND tx.pos_order_id IS NULL' if 'pos_order_id' in tx_model._fields else ''
        query = """
            SELECT (tx.last_state_change AT TIME ZONE 'UTC' AT TIME ZONE %(tz)s)::date AS day,
                   tx.provider_id,
                   tx.currency_id,
                   SUM(tx.amount) AS amount,
                   COUNT(*) AS lines
              FROM payment_transaction tx
              JOIN payment_provider pp ON pp.id = tx.provider_id
             WHERE tx.state = 'done'
               AND tx.operation IS DISTINCT FROM 'validation'
               AND pp.code NOT IN ('custom', 'demo')
               AND pp.state != 'test'
               AND tx.company_id IN %(company_ids)s
               AND tx.last_state_change >= %(start)s
               AND tx.last_state_change < %(stop)s
               {pos_clause}
          GROUP BY 1, 2, 3
        """.format(pos_clause=pos_clause)
        self.env.cr.execute(query, {
            'tz': tz,
            'company_ids': tuple(self.env.companies.ids),
            'start': start,
            'stop': stop,
        })
        sources = {}
        skipped = 0
        for row in self.env.cr.dictfetchall():
            if row['currency_id'] != currency.id:
                skipped += row['lines']
                continue
            days.setdefault(row['day'], _blank_day())['online'] += row['amount'] or 0.0
            source = sources.setdefault(row['provider_id'], {'amount': 0.0, 'lines': 0})
            source['amount'] += row['amount'] or 0.0
            source['lines'] += row['lines']
        providers = self.env['payment.provider'].sudo().browse(list(sources))
        result = [{
            'key': 'web-%s' % provider.id,
            'kind': 'website',
            'res_id': provider.id,
            'name': _('Website: %s', provider.name),
            'store': provider.company_id.name or '',
            'column': 'online',
            'column_label': COLUMN_LABELS['online'],
            'auto': False,
            'archived': False,
            'amount': currency.round(sources[provider.id]['amount']),
            'lines': sources[provider.id]['lines'],
        } for provider in providers]
        note = None
        if skipped:
            note = _('%(count)s website payment(s) in another currency than %(currency)s are not included.',
                     count=skipped, currency=currency.name)
        return result, note

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @api.model
    def _dpr_check_access(self):
        """Collection figures are for POS administrators.

        The queries are raw SQL, so this check is what keeps cashiers and
        portal users out; the menu's group only hides the entry.
        """
        if not self.env.user.has_group('point_of_sale.group_pos_manager'):
            raise AccessError(_('Only Point of Sale administrators can open the Daily Payment Report.'))

    @api.model
    def _dpr_has_online_payments(self):
        return 'payment.transaction' in self.env and 'payment.provider' in self.env

    @api.model
    def _dpr_timezone(self):
        return _pg_timezone(self.env.cr, self.env.user.tz or self.env.context.get('tz'))

    @api.model
    def _dpr_today(self):
        tz = pytz.timezone(self._dpr_timezone())
        return pytz.utc.localize(fields.Datetime.now()).astimezone(tz).date()

    @api.model
    def _dpr_dates(self, date_from, date_to):
        try:
            day_from = fields.Date.to_date(date_from)
            day_to = fields.Date.to_date(date_to)
        except (TypeError, ValueError):
            day_from = day_to = None
        if not day_from or not day_to:
            raise UserError(_('Pick a From date and a To date.'))
        if day_from > day_to:
            raise UserError(_('The From date is after the To date.'))
        if (day_to - day_from).days + 1 > MAX_DAYS:
            raise UserError(_('Pick a period of at most %s days.', MAX_DAYS))
        return day_from, day_to

    @api.model
    def _dpr_utc_bounds(self, day_from, day_to, tz_name):
        """Local inclusive days -> naive UTC half-open range [start, stop)."""
        tz = pytz.timezone(tz_name)

        def utc(day):
            local = tz.localize(datetime.combine(day, time.min))
            return local.astimezone(pytz.utc).replace(tzinfo=None)

        return utc(day_from), utc(day_to + timedelta(days=1))

    @api.model
    def _dpr_configs(self, config_ids):
        """Counters picked on the page, kept only if they belong to the
        stores being read (a hand-made request cannot reach another store)."""
        ids = [int(cid) for cid in (config_ids or []) if str(cid).isdigit()]
        if not ids:
            return self.env['pos.config']
        return self.env['pos.config'].with_context(active_test=False).search(
            [('id', 'in', ids), ('company_id', 'in', self.env.companies.ids)])

    @api.model
    def _dpr_notes(self, data):
        notes = [
            _('Amounts are net of change given back and refunds paid out.'),
            _('On credit is sold on a customer account: not yet received, so not in the collection.'),
            _('Days are in the %s timezone.', data['tz']),
        ]
        if data['website_included']:
            notes.append(_('Online includes website shop payments received through a payment provider.'))
        if data['website_note']:
            notes.append(data['website_note'])
        return notes

    @api.model
    def _dpr_bill_notes(self, data):
        notes = [
            _('One row per bill. Bill No. runs on from 1 through the financial year (this one began on '
              '%s), in the order the bills were paid, across all counters of the store. It starts again '
              'at 1 when a new financial year begins.',
              format_date(self.env, fields.Date.to_date(data['fy_start']))),
        ]
        if data['fy_restart']:
            notes.append(_('A new financial year begins on %s: Bill No. starts again at 1 there.',
                           format_date(self.env, fields.Date.to_date(data['fy_restart']))))
        notes += [
            _('The printed receipt number is shown beside each Bill No.'),
            _('CGST and SGST are split from the tax on each bill; together they add up to the tax on the bill.'),
            _('Payment Mode lists the methods used, net of change given back. Website shop orders are not included.'),
            _('Days are in the %s timezone.', data['tz']),
        ]
        if data['counters']:
            notes.append(_('Only the counters picked are listed, so Bill No. can have gaps.'))
        return notes

    @api.model
    def _dpr_currency(self):
        """The currency of the stores ticked; refused when they differ."""
        companies = self.env.companies
        if len(companies.currency_id) > 1:
            raise UserError(_(
                'The stores ticked in the company switcher keep their books in '
                'different currencies (%(currencies)s). Tick stores that share '
                'one currency: amounts in different currencies cannot be added up.',
                currencies=', '.join(companies.currency_id.mapped('name'))))
        return companies[:1].currency_id or self.env.company.currency_id

    @api.model
    def _dpr_fiscal_year(self, company, day, cache):
        """(first day, last day) of the store's financial year that holds ``day``."""
        for interval in cache.setdefault(company.id, []):
            if interval[0] <= day <= interval[1]:
                return interval
        dates = company.compute_fiscalyear_dates(day)
        interval = (fields.Date.to_date(dates['date_from']), fields.Date.to_date(dates['date_to']))
        cache[company.id].append(interval)
        return interval

    @api.model
    def _dpr_bill_serials(self, day_from, day_to, tz, fy_cache):
        """Every counter bill paid from ``day_from`` to ``day_to``, with its Bill No.

        Bill No. runs on from 1 through each store's financial year, over all its
        counters, in the order the bills were paid, and starts again at 1 when a
        new financial year begins. The bills are counted from the first day of the
        financial year, so a bill has the same number whatever period is shown.
        """
        companies = self.env.companies
        fy_start = min(self._dpr_fiscal_year(company, day_from, fy_cache)[0] for company in companies)
        start = self._dpr_utc_bounds(fy_start, day_to, tz)[0]
        stop = self._dpr_utc_bounds(day_from, day_to, tz)[1]
        self.env.cr.execute("""
            SELECT o.id AS order_id, o.company_id, o.config_id,
                   MIN(p.payment_date) AS first_paid,
                   (MIN(p.payment_date) AT TIME ZONE 'UTC' AT TIME ZONE %(tz)s)::date AS day
              FROM pos_order o
              JOIN pos_payment p ON p.pos_order_id = o.id
             WHERE o.state IN %(states)s
               AND o.company_id IN %(company_ids)s
               AND p.payment_date >= %(start)s
               AND p.payment_date < %(stop)s
          GROUP BY o.id, o.company_id, o.config_id
          ORDER BY first_paid, o.id
        """, {
            'tz': tz,
            'states': POS_DONE_STATES,
            'company_ids': tuple(companies.ids),
            'start': start,
            'stop': stop,
        })
        by_id = {company.id: company for company in companies}
        counts = {}
        bills = []
        for row in self.env.cr.dictfetchall():
            year = self._dpr_fiscal_year(by_id[row['company_id']], row['day'], fy_cache)
            key = (row['company_id'], year[0])
            counts[key] = counts.get(key, 0) + 1
            if day_from <= row['day'] <= day_to:
                bills.append(dict(row, serial=counts[key]))
        return bills

    @api.model
    def _dpr_order_net_amounts(self, orders):
        """{order id: {column: net amount}} from the payment lines of the orders."""
        if not orders:
            return {}
        self.env.cr.execute("""
            SELECT p.pos_order_id AS order_id, p.payment_method_id AS method_id, SUM(p.amount) AS amount
              FROM pos_payment p
             WHERE p.pos_order_id IN %(ids)s
          GROUP BY p.pos_order_id, p.payment_method_id
        """, {'ids': tuple(orders.ids)})
        fetched = self.env.cr.dictfetchall()
        methods = self.env['pos.payment.method'].sudo().with_context(active_test=False).browse(
            sorted({row['method_id'] for row in fetched}))
        column_of = {method.id: method._daily_report_column_resolved()[0] for method in methods}
        result = {}
        for row in fetched:
            net = result.setdefault(row['order_id'], {})
            column = column_of[row['method_id']]
            net[column] = net.get(column, 0.0) + (row['amount'] or 0.0)
        return result

    @staticmethod
    def _dpr_mode_text(net):
        parts = [BILL_MODE_LABELS[column] for column in BILL_MODE_ORDER if abs(net.get(column, 0.0)) >= 0.005]
        return ' + '.join(parts) or _('No payment')

    @api.model
    def _dpr_order_tax_split(self, order, caches):
        split = dict.fromkeys(BILL_TAX_KEYS, 0.0)
        for line in order.lines:
            for key, amount in self._dpr_line_tax_split(order, line, caches).items():
                split[key] += amount
        return split

    @api.model
    def _dpr_line_tax_split(self, order, line, caches):
        """(CGST, SGST, IGST, other) of one POS line. The parts add up to the tax the
        line carries (price incl. tax less price excl. tax), so a bill's parts add up
        to its tax. Same split as the GSTR-1 return (umaswadam_gstr1)."""
        split = dict.fromkeys(BILL_TAX_KEYS, 0.0)
        stored = (line.price_subtotal_incl or 0.0) - (line.price_subtotal or 0.0)
        taxes = line.tax_ids_after_fiscal_position
        offset = 0.0
        if taxes:
            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            result = taxes.compute_all(price, currency=order.currency_id, quantity=line.qty,
                                       product=line.product_id, partner=order.partner_id,
                                       is_refund=line.qty < 0)
            for tax in result['taxes']:
                component = self._dpr_entry_component(tax['id'], tax.get('tag_ids'), caches)
                if component == 'offset':
                    offset += tax['amount']
                elif component in ('cgst', 'sgst', 'igst'):
                    split[component] += tax['amount']
                else:
                    split['other'] += tax['amount']
        calc = sum(split.values()) + offset
        if abs(calc) < 0.0001:
            split['other'] += stored
        elif abs(stored - calc) > 0.005:
            factor = stored / calc
            split = {key: value * factor for key, value in split.items()}
        return split

    @api.model
    def _dpr_entry_component(self, tax_id, tag_ids, caches):
        """GST component ('cgst', 'sgst', 'igst', 'cess'), 'offset' or None for one tax amount."""
        key = (tax_id, tuple(tag_ids or ()))
        if key not in caches['entry']:
            tags = [self._dpr_tag_name(tag_id, caches) for tag_id in key[1]]
            component = _gst_component_from_tags(tags)
            if not component and not tags:
                tax = self.env['account.tax'].browse(tax_id)
                if _tax_tag_names(tax.repartition_line_ids):
                    # Export / SEZ "with payment" taxes post an untagged -IGST offset.
                    component = 'offset'
                else:
                    component = _gst_component_from_name(tax.name)
            caches['entry'][key] = component
        return caches['entry'][key]

    @api.model
    def _dpr_tag_name(self, tag_id, caches):
        if tag_id not in caches['tag']:
            caches['tag'][tag_id] = (self.env['account.account.tag'].browse(tag_id).name or '').strip().upper()
        return caches['tag'][tag_id]
