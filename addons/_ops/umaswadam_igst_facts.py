# -*- coding: utf-8 -*-
"""Read-only facts for the umaswadam IGST / double-GST fix (rolls back).

Run through `odoo-bin shell`; prints the empty group taxes, how the working
SGST/CGST children are wired (accounts, tags), the IGST accounts and tags,
fiscal positions, and the products that carry two GST rates of one company.
"""
env.cr.rollback()  # noqa: F821
assert env.cr.dbname.startswith('umaswadam'), env.cr.dbname  # noqa: F821
Tax = env['account.tax'].with_context(active_test=False)  # noqa: F821


def rep(t):
    out = []
    for r in t.repartition_line_ids.sorted(lambda r: (r.document_type, r.repartition_type, r.sequence)):
        out.append('%s/%s %s%% acc=%s tags=%s' % (
            r.document_type[:3], r.repartition_type, r.factor_percent,
            r.account_id.code or '-', ','.join(r.tag_ids.mapped('name')) or '-'))
    return ' | '.join(out)


def line(t):
    return '#%d %r %s %s amt=%s incl=%s(%s) iba=%s ba=%s grp=%s(%d) active=%s rc=%s co=%s seq=%s desc=%r label=%r' % (
        t.id, t.name, t.type_tax_use, t.amount_type, t.amount, t.price_include, t.price_include_override,
        t.include_base_amount, t.is_base_affected, t.tax_group_id.name, t.tax_group_id.id, t.active,
        getattr(t, 'l10n_in_reverse_charge', None), t.company_id.id, t.sequence, t.description, t.invoice_label)


print('== companies')
for co in env['res.company'].search([]):  # noqa: F821
    print(co.id, co.name, 'state', co.state_id.name, co.state_id.code, 'country', co.country_id.code,
          'sale def', co.account_sale_tax_id.display_name, 'purch def', co.account_purchase_tax_id.display_name,
          'fiscal country', co.account_fiscal_country_id.code)

print('== working GST groups + children (sample)')
for t in Tax.search([('amount_type', '=', 'group'), ('children_tax_ids', '!=', False)], order='type_tax_use,amount,id'):
    print(line(t))
    for c in t.children_tax_ids:
        print('    ', line(c))
        print('       ', rep(c))

print('== empty groups')
empty = Tax.search([('amount_type', '=', 'group'), ('children_tax_ids', '=', False)], order='type_tax_use,id')
for t in empty:
    print(line(t))
    print('       ', rep(t))
    used = (env['purchase.order.line'].search_count([('taxes_id', 'in', t.ids)]),  # noqa: F821
            env['account.move.line'].search_count([('tax_ids', 'in', t.ids)]),  # noqa: F821
            env['pos.order.line'].search_count([('tax_ids', 'in', t.ids)]),  # noqa: F821
            env['sale.order.line'].search_count([('tax_id', 'in', t.ids)]) if 'sale.order.line' in env else -1,  # noqa: F821
            env['product.template'].with_context(active_test=False).search_count(  # noqa: F821
                ['|', ('taxes_id', 'in', t.ids), ('supplier_taxes_id', 'in', t.ids)]),
            env['account.fiscal.position.tax'].search_count(  # noqa: F821
                ['|', ('tax_src_id', 'in', t.ids), ('tax_dest_id', 'in', t.ids)]))
    print('        used po/aml/pos/so/products/fpos:', used)

print('== non-group taxes not used as a child (standalone)')
kids = Tax.search([('amount_type', '=', 'group')]).children_tax_ids
for t in Tax.search([('amount_type', '!=', 'group'), ('id', 'not in', kids.ids)], order='id'):
    print(line(t))
    print('       ', rep(t))

print('== tax groups')
for g in env['account.tax.group'].search([]):  # noqa: F821
    print(g.id, repr(g.name), 'seq', g.sequence, 'co', g.company_id.id,
          'payable', g.tax_payable_account_id.code, 'recv', g.tax_receivable_account_id.code,
          'adv', g.advance_tax_payment_account_id.code if 'advance_tax_payment_account_id' in g else '')

print('== accounts like gst/igst/cess/tax')
for a in env['account.account'].search(['|', '|', '|', ('name', 'ilike', 'gst'), ('name', 'ilike', 'cess'),  # noqa: F821
                                         ('name', 'ilike', 'tax'), ('name', 'ilike', 'duty')], order='code'):
    print(a.id, a.code, repr(a.name), a.account_type)

print('== tags like gst/cess/zero/exempt/nil')
for tg in env['account.account.tag'].with_context(active_test=False).search(  # noqa: F821
        [('applicability', '=', 'taxes'), '|', '|', '|', '|', ('name', 'ilike', 'gst'), ('name', 'ilike', 'cess'),
         ('name', 'ilike', 'zero'), ('name', 'ilike', 'exempt'), ('name', 'ilike', 'nil')], order='name'):
    xid = tg.get_external_id().get(tg.id)
    print(tg.id, repr(tg.name), tg.country_id.code, 'neg', tg.tax_negate, 'active', tg.active, xid)

print('== fiscal positions')
for fp in env['account.fiscal.position'].with_context(active_test=False).search([]):  # noqa: F821
    print(fp.id, repr(fp.name), 'auto', fp.auto_apply, 'active', fp.active, 'country', fp.country_id.code,
          'states', fp.state_ids.mapped('code'), 'xid', fp.get_external_id().get(fp.id))
    for m in fp.tax_ids:
        print('     ', m.tax_src_id.id, m.tax_src_id.name, '->', m.tax_dest_id.id, m.tax_dest_id.name)

print('== l10n_in installed?', env['ir.module.module'].search(  # noqa: F821
    [('name', 'like', 'l10n_in%'), ('state', '=', 'installed')]).mapped('name'))
print('== tax xids sample', [(t.id, t.get_external_id().get(t.id)) for t in Tax.search([], limit=8, order='id')])

print('== products with >1 GST group of one company (sale or purchase)')
P = env['product.template'].with_context(active_test=False)  # noqa: F821
for p in P.search(['|', ('taxes_id', '!=', False), ('supplier_taxes_id', '!=', False)]):
    for fname in ('taxes_id', 'supplier_taxes_id'):
        taxes = p[fname]
        for co in taxes.company_id:
            mine = taxes.filtered(lambda t: t.company_id == co)
            if len(mine) > 1:
                print('  #%d %r %s co%d: %s | created %s by %s | active %s | pos %s sale_ok %s' % (
                    p.id, p.name, fname, co.id, [(t.id, t.name) for t in mine], p.create_date,
                    p.create_uid.name, p.active, p.available_in_pos, p.sale_ok))
                for model, fld, pf in (('pos.order.line', 'tax_ids', 'product_id.product_tmpl_id'),
                                       ('purchase.order.line', 'taxes_id', 'product_id.product_tmpl_id'),
                                       ('account.move.line', 'tax_ids', 'product_id.product_tmpl_id'),
                                       ('sale.order.line', 'tax_id', 'product_id.product_tmpl_id')):
                    if model in env:  # noqa: F821
                        recs = env[model].search([(pf, '=', p.id)])  # noqa: F821
                        print('      %s lines %d %s' % (model, len(recs), [
                            (getattr(r, 'order_id', False) and r.order_id.name or r.move_id.name,
                             [t.name for t in r[fld]]) for r in recs[:6]]))
env.cr.rollback()  # noqa: F821
