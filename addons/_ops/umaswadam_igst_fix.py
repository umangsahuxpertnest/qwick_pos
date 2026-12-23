# -*- coding: utf-8 -*-
"""umaswadam: make IGST work and remove a doubled GST from products.

Run through `odoo-bin shell`. Dry run unless IGST_FIX_APPLY=1 (then commits).

[A] IGST, 0 % IGST, Exempt, Nil Rated and Non GST taxes were saved as *group*
    taxes with no children, so they computed 0 tax. Their accounts and tags
    are already the chart's. They become plain percent taxes:
      - reverse charge and SEZ/export: tax excluded (chart default);
      - others: tax included exactly when the GST they replace (Inter State
        fiscal position) is included, so a price never moves when IGST
        replaces GST (Odoo keeps the typed price when mapping from a group).
    A tax already used on any document is skipped.
[B] Inter State fiscal position gets every Indian state except the company's.
    Before, "Intra State" (no state) out-ranked it for every Indian party, so
    IGST never applied. After: other-state parties get IGST; Gujarat parties
    and parties with no state keep SGST + CGST.
[C] Products created with a GST rate that hn_utility then also gave the
    store's default GST (two GST rates): the default is removed. Skipped when
    the product was already sold or bought.
"""
import os

from odoo import Command

APPLY = os.environ.get('IGST_FIX_APPLY') == '1'
env.cr.rollback()  # noqa: F821
assert env.cr.dbname.startswith('umaswadam'), env.cr.dbname  # noqa: F821
env = env(context=dict(env.context, active_test=False, tracking_disable=True))  # noqa: F821
company = env.company
Tax = env['account.tax']
print('DB', env.cr.dbname, '| company', company.name, company.state_id.code, '| APPLY' if APPLY else '| DRY RUN')


def usage(taxes):
    counts = {
        'po': env['purchase.order.line'].search_count([('taxes_id', 'in', taxes.ids)]),
        'aml': env['account.move.line'].search_count(['|', ('tax_ids', 'in', taxes.ids), ('tax_line_id', 'in', taxes.ids)]),
        'pos': env['pos.order.line'].search_count([('tax_ids', 'in', taxes.ids)]),
    }
    if 'sale.order.line' in env:
        counts['so'] = env['sale.order.line'].search_count([('tax_id', 'in', taxes.ids)])
    return {k: v for k, v in counts.items() if v}


def xid(rec):
    return rec.get_external_id().get(rec.id, '')


# ---------------------------------------------------------------- [A]
inter = env.ref('account.%d_fiscal_position_in_inter_state' % company.id)
intra = env.ref('account.%d_fiscal_position_in_intra_state' % company.id)
source_of = {m.tax_dest_id: m.tax_src_id for m in inter.tax_ids}
ZERO_GROUPS = ('IGST', 'Exempt', 'Nil Rated', 'Non GST Supplies')
targets = Tax.search([('company_id', '=', company.id), ('amount_type', '=', 'group'),
                      ('children_tax_ids', '=', False)]).filtered(lambda t: t.tax_group_id.name in ZERO_GROUPS)
print('\n[A] %d empty group taxes to convert' % len(targets))
for tax in targets.sorted(lambda t: (t.type_tax_use, t.tax_group_id.name, t.amount, t.id)):
    used = usage(tax)
    if used:
        print('  SKIP #%d %s: used %s' % (tax.id, tax.name, used))
        continue
    vals = {'amount_type': 'percent'}
    if 'RC' in tax.name or 'SZ/EX' in tax.name:
        vals['price_include_override'] = 'tax_excluded'
        why = 'reverse charge / SEZ-export'
    elif tax.amount:
        src = source_of.get(tax)
        assert src, 'no Inter State source for %s' % tax.name
        kids = src.flatten_taxes_hierarchy()
        included = all(kids.mapped('price_include'))
        assert included == any(kids.mapped('price_include')), 'mixed inclusion in %s' % src.name
        vals['price_include_override'] = 'tax_included' if included else 'tax_excluded'
        why = 'like %s (%s)' % (src.name, 'included' if included else 'excluded')
    else:
        why = '0 %, inclusion irrelevant'
    print('  #%-3d %-24s %-8s %5s%% -> %s  [%s] %s' % (
        tax.id, tax.name, tax.type_tax_use, tax.amount, vals, why, xid(tax)))
    tax.write(vals)
    assert tax.amount_type == 'percent'

left = Tax.search([('amount_type', '=', 'group'), ('children_tax_ids', '=', False)])
print('  still empty groups (not touched):', [(t.id, t.name) for t in left])

