# -*- coding: utf-8 -*-
"""umaswadam: purchase tax clean-up + Round Off on vendor bills that already exist.

Run after umaswadam_purchase is installed, piping this file into odoo shell:

    odoo shell -d <db> --no-http < umaswadam_purchase_cleanup.py

Audit only (rolled back) unless CLEANUP_APPLY=1.

[A] Taxes, changed only when no order, bill or POS line uses them:
    A1  Reverse-charge (RC) GST children: "Included in Price" off. Under reverse
        charge the vendor charges no GST, so the price never contains it.
    A2  Purchase GST children (1/2/12/28 %): "Included in Price" on, like 5 % and
        18 %, because the store types purchase prices including GST. "Affect Base
        of Subsequent Taxes" stays off, so CGST is never charged on SGST.
    A3  The sale child "14% GST S" is the SGST half: renamed "14% SGST S".
[B] Unpaid vendor bills / refunds without Round Off get it: reset to draft, set
    Round Off, post again. Kept only if every tax line is unchanged and the
    total moves by 0.50 or less; otherwise rolled back and listed.
"""
import os
from collections import defaultdict

DB = env.cr.dbname  # noqa: F821
assert DB.startswith('umaswadam'), 'umaswadam databases only, not %s' % DB
APPLY = os.environ.get('CLEANUP_APPLY') == '1'
Tax = env['account.tax'].with_context(active_test=False)  # noqa: F821
company = env.company  # noqa: F821
print('DB %s | mode: %s' % (DB, 'APPLY' if APPLY else 'AUDIT ONLY (rollback)'))


def users_of(taxes):
    """Documents using any of these taxes (group or child)."""
    ids = (taxes | taxes.children_tax_ids | taxes.filtered(lambda t: t.amount_type == 'group').children_tax_ids).ids
    out = []
    pol = env['purchase.order.line'].search([('taxes_id', 'in', ids)])  # noqa: F821
    out += ['PO %s' % n for n in sorted(set(pol.order_id.mapped('name')))]
    aml = env['account.move.line'].search(['|', ('tax_ids', 'in', ids), ('tax_line_id', 'in', ids)])  # noqa: F821
    out += ['move %s' % n for n in sorted(set(aml.move_id.mapped(lambda m: m.name or '#%d' % m.id)))]
    if 'pos.order.line' in env:  # noqa: F821
        n = env['pos.order.line'].search_count([('tax_ids', 'in', ids)])  # noqa: F821
        if n:
            out.append('%d POS lines' % n)
    return out


def split_100(group):
    res = group.compute_all(100.0, company.currency_id, 1)
    pos = defaultdict(float)
    for t in res['taxes']:
        if t['amount'] > 0:
            pos['SGST' if 'SGST' in t['name'] or t['name'].startswith('14% GST') else 'CGST'] += t['amount']
    return res['total_excluded'], pos['SGST'], pos['CGST'], res['total_included']


# ------------------------------------------------------------------ [A] taxes
print('\n[A] Taxes')
groups = Tax.search([('amount_type', '=', 'group'), ('children_tax_ids', '!=', False)])
# SGST + CGST groups only (no IGST, no CESS): every child must be an SGST or a CGST.
gst = groups.filtered(lambda g: all(('SGST' in k.name or 'CGST' in k.name) for k in g.children_tax_ids))
rc_groups = gst.filtered(lambda g: ' RC' in (g.name or ''))
p_groups = gst.filtered(lambda g: g.type_tax_use == 'purchase' and ' RC' not in g.name)

for label, todo, value in [('A1 RC children -> excluded', rc_groups, 'tax_excluded'),
                           ('A2 purchase GST children -> included', p_groups, 'tax_included')]:
    want_incl = value == 'tax_included'
    for g in todo.sorted('id'):
        kids = g.children_tax_ids.filtered(lambda k: k.price_include != want_incl)
        if not kids:
            continue
        used = users_of(g)
        if used:
            print('  %s: #%d %s SKIPPED, in use: %s' % (label, g.id, g.name, ', '.join(used[:8])))
            continue
        kids.write({'price_include_override': value, 'include_base_amount': False})
        base, s, c, tot = split_100(g)
        print('  %s: #%d %-12s children %s | on 100: base %.2f SGST %.2f CGST %.2f total %.2f' % (
            label, g.id, g.name, ', '.join('#%d %s' % (k.id, k.name) for k in kids), base, s, c, tot))
        assert abs(s - c) < 0.005, (g.name, s, c)
        assert abs(tot - 100.0) < 0.005 if want_incl else abs(base - 100.0) < 0.005, (g.name, base, tot)

