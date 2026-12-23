# -*- coding: utf-8 -*-
"""Collects one month of outward supplies and sorts them into GSTR-1 tables.

Plain Python (no Odoo model): the wizard builds one ``Gstr1Builder`` per
download, calls ``build()`` and hands the result to ``gstr1_xlsx.write``.

Every amount kept here is *signed*: sales positive, credit notes and till
refunds negative. Sheets that want positive note values take ``abs()``.
"""
import re
from collections import defaultdict
from datetime import datetime, time, timedelta

import pytz

# Odoo state code -> (GST state code, name as in the GST offline tool).
GST_STATES = {
    'JK': ('01', 'Jammu & Kashmir'),
    'HP': ('02', 'Himachal Pradesh'),
    'PB': ('03', 'Punjab'),
    'CH': ('04', 'Chandigarh'),
    'UK': ('05', 'Uttarakhand'),
    'UT': ('05', 'Uttarakhand'),
    'HR': ('06', 'Haryana'),
    'DL': ('07', 'Delhi'),
    'RJ': ('08', 'Rajasthan'),
    'UP': ('09', 'Uttar Pradesh'),
    'BR': ('10', 'Bihar'),
    'SK': ('11', 'Sikkim'),
    'AR': ('12', 'Arunachal Pradesh'),
    'NL': ('13', 'Nagaland'),
    'MN': ('14', 'Manipur'),
    'MZ': ('15', 'Mizoram'),
    'TR': ('16', 'Tripura'),
    'ML': ('17', 'Meghalaya'),
    'AS': ('18', 'Assam'),
    'WB': ('19', 'West Bengal'),
    'JH': ('20', 'Jharkhand'),
    'OR': ('21', 'Odisha'),
    'OD': ('21', 'Odisha'),
    'CG': ('22', 'Chhattisgarh'),
    'CT': ('22', 'Chhattisgarh'),
    'MP': ('23', 'Madhya Pradesh'),
    'GJ': ('24', 'Gujarat'),
    # Daman & Diu merged into code 26 from 2020.
    'DD': ('26', 'Dadra & Nagar Haveli & Daman & Diu'),
    'DN': ('26', 'Dadra & Nagar Haveli & Daman & Diu'),
    'MH': ('27', 'Maharashtra'),
    'KA': ('29', 'Karnataka'),
    'GA': ('30', 'Goa'),
    'LD': ('31', 'Lakshadweep'),
    'KL': ('32', 'Kerala'),
    'TN': ('33', 'Tamil Nadu'),
    'PY': ('34', 'Puducherry'),
    'AN': ('35', 'Andaman & Nicobar Islands'),
    'TS': ('36', 'Telangana'),
    'TG': ('36', 'Telangana'),
    'AP': ('37', 'Andhra Pradesh'),
    'LA': ('38', 'Ladakh'),
}
GST_CODE_NAMES = {code: name for code, name in GST_STATES.values()}
GST_CODE_NAMES['97'] = 'Other Territory'
FOREIGN_POS = '96-Foreign Country'

# Unit of measure name (lower case) -> GST unit quantity code.
UQC_BY_UOM = {
    'units': 'PCS-PIECES', 'unit': 'PCS-PIECES', 'nos': 'PCS-PIECES', 'no': 'PCS-PIECES',
    'pcs': 'PCS-PIECES', 'pc': 'PCS-PIECES', 'piece': 'PCS-PIECES', 'pieces': 'PCS-PIECES',
    'kg': 'KGS-KILOGRAMS', 'kgs': 'KGS-KILOGRAMS', 'kilogram': 'KGS-KILOGRAMS',
    'g': 'GMS-GRAMMES', 'gm': 'GMS-GRAMMES', 'gms': 'GMS-GRAMMES', 'gram': 'GMS-GRAMMES', 'grams': 'GMS-GRAMMES',
    'l': 'LTR-LITRES', 'ltr': 'LTR-LITRES', 'litre': 'LTR-LITRES', 'liter': 'LTR-LITRES', 'liters': 'LTR-LITRES',
    'ml': 'MLT-MILILITRE',
    'dozen': 'DOZ-DOZENS', 'dozens': 'DOZ-DOZENS', 'doz': 'DOZ-DOZENS',
    'box': 'BOX-BOX', 'boxes': 'BOX-BOX',
    'pack': 'PAC-PACKS', 'packs': 'PAC-PACKS', 'packet': 'PAC-PACKS', 'pkt': 'PAC-PACKS',
    'bottle': 'BTL-BOTTLES', 'bottles': 'BTL-BOTTLES', 'btl': 'BTL-BOTTLES',
    'bag': 'BAG-BAGS', 'bags': 'BAG-BAGS',
    'm': 'MTR-METERS', 'meter': 'MTR-METERS', 'metre': 'MTR-METERS',
}

