# -*- coding: utf-8 -*-
"""Writes a built Gstr1Builder as the GST offline-tool workbook.

Sheet names, row-1 titles and row-4 headers follow the TallyPrime GSTR-1
export the client uses (data from row 5). Table 12 is split into hsn(b2b)
and hsn(b2c), as the GST portal requires from the January 2025 period.
"""
import io

import xlsxwriter

from .gstr1_builder import r2, gst_date

B2B_HEAD = ['GSTIN/UIN of Recipient', 'Receiver Name', 'Invoice Number', 'Invoice date', 'Invoice Value',
            'Place Of Supply', 'Reverse Charge', 'Applicable % of Tax Rate', 'Invoice Type', 'E-Commerce GSTIN',
            'Rate', 'Taxable Value', 'Cess Amount']
B2BA_HEAD = ['GSTIN/UIN of Recipient', 'Receiver Name', 'Original Invoice Number', 'Original Invoice date',
             'Revised Invoice Number', 'Revised Invoice date', 'Invoice Value', 'Place Of Supply', 'Reverse Charge',
             'Applicable % of Tax Rate', 'Invoice Type', 'E-Commerce GSTIN', 'Rate', 'Taxable Value', 'Cess Amount']
B2CL_HEAD = ['Invoice Number', 'Invoice date', 'Invoice Value', 'Place Of Supply', 'Applicable % of Tax Rate',
             'Rate', 'Taxable Value', 'Cess Amount', 'E-Commerce GSTIN']
B2CLA_HEAD = ['Original Invoice Number', 'Original Invoice date', 'Original Place Of Supply',
              'Revised Invoice Number', 'Revised Invoice date', 'Invoice Value', 'Applicable % of Tax Rate', 'Rate',
              'Taxable Value', 'Cess Amount', 'E-Commerce GSTIN']
B2CS_HEAD = ['Type', 'Place Of Supply', 'Applicable % of Tax Rate', 'Rate', 'Taxable Value', 'Cess Amount',
             'E-Commerce GSTIN']
B2CSA_HEAD = ['Financial Year', 'Original Month', 'Place Of Supply', 'Type', 'Applicable % of Tax Rate', 'Rate',
              'Taxable Value', 'Cess Amount', 'E-Commerce GSTIN']
CDNR_HEAD = ['GSTIN/UIN of Recipient', 'Receiver Name', 'Note Number', 'Note Date', 'Note Type', 'Place Of Supply',
             'Reverse Charge', 'Note Supply Type', 'Note Value', 'Applicable % of Tax Rate', 'Rate', 'Taxable Value',
             'Cess Amount']
CDNRA_HEAD = ['GSTIN/UIN of Recipient', 'Receiver Name', 'Original Note Number', 'Original Note Date',
              'Revised Note Number', 'Revised Note Date', 'Note Type', 'Place Of Supply', 'Reverse Charge',
              'Note Supply Type', 'Note Value', 'Applicable % of Tax Rate', 'Rate', 'Taxable Value', 'Cess Amount']
CDNUR_HEAD = ['UR Type', 'Note Number', 'Note Date', 'Note Type', 'Place Of Supply', 'Note Value',
              'Applicable % of Tax Rate', 'Rate', 'Taxable Value', 'Cess Amount']
CDNURA_HEAD = ['UR Type', 'Original Note Number', 'Original Note Date', 'Revised Note Number', 'Revised Note Date',
               'Note Type', 'Place Of Supply', 'Note Value', 'Applicable % of Tax Rate', 'Rate', 'Taxable Value',
               'Cess Amount']
EXP_HEAD = ['Export Type', 'Invoice Number', 'Invoice date', 'Invoice Value', 'Port Code', 'Shipping Bill Number',
            'Shipping Bill Date', 'Rate', 'Taxable Value', 'Cess Amount']
EXPA_HEAD = ['Export Type', 'Original Invoice Number', 'Original Invoice date', 'Revised Invoice Number',
             'Revised Invoice date', 'Invoice Value', 'Port Code', 'Shipping Bill Number', 'Shipping Bill Date',
             'Rate', 'Taxable Value', 'Cess Amount']