# ---------------------------------------------------------------- [B]
print('\n[B] fiscal positions')
assert company.state_id and company.country_id.code == 'IN', 'company state/country missing'
assert intra.auto_apply and not intra.state_ids, 'Intra State changed since the audit: %s' % intra.state_ids.mapped('code')
others = env['res.country.state'].search([('country_id', '=', company.country_id.id), ('id', '!=', company.state_id.id)])
print('  Inter State #%d states before: %s' % (inter.id, inter.state_ids.mapped('code')))
if set(inter.state_ids.ids) != set(others.ids):
    inter.write({'state_ids': [Command.set(others.ids)]})
print('  Inter State states after: %d (%s ... ), %s excluded' % (
    len(inter.state_ids), ','.join(sorted(inter.state_ids.mapped('code'))[:6]), company.state_id.code))

# ---------------------------------------------------------------- [C]
print('\n[C] products with two GST rates')
defaults = {'taxes_id': company.account_sale_tax_id, 'supplier_taxes_id': company.account_purchase_tax_id}
GST_GROUPS = ('GST', 'IGST')
for product in env['product.template'].search(['|', ('taxes_id', '!=', False), ('supplier_taxes_id', '!=', False)]):
    for fname, default in defaults.items():
        gst = product[fname].filtered(lambda t: t.company_id == company and t.tax_group_id.name in GST_GROUPS)
        if len(gst) < 2 or default not in gst:
            continue
        variants = product.product_variant_ids
        lines = {
            'pos': env['pos.order.line'].search_count([('product_id', 'in', variants.ids)]),
            'po': env['purchase.order.line'].search_count([('product_id', 'in', variants.ids)]),
            'aml': env['account.move.line'].search_count([('product_id', 'in', variants.ids)]),
            'so': env['sale.order.line'].search_count([('product_id', 'in', variants.ids)]) if 'sale.order.line' in env else 0,
        }
        if any(lines.values()):
            print('  SKIP #%d %r %s %s: product has lines %s' % (product.id, product.name, fname, gst.mapped('name'), lines))
            continue
        print('  #%d %r %s: %s -> remove default %s (created %s by %s)' % (
            product.id, product.name, fname, gst.mapped('name'), default.name, product.create_date, product.create_uid.name))
        product.with_context(tracking_disable=False).write({fname: [Command.unlink(default.id)]})

# ---------------------------------------------------------------- verify (no records saved)
print('\n[verify] fiscal position picked for a party (unsaved records)')
State = env['res.country.state']
IN = company.country_id
for label, vals in (('Gujarat', {'country_id': IN.id, 'state_id': company.state_id.id}),
                    ('Maharashtra', {'country_id': IN.id, 'state_id': State.search([('code', '=', 'MH'), ('country_id', '=', IN.id)]).id}),
                    ('India, no state', {'country_id': IN.id}),
                    ('no country', {}),
                    ('USA', {'country_id': env.ref('base.us').id})):
    fpos = env['account.fiscal.position']._get_fiscal_position(env['res.partner'].new(dict(vals, name=label)))
    print('  %-16s -> %s' % (label, fpos.name or '(none)'))

print('\n[verify] price 105 / 100 through each converted tax')
cur = company.currency_id
for tax in targets.filtered(lambda t: t.amount_type == 'percent' and t.amount).sorted(lambda t: (t.type_tax_use, t.amount, t.id)):
    res = tax.compute_all(105.0 if tax.price_include else 100.0, cur, 1.0)
    print('  #%-3d %-24s incl=%-5s base %8.2f tax %s total %8.2f' % (
        tax.id, tax.name, tax.price_include, res['total_excluded'],
        [(t['name'], round(t['amount'], 2), t['account_id'] and env['account.account'].browse(t['account_id']).code) for t in res['taxes']],
        res['total_included']))
print('\n[verify] 5% GST mapped by Inter State keeps the price (Odoo keeps the typed price):')
for src in (env['account.tax'].search([('name', '=', '5% GST'), ('type_tax_use', '=', 'purchase')]),
            env['account.tax'].search([('name', '=', '5% GST'), ('type_tax_use', '=', 'sale')]),
            env['account.tax'].search([('name', '=', '12% GST S')])):
    dest = inter.map_tax(src)
    price = 105.0 if all(src.flatten_taxes_hierarchy().mapped('price_include')) else 100.0
    a, b = src.compute_all(price, cur, 1.0), dest.compute_all(price, cur, 1.0)
    print('  %-10s %-8s price %.2f: GST total %.2f (tax %.2f) | %s total %.2f (tax %.2f)%s' % (
        src.name, src.type_tax_use, price, a['total_included'], a['total_included'] - a['total_excluded'],
        dest.name, b['total_included'], b['total_included'] - b['total_excluded'],
        '' if cur.compare_amounts(a['total_included'], b['total_included']) == 0 else '   <-- TOTAL CHANGES'))

if APPLY:
    env.cr.commit()
    print('\nCOMMITTED')
else:
    env.cr.rollback()
    print('\nDRY RUN: rolled back')