GSTIN_RE = re.compile(r'^[0-9]{2}[A-Z0-9]{13}$')
DOC_NO_RE = re.compile(r'^[A-Za-z0-9/-]{1,16}$')
B2CL_LIMIT = 100000.0

TAXABLE, NIL, EXEMPT, NONGST, ZERO = 'taxable', 'nil', 'exempt', 'nongst', 'zero'
COMPONENTS = ('igst', 'cgst', 'sgst', 'cess')

NATURE_INVOICE = 'Invoices for outward supply'
NATURE_CREDIT = 'Credit Note'
NATURE_DEBIT = 'Debit Note'

EXEMP_ROWS = [
    ((True, True), 'Inter-State supplies to registered persons'),
    ((False, True), 'Intra-State supplies to registered persons'),
    ((True, False), 'Inter-State supplies to unregistered persons'),
    ((False, False), 'Intra-State supplies to unregistered persons'),
]


def r2(value):
    """Round to paise; never return -0.0."""
    return round(value or 0.0, 2) + 0.0


def gst_date(value):
    return value.strftime('%d-%b-%Y') if value else ''


def receipt_number(pos_reference):
    """The number printed on the till receipt: 'Order 00025-004-0010' -> '00025-004-0010'.

    Same rule as qwik_pos_receipt: drop a leading word before the first digit.
    """
    ref = (pos_reference or '').strip()
    return re.sub(r'^\D*\s(?=\d)', '', ref) or ref