AT_HEAD = ['Place Of Supply', 'Applicable % of Tax Rate', 'Rate', 'Gross Advance Received', 'Cess Amount']
ATA_HEAD = ['Financial Year', 'Original Month', 'Original Place Of Supply', 'Applicable % of Tax Rate', 'Rate',
            'Gross Advance Received', 'Cess Amount']
ATADJ_HEAD = ['Place Of Supply', 'Applicable % of Tax Rate', 'Rate', 'Gross Advance Adjusted', 'Cess Amount']
ATADJA_HEAD = ['Financial Year', 'Original Month', 'Original Place Of Supply', 'Applicable % of Tax Rate', 'Rate',
               'Gross Advance Adjusted', 'Cess Amount']
EXEMP_HEAD = ['Description', 'Nil Rated Supplies', 'Exempted (other than nil rated/non GST supply )',
              'Non-GST supplies']
HSN_HEAD = ['HSN', 'Description', 'UQC', 'Total Quantity', 'Total Value', 'Rate', 'Taxable Value',
            'Integrated Tax Amount', 'Central Tax Amount', 'State/UT Tax Amount', 'Cess Amount']
DOCS_HEAD = ['Nature of Document', 'Sr. No. From', 'Sr. No. To', 'Total Number', 'Cancelled']

# Columns written as money (2 decimals), by header.
MONEY = {'Invoice Value', 'Taxable Value', 'Cess Amount', 'Note Value', 'Total Value', 'Integrated Tax Amount',
         'Central Tax Amount', 'State/UT Tax Amount', 'Gross Advance Received', 'Gross Advance Adjusted',
         'Nil Rated Supplies', 'Exempted (other than nil rated/non GST supply )', 'Non-GST supplies'}

COMPONENT_LABELS = [('igst', 'Integrated tax (IGST)'), ('cgst', 'Central tax (CGST)'),
                    ('sgst', 'State tax (SGST)'), ('cess', 'Cess')]


def _rate(value):
    value = round(value or 0.0, 3)
    return int(value) if value == int(value) else value


class _Book:
    def __init__(self):
        self.buf = io.BytesIO()
        self.wb = xlsxwriter.Workbook(self.buf, {'in_memory': True})
        add = self.wb.add_format
        self.f_title = add({'bold': True, 'font_size': 11})
        self.f_head = add({'bold': True, 'bg_color': '#D9E1F2', 'border': 1, 'text_wrap': True, 'valign': 'top'})
        self.f_band = add({'bold': True, 'align': 'center', 'bg_color': '#F2F2F2', 'border': 1})
        self.f_money = add({'num_format': '0.00'})
        self.f_money_b = add({'num_format': '0.00', 'bold': True})
        self.f_text = add({'num_format': '@'})
        self.f_bold = add({'bold': True})
        self.f_warn = add({'bold': True, 'font_color': '#C00000'})
        self.f_ok = add({'bold': True, 'font_color': '#08805F'})
        self.f_wrap = add({'text_wrap': True, 'valign': 'top'})

    def table(self, name, title, head, rows, bands=(), row2=None):
        ws = self.wb.add_worksheet(name)
        ws.write(0, 0, title, self.f_title)
        for col, text, last_col in bands:
            if last_col and last_col > col:
                ws.merge_range(0, col, 0, last_col, text, self.f_band)
            else:
                ws.write(0, col, text, self.f_band)
        if row2:
            for col, text in row2:
                ws.write(1, col, text, self.f_bold)
        for col, label in enumerate(head):
            ws.write(3, col, label, self.f_head)
            ws.set_column(col, col, max(12, min(len(label) + 2, 46)))
        ws.set_row(3, 30)
        for r, row in enumerate(rows, start=4):
            for col, value in enumerate(row):
                if value is None or value == '':
                    continue
                if head[col] in MONEY and isinstance(value, (int, float)):
                    ws.write_number(r, col, r2(value), self.f_money)
                elif isinstance(value, (int, float)):
                    ws.write_number(r, col, value)
                else:
                    ws.write_string(r, col, str(value), self.f_text)
        ws.freeze_panes(4, 0)
        return ws

    def close(self):
        self.wb.close()
        return self.buf.getvalue()