bad_name = Tax.search([('name', '=', '14% GST S'), ('amount_type', '=', 'percent')])
for t in bad_name:
    t.name = '14% SGST S'
    print('  A3 renamed #%d to %r (invoice label %r)' % (t.id, t.name, t.invoice_label))

# compounding check over every group, after the changes
for g in groups:
    kids = g.children_tax_ids.sorted(lambda t: (t.sequence, t.id))
    for i, k in enumerate(kids):
        assert not (k.include_base_amount and any(s.is_base_affected for s in kids[i + 1:])), \
            'compounding group %s' % g.name

# ------------------------------------------------- [B] Round Off on old bills
print('\n[B] Vendor bills without Round Off')
rounding = company.purchase_cash_rounding_id
assert rounding, 'install umaswadam_purchase first (company has no Round Off)'


class _Skip(Exception):
    pass


def tax_map(move):
    out = defaultdict(float)
    for l in move.line_ids.filtered('tax_line_id'):
        out[l.tax_line_id.name] += l.balance
    return {k: round(v, 2) for k, v in out.items()}


bills = env['account.move'].search([  # noqa: F821
    ('move_type', 'in', ['in_invoice', 'in_refund']), ('company_id', '=', company.id),
    ('invoice_cash_rounding_id', '=', False), ('state', 'in', ['draft', 'posted'])], order='id')
for m in bills:
    old_total, old_taxes, old_state = m.amount_total, tax_map(m), m.state
    if old_state == 'posted' and m.payment_state != 'not_paid':
        print('  %-10s %-6s total %10.2f  SKIPPED: %s' % (m.name, old_state, old_total, m.payment_state))
        continue
    try:
        with env.cr.savepoint():  # noqa: F821
            if old_state == 'posted':
                m.button_draft()
            m.invoice_cash_rounding_id = rounding
            if old_state == 'posted':
                m.action_post()
            env.flush_all()  # noqa: F821
            m.invalidate_recordset()
            new_taxes = tax_map(m)
            delta = m.amount_total - old_total
            line = m.line_ids.filtered(lambda l: l.display_type == 'rounding')
            if new_taxes != old_taxes:
                raise _Skip('taxes would change %s -> %s' % (old_taxes, new_taxes))
            if abs(delta) > 0.5 + 1e-6:
                raise _Skip('total would move %.2f' % delta)
        print('  %-10s %-6s total %10.2f -> %10.2f  Round Off %+.2f (%s)  taxes unchanged %s' % (
            m.name, m.state, old_total, m.amount_total, delta, line.account_id.code or '-', old_taxes))
    except _Skip as e:
        print('  %-10s %-6s total %10.2f  SKIPPED: %s' % (m.name, old_state, old_total, e))
    except Exception as e:
        print('  %-10s %-6s total %10.2f  ERROR: %s: %s' % (m.name, old_state, old_total, type(e).__name__, e))

# Orders and their bills side by side
print('\n[C] Orders and bills')
for o in env['purchase.order'].search([('company_id', '=', company.id)], order='id'):  # noqa: F821
    print('  %-8s %-6s round off %-9s total %10.2f | bills %s' % (
        o.name, o.state, o.cash_rounding_id.name or '-', o.amount_total,
        ', '.join('%s %s %.2f' % (b.name, b.state, b.amount_total) for b in o.invoice_ids) or '-'))

if APPLY:
    env.cr.commit()  # noqa: F821
    print('\nCOMMITTED')
else:
    env.cr.rollback()  # noqa: F821
    print('\nROLLED BACK (audit only). Set CLEANUP_APPLY=1 to write.')