class Gstr1Builder:

    def __init__(self, env, company, date_from, date_to, hsn_min_digits=4, tz_name=None):
        self.env = env
        self.company = company
        self.date_from = date_from
        self.date_to = date_to
        self.hsn_min_digits = int(hsn_min_digits or 4)
        tz = pytz.timezone(tz_name or 'Asia/Kolkata')
        self.tz = tz
        self.start_utc = tz.localize(datetime.combine(date_from, time.min)).astimezone(pytz.utc).replace(tzinfo=None)
        self.end_utc = tz.localize(datetime.combine(date_to + timedelta(days=1), time.min)).astimezone(pytz.utc).replace(tzinfo=None)
        self.company_gstin = (company.vat or '').strip().upper()
        self.company_pos_code = self._state_code(company.state_id) or self.company_gstin[:2]
        self.currency = company.currency_id

        self._profiles = {}
        self._components = {}
        self._tag_cache = {}

        # Outputs.
        self.b2b = {}            # (number, rate) -> row
        self.b2cl = {}
        self.exp = {}
        self.cdnr = {}
        self.cdnur = {}
        self.b2cs = defaultdict(lambda: {'taxable': 0.0, 'cess': 0.0})   # (pos label, rate)
        self.exemp = defaultdict(lambda: {NIL: 0.0, EXEMPT: 0.0, NONGST: 0.0})  # (inter, registered)
        self.hsn = {'b2b': {}, 'b2c': {}}
        self.docs = []
        self.totals = defaultdict(float)        # whole return, signed
        self.checks = defaultdict(list)

    # ------------------------------------------------------------------
    # Small helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _state_code(state):
        if not state or (state.country_id and state.country_id.code != 'IN'):
            return ''
        return GST_STATES.get((state.code or '').upper(), ('', ''))[0]

    @staticmethod
    def pos_label(code):
        if not code:
            return ''
        if code == '96':
            return FOREIGN_POS
        return '%s-%s' % (code, GST_CODE_NAMES.get(code, ''))

    @staticmethod
    def gstin_of(partner):
        vat = (partner.vat or '').strip().upper().replace(' ', '')
        if partner.country_id and partner.country_id.code != 'IN':
            return ''
        return vat if GSTIN_RE.match(vat) else ''

    def _hsn_of(self, product):
        raw = (product.hs_code or '').strip()
        code = re.sub(r'[\s.]', '', raw)
        ok = code.isdigit() and len(code) in (4, 6, 8) and len(code) >= self.hsn_min_digits
        return code, ok, raw

    @staticmethod
    def _uqc_of(product):
        if product.type == 'service':
            return 'NA'
        name = (product.uom_id.name or '').strip().lower()
        return UQC_BY_UOM.get(name, 'OTH-OTHERS')

    @staticmethod
    def _tag_names(repartition_lines, repartition_type):
        lines = repartition_lines.filtered(
            lambda l: l.repartition_type == repartition_type and l.document_type == 'invoice')
        return {(t.name or '').strip().upper() for t in lines.tag_ids}

    @staticmethod
    def _comp_from_tags(tags):
        for key, value in (('IGST', 'igst'), ('CGST', 'cgst'), ('SGST', 'sgst'), ('UTGST', 'sgst'), ('CESS', 'cess')):
            if any(t == key or t.startswith(key + ' ') for t in tags):
                return value
        return None

    @staticmethod
    def _comp_from_name(name):
        name = (name or '').upper()
        if 'IGST' in name:
            return 'igst'
        if 'CGST' in name:
            return 'cgst'
        if 'SGST' in name or 'UTGST' in name:
            return 'sgst'
        if 'CESS' in name:
            return 'cess'
        return None

    def _component(self, tax_id):
        """'igst' / 'cgst' / 'sgst' / 'cess' / None for one leaf tax (rate purposes)."""
        if tax_id in self._components:
            return self._components[tax_id]
        tax = self.env['account.tax'].browse(tax_id)
        comp = self._comp_from_tags(self._tag_names(tax.repartition_line_ids, 'tax')) or self._comp_from_name(tax.name)
        self._components[tax_id] = comp
        return comp

    def _tag_name(self, tag_id):
        if tag_id not in self._tag_cache:
            self._tag_cache[tag_id] = (self.env['account.account.tag'].browse(tag_id).name or '').strip().upper()
        return self._tag_cache[tag_id]

    def _entry_component(self, tax_id, tag_ids):
        """Component of one tax amount (one repartition line), by its own tags.

        Export / SEZ "with payment" taxes post +IGST (tagged IGST) and an
        untagged -IGST offset: the offset is not GST, so it returns 'offset'.
        A tax whose lines carry no tags at all falls back to its name.
        """
        tags = [self._tag_name(t) for t in tag_ids or []]
        comp = self._comp_from_tags(tags)
        if comp:
            return comp
        if tags:
            return None
        tax = self.env['account.tax'].browse(tax_id)
        if self._tag_names(tax.repartition_line_ids, 'tax'):
            return 'offset'
        return self._comp_from_name(tax.name)

    def _profile(self, tax):
        """Rate and supply kind of one tax as set on a line (group or plain)."""
        if tax.id in self._profiles:
            return self._profiles[tax.id]
        leaves = tax.flatten_taxes_hierarchy() or tax
        rate = 0.0
        comps = set()
        for leaf in leaves:
            comp = self._component(leaf.id)
            if comp:
                comps.add(comp)
            if comp in ('igst', 'cgst', 'sgst') and leaf.amount_type in ('percent', 'division'):
                rate += leaf.amount
        special = None
        reverse_charge = False
        for t in (tax | leaves):
            base_tags = self._tag_names(t.repartition_line_ids, 'base')
            all_tags = base_tags | self._tag_names(t.repartition_line_ids, 'tax')
            if any('(RC)' in tag for tag in all_tags):
                reverse_charge = True
            if 'EXEMPT' in base_tags:
                special = EXEMPT
            elif 'NIL-RATED' in base_tags or 'NIL RATED' in base_tags:
                special = NIL
            elif 'NON GST SUPPLIES' in base_tags or 'NON-GST SUPPLIES' in base_tags:
                special = NONGST
            elif 'ZERO-RATED' in base_tags or 'ZERO RATED' in base_tags:
                special = ZERO
        name = (tax.name or '').upper()
        if special is None and not rate:
            if 'EXEMPT' in name:
                special = EXEMPT
            elif 'NGST' in name or 'NON GST' in name or 'NON-GST' in name:
                special = NONGST
            elif not comps or 'NIL' in name:
                special = NIL
        if re.search(r'\bRC\b', name):
            reverse_charge = True
        profile = {
            'rate': round(rate, 3),
            'comps': comps,
            'special': special,
            'reverse_charge': reverse_charge,
            'sez_exp': '(SZ/EX' in name or ' SEZ' in name or 'EXPORT' in name,
            'lut': 'LUT' in name,
        }
        self._profiles[tax.id] = profile
        return profile

    def _split(self, taxes, price_unit, qty, product, partner, currency, taxable, total_incl, is_refund):
        """Tax per GST component for one line, scaled to the stored line totals.

        ``taxable`` / ``total_incl`` are the line's own stored figures (same
        sign and currency as the result): the split only decides how the
        stored tax divides into IGST / CGST / SGST / cess.
        """
        profiles = [self._profile(t) for t in taxes]
        rate = round(sum(p['rate'] for p in profiles), 3)
        amounts = dict.fromkeys(COMPONENTS, 0.0)
        unknown = 0.0
        if taxes:
            res = taxes.compute_all(price_unit, currency=currency, quantity=qty, product=product,
                                    partner=partner, is_refund=is_refund)
            offset = 0.0
            for t in res['taxes']:
                comp = self._entry_component(t['id'], t.get('tag_ids'))
                if comp == 'offset':
                    offset += t['amount']
                elif comp:
                    amounts[comp] += t['amount']
                else:
                    unknown += t['amount']
            calc = sum(amounts.values()) + unknown + offset
            stored = total_incl - taxable
            if calc and abs(stored - calc) > 0.005:
                factor = stored / calc
                amounts = {k: v * factor for k, v in amounts.items()}
                unknown *= factor
        specials = {p['special'] for p in profiles if p['special']}
        if not taxes:
            supply = NIL
        elif rate > 0 or any(abs(v) > 0.0001 for v in amounts.values()):
            supply = TAXABLE
        elif ZERO in specials:
            supply = ZERO
        elif EXEMPT in specials:
            supply = EXEMPT
        elif NONGST in specials:
            supply = NONGST
        else:
            supply = NIL
        return {
            'supply': supply,
            'rate': rate,
            'taxable': taxable,
            **amounts,
            'unknown_tax': unknown,
            'no_tax': not taxes,
            'reverse_charge': any(p['reverse_charge'] for p in profiles),
            'sez_exp': any(p['sez_exp'] for p in profiles),
            'lut': any(p['lut'] for p in profiles),
        }

    # ------------------------------------------------------------------
    # Build
    # ------------------------------------------------------------------
    def build(self):
        self._collect_pos()
        self._collect_invoices()
        self._collect_docs()
        self._collect_open_orders()
        self._reconcile()
        return self

    # ---------------------------- till sales ---------------------------
    def _period_pos_orders(self):
        return self.env['pos.order'].search([
            ('company_id', '=', self.company.id),
            ('date_order', '>=', self.start_utc),
            ('date_order', '<', self.end_utc),
            ('state', 'in', ('paid', 'done', 'invoiced', 'cancel')),
        ], order='date_order, id')

    def _collect_pos(self):
        self._pos_orders = self._period_pos_orders()
        self._unposted = defaultdict(float)
        for order in self._pos_orders:
            if order.state == 'cancel' or order.account_move:
                # Invoiced orders are reported from their invoice.
                continue
            partner = order.partner_id.commercial_partner_id
            number = receipt_number(order.pos_reference) or order.name
            if partner and self.gstin_of(partner):
                self.checks['pos_gstin'].append((number, partner.display_name, self.gstin_of(partner), order.amount_total))
            lines = []
            for line in order.lines:
                product = line.product_id
                if product.type == 'combo' and not line.price_subtotal_incl:
                    continue  # the combo's own items carry the price
                price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
                vals = self._split(line.tax_ids_after_fiscal_position, price, line.qty, product, order.partner_id,
                                   order.currency_id, line.price_subtotal, line.price_subtotal_incl,
                                   is_refund=line.qty < 0)
                vals.update(product=product, qty=line.qty, label=number)
                lines.append(vals)
            has_igst = any(abs(l['igst']) > 0.0001 or (l['supply'] == ZERO) for l in lines)
            if has_igst:
                pos_code = self._state_code(partner.state_id) or (self.gstin_of(partner)[:2] if partner else '')
                if not pos_code or pos_code == self.company_pos_code:
                    self.checks['pos_mismatch'].append((number, partner.display_name or '', 'IGST charged on a till sale with no other-state address'))
                    pos_code = pos_code or self.company_pos_code
            else:
                pos_code = self.company_pos_code
            doc = {
                'kind': 'pos', 'number': number, 'date': order.date_order, 'registered': False,
                'foreign': False, 'inter': has_igst, 'pos_code': pos_code, 'note': None,
                'value': order.amount_total, 'b2cl_value': 0.0, 'partner': partner, 'gstin': '',
            }
            for vals in lines:
                self._route(doc, vals)
            if order.session_id.state != 'closed':
                for vals in lines:
                    for comp in COMPONENTS:
                        self._unposted[comp] += vals[comp]

    # ------------------------------ invoices ---------------------------
    def _collect_invoices(self):
        Move = self.env['account.move']
        moves = Move.search([
            ('company_id', '=', self.company.id),
            ('move_type', 'in', ('out_invoice', 'out_refund')),
            ('state', '=', 'posted'),
            ('invoice_date', '>=', self.date_from),
            ('invoice_date', '<=', self.date_to),
        ], order='invoice_date, name, id')
        has_debit = 'debit_origin_id' in Move._fields
        for move in moves:
            partner = move.commercial_partner_id
            gstin = self.gstin_of(partner)
            foreign = bool(partner.country_id and partner.country_id.code != 'IN')
            is_refund = move.move_type == 'out_refund'
            debit_origin = move.debit_origin_id if has_debit else Move
            note = 'C' if is_refund else ('D' if debit_origin else None)
            sign = -1.0 if is_refund else 1.0
            value = abs(move.amount_total_signed)
            origin = move.reversed_entry_id if is_refund else debit_origin
            b2cl_value = abs(origin.amount_total_signed) if origin else value
            if move.currency_id == self.currency or not move.amount_total:
                factor = sign
            else:
                factor = sign * abs(move.amount_total_signed) / abs(move.amount_total)
            if not DOC_NO_RE.match(move.name or ''):
                self.checks['doc_number'].append((move.name, 'More than 16 characters, or characters other than letters, digits, - and /'))

            lines = []
            for line in move.invoice_line_ids.filtered(lambda l: l.display_type == 'product'):
                product = line.product_id
                price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
                vals = self._split(line.tax_ids, price, line.quantity, product, partner, move.currency_id,
                                   line.price_subtotal, line.price_total, is_refund=is_refund)
                for key in ('taxable',) + COMPONENTS + ('unknown_tax',):
                    vals[key] = vals[key] * factor
                qty = line.quantity
                if product and line.product_uom_id and product.uom_id and line.product_uom_id != product.uom_id:
                    qty = line.product_uom_id._compute_quantity(qty, product.uom_id, raise_if_failure=False)
                vals.update(product=product, qty=qty * sign, label=move.name)
                lines.append(vals)

            if foreign:
                pos_code = '96'
                inter = True
            else:
                ship = move.partner_shipping_id if 'partner_shipping_id' in move._fields and move.partner_shipping_id else partner
                pos_code = self._state_code(ship.state_id) or self._state_code(partner.state_id) or gstin[:2]
                has_igst = any(abs(l['igst']) > 0.0001 for l in lines)
                has_split = any(abs(l['cgst']) > 0.0001 or abs(l['sgst']) > 0.0001 for l in lines)
                zero = any(l['supply'] == ZERO for l in lines)
                if has_igst or zero or (gstin and any(l['sez_exp'] for l in lines)):
                    # Supplies to an SEZ are inter-state (IGST Act s.7(5)(b)).
                    inter = True
                elif has_split:
                    inter = False
                else:
                    inter = bool(pos_code) and pos_code != self.company_pos_code
                if not pos_code:
                    pos_code = self.company_pos_code
                if has_igst and pos_code == self.company_pos_code and not any(l['sez_exp'] for l in lines):
                    self.checks['pos_mismatch'].append((move.name, partner.display_name, 'IGST charged, but the place of supply is the own state'))
                if has_split and pos_code != self.company_pos_code:
                    self.checks['pos_mismatch'].append((move.name, partner.display_name, 'CGST/SGST charged, but the customer is in another state (%s)' % self.pos_label(pos_code)))
            doc = {
                'kind': 'inv', 'number': move.name, 'date': move.invoice_date, 'registered': bool(gstin),
                'foreign': foreign, 'inter': inter, 'pos_code': pos_code, 'note': note,
                'value': value, 'b2cl_value': b2cl_value, 'partner': partner, 'gstin': gstin,
            }
            for vals in lines:
                self._route(doc, vals)

    # ------------------------------ routing ----------------------------
    def _route(self, doc, lv):
        for comp in COMPONENTS:
            self.totals[comp] += lv[comp]
        self.totals['taxable_' + lv['supply']] += lv['taxable']
        if abs(lv['unknown_tax']) > 0.005:
            self.checks['unknown_tax'].append((lv['label'], lv['product'].display_name, lv['unknown_tax']))
        if lv['no_tax'] and lv['product']:
            self.checks['no_tax'].append((lv['product'], lv['taxable']))

        self._add_hsn('b2b' if doc['registered'] else 'b2c', lv)

        supply = lv['supply']
        domestic_zero = supply == ZERO and not doc['foreign'] and not (doc['registered'] and lv['sez_exp'])
        if supply in (NIL, EXEMPT, NONGST) or domestic_zero:
            key = (bool(doc['inter']), bool(doc['registered']))
            self.exemp[key][NIL if supply == ZERO else supply] += lv['taxable']
            return

        rate = lv['rate']
        if doc['foreign']:
            if doc['note']:
                ur_type = 'EXPWP' if abs(lv['igst']) > 0.0001 else 'EXPWOP'
                self._add_doc_row(self.cdnur, doc, lv, ur_type=ur_type)
            else:
                export_type = 'WPAY' if abs(lv['igst']) > 0.0001 else 'WOPAY'
                self._add_doc_row(self.exp, doc, lv, export_type=export_type)
            return
        if doc['registered']:
            if lv['sez_exp']:
                supply_type = 'SEZ supplies with payment' if abs(lv['igst']) > 0.0001 else 'SEZ supplies without payment'
            else:
                supply_type = 'Regular B2B'
            target = self.cdnr if doc['note'] else self.b2b
            self._add_doc_row(target, doc, lv, supply_type=supply_type)
            return
        if doc['kind'] == 'inv' and doc['inter'] and doc['b2cl_value'] > B2CL_LIMIT:
            if doc['note']:
                self._add_doc_row(self.cdnur, doc, lv, ur_type='B2CL')
            else:
                self._add_doc_row(self.b2cl, doc, lv)
            return
        row = self.b2cs[(self.pos_label(doc['pos_code']), rate)]
        row['taxable'] += lv['taxable']
        row['cess'] += lv['cess']

    def _add_doc_row(self, target, doc, lv, **extra):
        key = (doc['number'], lv['rate'], extra.get('supply_type') or extra.get('ur_type') or extra.get('export_type'))
        row = target.get(key)
        if row is None:
            row = target[key] = dict(doc, rate=lv['rate'], taxable=0.0, cess=0.0, igst=0.0,
                                     reverse_charge=False, **extra)
        row['taxable'] += lv['taxable']
        row['cess'] += lv['cess']
        row['igst'] += lv['igst']
        row['reverse_charge'] = row['reverse_charge'] or lv['reverse_charge']

    def _add_hsn(self, bucket, lv):
        product = lv['product']
        if not product:
            code, ok, raw, uqc, name = '', False, '', 'OTH-OTHERS', '(line without product)'
        else:
            code, ok, raw = self._hsn_of(product)
            uqc = self._uqc_of(product)
            name = product.display_name
        if not ok:
            self.checks['hsn_bad'].append((product, raw, lv['taxable']))
            key = ('', uqc, lv['rate'], name)
        else:
            key = (code, uqc, lv['rate'])
        row = self.hsn[bucket].get(key)
        if row is None:
            row = self.hsn[bucket][key] = {
                'hsn': code if ok else '', 'uqc': uqc, 'rate': lv['rate'], 'qty': 0.0, 'taxable': 0.0,
                'igst': 0.0, 'cgst': 0.0, 'sgst': 0.0, 'cess': 0.0, 'names': {},
                'missing': not ok,
            }
        if uqc != 'NA':
            row['qty'] += lv['qty']
        row['taxable'] += lv['taxable']
        for comp in COMPONENTS:
            row[comp] += lv[comp]
        row['names'][name] = row['names'].get(name, 0.0) + abs(lv['taxable'])

    # ------------------------------ Table 13 ---------------------------
    def _collect_docs(self):
        # Till receipts: one series per session (the receipt number restarts).
        by_session = defaultdict(list)
        for order in self._pos_orders:
            number = receipt_number(order.pos_reference)
            parts = number.split('-')
            seq = int(parts[-1]) if parts and parts[-1].isdigit() else None
            by_session[order.session_id].append((seq, number, order.state))
            if not DOC_NO_RE.match(number or ''):
                self.checks['doc_number'].append((number, 'Till receipt number: more than 16 characters, or characters other than letters, digits, - and /'))
        for session in sorted(by_session, key=lambda s: (s.start_at or datetime.min, s.id)):
            items = by_session[session]
            numbered = sorted((i for i in items if i[0] is not None), key=lambda i: (i[0], i[1]))
            if numbered:
                first, last = numbered[0], numbered[-1]
                seqs = {i[0] for i in numbered}
                skipped = (last[0] - first[0] + 1) - len(seqs)
                missing = [n for n in range(first[0], last[0] + 1) if n not in seqs]
            else:
                first = last = (None, items[0][1], None)
                skipped, missing = 0, []
            cancelled = sum(1 for i in items if i[2] == 'cancel')
            if missing:
                self.checks['doc_gaps'].append((session.name, first[1], last[1], ', '.join('%04d' % n for n in missing)))
            self.docs.append({
                'nature': NATURE_INVOICE, 'from': first[1], 'to': last[1],
                'total': len(items) + skipped, 'cancelled': cancelled + skipped,
                'source': 'Till session %s' % session.name,
            })

        # Invoices, credit notes, debit notes: one series per journal and prefix.
        Move = self.env['account.move']
        moves = Move.search([
            ('company_id', '=', self.company.id),
            ('move_type', 'in', ('out_invoice', 'out_refund')),
            ('state', 'in', ('posted', 'cancel')),
            ('invoice_date', '>=', self.date_from),
            ('invoice_date', '<=', self.date_to),
            ('name', 'not in', ('/', False)),
        ], order='name')
        has_debit = 'debit_origin_id' in Move._fields
        series = defaultdict(lambda: Move)
        for move in moves:
            series[(move.journal_id.id, move.sequence_prefix or '')] |= move
        for (_journal, prefix), group in sorted(series.items(), key=lambda kv: kv[0][1]):
            if all(m.move_type == 'out_refund' for m in group):
                nature = NATURE_CREDIT
            elif has_debit and all(m.debit_origin_id for m in group):
                nature = NATURE_DEBIT
            else:
                nature = NATURE_INVOICE
            ordered = group.sorted(lambda m: (m.sequence_number, m.id))
            numbers = {m.sequence_number for m in ordered}
            span = ordered[-1].sequence_number - ordered[0].sequence_number + 1
            skipped = max(span - len(numbers), 0)
            missing = [n for n in range(ordered[0].sequence_number, ordered[-1].sequence_number + 1) if n not in numbers]
            if missing:
                self.checks['doc_gaps'].append((prefix or ordered[0].journal_id.name, ordered[0].name, ordered[-1].name,
                                                ', '.join(str(n) for n in missing[:50])))
            cancelled = sum(1 for m in group if m.state == 'cancel')
            self.docs.append({
                'nature': nature, 'from': ordered[0].name, 'to': ordered[-1].name,
                'total': len(group) + skipped, 'cancelled': cancelled + skipped,
                'source': ordered[0].journal_id.name,
            })

    # ------------------------- not yet invoiced ------------------------
    def _collect_open_orders(self):
        if 'sale.order' not in self.env:
            return
        orders = self.env['sale.order'].search([
            ('company_id', '=', self.company.id),
            ('state', '=', 'sale'),
            ('date_order', '>=', self.start_utc),
            ('date_order', '<', self.end_utc),
            ('invoice_status', '=', 'to invoice'),
        ], order='date_order')
        for so in orders:
            self.checks['so_not_invoiced'].append((so.name, so.partner_id.display_name, so.amount_total))

    # ---------------------------- reconcile ----------------------------
    def _reconcile(self):
        # Till sessions post to the POS journal, which is often a 'general'
        # journal, not a 'sale' one: take both.
        journals = self.env['account.journal'].search([('company_id', '=', self.company.id), ('type', '=', 'sale')])
        journals |= self.env['pos.config'].with_context(active_test=False).search(
            [('company_id', '=', self.company.id)]).journal_id
        lines = self.env['account.move.line'].search([
            ('company_id', '=', self.company.id),
            ('parent_state', '=', 'posted'),
            ('journal_id', 'in', journals.ids),
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
            ('tax_line_id', '!=', False),
        ])
        books = defaultdict(float)
        for line in lines:
            comp = self._entry_component(line.tax_line_id.id, line.tax_tag_ids.ids)
            if comp in COMPONENTS:
                books[comp] += -line.balance
        self.books = books

    # ---------------------------- summaries ----------------------------
    def hsn_rows(self, bucket):
        rows = []
        for row in self.hsn[bucket].values():
            if all(abs(row[k]) < 0.005 for k in ('taxable', 'igst', 'cgst', 'sgst', 'cess', 'qty')):
                continue
            names = sorted(row['names'], key=lambda n: -row['names'][n])
            if row['missing']:
                description = 'HSN MISSING: %s' % names[0]
            elif len(names) == 1:
                description = names[0]
            else:
                description = '%s & %d more' % (names[0], len(names) - 1)
            total = row['taxable'] + row['igst'] + row['cgst'] + row['sgst'] + row['cess']
            rows.append(dict(row, description=description[:60], total=total))
        rows.sort(key=lambda r: (r['missing'], r['hsn'], r['rate'], r['uqc']))
        return rows

    def b2cs_rows(self):
        rows = []
        for (pos, rate), vals in sorted(self.b2cs.items()):
            if abs(vals['taxable']) < 0.005 and abs(vals['cess']) < 0.005:
                continue
            rows.append({'type': 'OE', 'pos': pos, 'rate': rate, 'taxable': vals['taxable'], 'cess': vals['cess']})
            if vals['taxable'] < 0:
                self.checks['negative_b2cs'].append((pos, rate, vals['taxable']))
        return rows

    def exemp_rows(self):
        return [(label, self.exemp[key][NIL], self.exemp[key][EXEMPT], self.exemp[key][NONGST])
                for key, label in EXEMP_ROWS]

    def no_tax_summary(self):
        summary = defaultdict(float)
        for product, taxable in self.checks['no_tax']:
            summary[product] += taxable
        return sorted(summary.items(), key=lambda kv: -abs(kv[1]))

    def hsn_problem_summary(self):
        summary = {}
        for product, raw, taxable in self.checks['hsn_bad']:
            key = product.id if product else 0
            if key not in summary:
                summary[key] = [product, raw, 0.0]
            summary[key][2] += taxable
        return sorted(summary.values(), key=lambda v: -abs(v[2]))