def write(builder, period_label, generated_on):
    b = builder
    book = _Book()
    company = b.company

    # Help -------------------------------------------------------------
    ws = book.wb.add_worksheet('Help Instruction')
    ws.set_column(0, 0, 120)
    lines = [
        ('Help Instructions', book.f_title),
        ('GSTR-1 for %s  |  GSTIN %s  |  Period %s' % (company.name, b.company_gstin, period_label), book.f_bold),
        ('Generated %s from Qwik POS till sales and invoices.' % generated_on, None),
        ('', None),
        ('1. The sheets b2b,sez,de ... docs follow the GST offline tool layout. Import this workbook into the offline tool, check, and generate the JSON to upload.', None),
        ('2. The offline tool does not read the "Help Instruction" and "check" sheets. Read the "check" sheet before filing: it lists missing HSN codes, sales without tax and other points to correct.', None),
        ('3. Amendment sheets (b2ba, b2cla, b2csa, cdnra, cdnura, expa, ata, atadja) and advances (at, atadj) are left empty: they are entered by the accountant when needed.', None),
        ('4. Till sales are B2C. A sale to a customer with a GSTIN appears in b2b only when it was invoiced to that customer.', None),
        ('5. Sales without any tax are reported as Nil rated (exemp sheet and HSN at rate 0).', None),
        ('6. Table 12 (HSN) is split into hsn(b2b) for supplies to registered persons and hsn(b2c) for all others.', None),
        ('7. docs: each till session is its own receipt series (the receipt number restarts each session). Skipped numbers are counted as cancelled.', None),
        ('8. Use a separate workbook for each month. Do not edit amounts here: correct the sales in the system and download again.', None),
    ]
    for i, (text, fmt) in enumerate(lines):
        ws.write(i, 0, text, fmt) if fmt else ws.write(i, 0, text)

    # b2b ---------------------------------------------------------------
    rows = []
    for row in sorted(b.b2b.values(), key=lambda r: (r['date'], r['number'], r['rate'])):
        rows.append([row['gstin'], row['partner'].name, row['number'], gst_date(row['date']), row['value'],
                     b.pos_label(row['pos_code']), 'Y' if row['reverse_charge'] else 'N', None,
                     row['supply_type'], None, _rate(row['rate']), row['taxable'], row['cess']])
    book.table('b2b,sez,de', 'Summary For B2B(4)', B2B_HEAD, rows)
    book.table('b2ba', 'Summary For B2BA', B2BA_HEAD, [],
               bands=[(1, 'Original details ', 3), (4, 'Revised Details ', 13)])

    # b2cl --------------------------------------------------------------
    rows = []
    for row in sorted(b.b2cl.values(), key=lambda r: (r['date'], r['number'], r['rate'])):
        rows.append([row['number'], gst_date(row['date']), row['value'], b.pos_label(row['pos_code']), None,
                     _rate(row['rate']), row['taxable'], row['cess'], None])
    book.table('b2cl', 'Summary For B2CL(5)', B2CL_HEAD, rows)
    book.table('b2cla', 'Summary For B2CLA', B2CLA_HEAD, [],
               bands=[(1, 'Original details ', 2), (4, 'Revised Details ', 9)])

    # b2cs --------------------------------------------------------------
    rows = [[r['type'], r['pos'], None, _rate(r['rate']), r['taxable'], r['cess'], None] for r in b.b2cs_rows()]
    book.table('b2cs', 'Summary For B2CS(7)', B2CS_HEAD, rows)
    book.table('b2csa', 'Summary For B2CSA', B2CSA_HEAD, [],
               bands=[(1, 'Original details ', 1), (2, 'Revised details', 7)])

    # cdnr / cdnur ------------------------------------------------------
    rows = []
    for row in sorted(b.cdnr.values(), key=lambda r: (r['date'], r['number'], r['rate'])):
        rows.append([row['gstin'], row['partner'].name, row['number'], gst_date(row['date']), row['note'],
                     b.pos_label(row['pos_code']), 'Y' if row['reverse_charge'] else 'N', row['supply_type'],
                     row['value'], None, _rate(row['rate']), abs(row['taxable']), abs(row['cess'])])
    book.table('cdnr', 'Summary For CDNR(9B)', CDNR_HEAD, rows)
    book.table('cdnra', 'Summary For CDNRA', CDNRA_HEAD, [],
               bands=[(1, 'Original details ', 3), (4, 'Revised details', 13)])
    rows = []
    for row in sorted(b.cdnur.values(), key=lambda r: (r['date'], r['number'], r['rate'])):
        rows.append([row['ur_type'], row['number'], gst_date(row['date']), row['note'], b.pos_label(row['pos_code']),
                     row['value'], None, _rate(row['rate']), abs(row['taxable']), abs(row['cess'])])
    book.table('cdnur', 'Summary For CDNUR(9B)', CDNUR_HEAD, rows)
    book.table('cdnura', 'Summary For CDNURA', CDNURA_HEAD, [],
               bands=[(1, 'Original details ', 2), (3, 'Revised details', 10)])

    # exp ---------------------------------------------------------------
    rows = []
    for row in sorted(b.exp.values(), key=lambda r: (r['date'], r['number'], r['rate'])):
        rows.append([row['export_type'], row['number'], gst_date(row['date']), row['value'], None, None, None,
                     _rate(row['rate']), row['taxable'], row['cess']])
    book.table('exp', 'Summary For EXP(6)', EXP_HEAD, rows)
    book.table('expa', 'Summary For EXPA', EXPA_HEAD, [],
               bands=[(1, 'Original details ', 2), (3, 'Revised details', 10)])

    # advances: always empty here -----------------------------------------
    book.table('at', 'Summary For Advance Received (11B) ', AT_HEAD, [])
    book.table('ata', 'Summary For Amended Tax Liability(Advance Received) ', ATA_HEAD, [],
               bands=[(1, 'Original details ', 2), (3, 'Revised details', 5)])
    book.table('atadj', 'Summary For Advance Adjusted (11B) ', ATADJ_HEAD, [])
    book.table('atadja', 'Summary For Amendement Of Adjustment Advances', ATADJA_HEAD, [],
               bands=[(1, 'Original details ', 2), (3, 'Revised details', 5)])

    # exemp -------------------------------------------------------------
    book.table('exemp', 'Summary For Nil rated, exempted and non GST outward supplies (8)', EXEMP_HEAD,
               [list(r) for r in b.exemp_rows()])

    # hsn ---------------------------------------------------------------
    for bucket in ('b2b', 'b2c'):
        rows = []
        for r in b.hsn_rows(bucket):
            qty = round(r['qty'], 3)
            rows.append([r['hsn'], r['description'], r['uqc'], int(qty) if qty == int(qty) else qty, r['total'],
                         _rate(r['rate']), r['taxable'], r['igst'], r['cgst'], r['sgst'], r['cess']])
        book.table('hsn(%s)' % bucket, 'Summary For HSN(12)', HSN_HEAD, rows)

    # docs --------------------------------------------------------------
    rows = [[d['nature'], d['from'], d['to'], d['total'], d['cancelled']] for d in b.docs]
    ws = book.table('docs', 'Summary of documents issued during the tax period (13)', DOCS_HEAD, rows,
                    row2=[(3, 'Total Number'), (4, 'Total Cancelled')])
    ws.write_number(2, 3, sum(d['total'] for d in b.docs), book.f_bold)
    ws.write_number(2, 4, sum(d['cancelled'] for d in b.docs), book.f_bold)

    _write_check(book, b, period_label, generated_on)
    return book.close()


def _write_check(book, b, period_label, generated_on):
    ws = book.wb.add_worksheet('check')
    ws.set_column(0, 0, 44)
    ws.set_column(1, 5, 20)
    r = 0

    def line(*cells, fmt=None):
        nonlocal r
        for c, value in enumerate(cells):
            if value is None:
                continue
            if isinstance(value, (int, float)):
                ws.write_number(r, c, r2(value), fmt or book.f_money)
            else:
                ws.write(r, c, value, fmt)
        r += 1

    line('GSTR-1 check sheet (not read by the GST offline tool)', fmt=book.f_title)
    line('Company', b.company.name)
    line('GSTIN', b.company_gstin)
    line('Period', period_label)
    line('Generated', generated_on)
    r += 1

    # Totals ------------------------------------------------------------
    line('1. Totals in this return', fmt=book.f_bold)
    taxable = sum(v for k, v in b.totals.items() if k == 'taxable_taxable' or k == 'taxable_zero')
    line('Taxable value (taxable and zero-rated)', taxable)
    line('Nil rated value', b.totals.get('taxable_nil', 0.0))
    line('Exempt value', b.totals.get('taxable_exempt', 0.0))
    line('Non-GST value', b.totals.get('taxable_nongst', 0.0))
    r += 1

    line('2. Tax: this return compared with the books (posted invoice and till journal entries)', fmt=book.f_bold)
    line('Tax', 'This return', 'Books', 'Till sessions not closed', 'Difference', fmt=book.f_head)
    all_ok = True
    for comp, label in COMPONENT_LABELS:
        ret = b.totals.get(comp, 0.0)
        books = b.books.get(comp, 0.0)
        open_ = b._unposted.get(comp, 0.0)
        diff = ret - books - open_
        if abs(diff) >= 1.0:
            all_ok = False
        line(label, ret, books, open_, diff)
    if all_ok:
        line('OK: the return matches the books (difference under Rs 1 per tax).', fmt=book.f_ok)
    else:
        line('Check the difference: a till session that crosses the month end posts its tax in the month it closes; '
             'invoices dated in one month but posted in another also show here.', fmt=book.f_warn)
    r += 1

    def section(title, head, rows, empty_text):
        nonlocal r
        line(title, fmt=book.f_bold)
        if not rows:
            line(empty_text, fmt=book.f_ok)
            r += 1
            return
        line(*head, fmt=book.f_head)
        for row in rows:
            line(*row)
        r += 1

    hsn_rows = [(p.display_name if p else '(line without product)', raw or '(empty)', taxable)
                for p, raw, taxable in b.hsn_problem_summary()]
    section('3. Products with a missing or wrong HS Code (fix on the product, Inventory tab > HS Code)',
            ('Product', 'HS Code now', 'Taxable value'), hsn_rows,
            'None: every product sold has a valid HS Code.')

    no_tax = [(p.display_name, 'Reported as Nil rated', v) for p, v in b.no_tax_summary()]
    section('4. Products sold without any tax (reported as Nil rated)',
            ('Product', 'Treatment', 'Value'), no_tax, 'None.')

    section('5. Till sales to customers who have a GSTIN, not invoiced (reported as B2C)',
            ('Receipt No', 'Customer', 'GSTIN', 'Amount'), b.checks['pos_gstin'], 'None.')

    section('6. Place of supply does not match the tax charged',
            ('Document', 'Customer', 'Problem'), b.checks['pos_mismatch'], 'None.')

    section('7. Skipped document numbers (counted as cancelled in docs)',
            ('Series', 'From', 'To', 'Missing numbers'), b.checks['doc_gaps'], 'None.')

    section('8. Document numbers not allowed by GST rules',
            ('Number', 'Problem'), b.checks['doc_number'], 'None.')

    section('9. Confirmed sales orders in this month not yet invoiced (not in this return)',
            ('Order', 'Customer', 'Amount'), b.checks['so_not_invoiced'], 'None.')

    section('10. B2C summary rows below zero (refunds larger than sales)',
            ('Place of supply', 'Rate', 'Taxable value'), b.checks['negative_b2cs'], 'None.')

    section('11. Taxes not recognised as IGST / CGST / SGST / cess',
            ('Document', 'Product', 'Tax amount'), b.checks['unknown_tax'], 'None.')

    exports = [(row['number'], row['export_type'], 'Enter port code, shipping bill number and date in the offline tool')
               for row in b.exp.values()]
    section('12. Export invoices', ('Invoice', 'Export type', 'To do'), exports, 'None.')
