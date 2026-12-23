# -*- coding: utf-8 -*-
"""Read-only facts for the umaswadam purchase round-off / tax clean-up work (rolls back)."""
env.cr.rollback()  # noqa: F821
Tax = env['account.tax'].with_context(active_test=False)  # noqa: F821
co = env.company  # noqa: F821
print('company', co.id, co.name, co.currency_id.name, 'rounding', co.currency_id.rounding,
      'calc', co.tax_calculation_rounding_method, 'lang', env.user.lang)  # noqa: F821
print('price digits', env['decimal.precision'].precision_get('Product Price'))  # noqa: F821
mods = env['ir.module.module'].search([('state', '=', 'installed'), ('name', 'in', [  # noqa: F821
    'purchase_no_rfq', 'purchase_cost_terms', 'purchase_order_print_us', 'receipt_price_update',
    'cr_last_purchase_price', 'stock_last_purchase_price', 'purchase_master', 'receipt_master',
    'hn_utility', 'l10n_in', 'purchase_stock', 'invoice_intake', 'umaswadam_website_orders',
    'purchase_discount', 'bi_multi_barcode_for_pos'])])
print('installed:', sorted(mods.mapped('name')))
print('accounts like round/off:', [(a.code, a.name, a.account_type) for a in env['account.account'].search(  # noqa: F821
    ['|', '|', ('name', 'ilike', 'round'), ('name', 'ilike', 'rounding'), ('name', 'ilike', 'write')])])
print('account types used, sample expense/income:', [(a.code, a.name, a.account_type) for a in env['account.account'].search(  # noqa: F821
    [('account_type', 'in', ['expense', 'income_other'])], limit=12)])
print('cash roundings:', [(r.id, r.name, r.rounding, r.strategy, r.rounding_method) for r in env['account.cash.rounding'].search([])])  # noqa: F821
g = env.ref('account.group_cash_rounding')  # noqa: F821
print('group_cash_rounding implied by group_user:', g in env.ref('base.group_user').implied_ids)  # noqa: F821
print('PO report actions:', [(r.report_name, r.name) for r in env['ir.actions.report'].search([('model', '=', 'purchase.order')])])  # noqa: F821
for gid in [50, 53, 56, 62, 41, 42, 43, 44, 45, 46, 47, 23]:
    t = Tax.browse(gid).exists()
    if t:
        print('tax #%d %-16s %-8s %-7s amt %s incl=%s iba=%s ba=%s kids=%s label=%r desc=%r' % (
            t.id, t.name, t.type_tax_use, t.amount_type, t.amount, t.price_include, t.include_base_amount,
            t.is_base_affected, [(c.id, c.name, c.price_include) for c in t.children_tax_ids], t.invoice_label, t.description))
groups = Tax.search([('amount_type', '=', 'group')])
empty = groups.filtered(lambda g: not g.children_tax_ids)
print('empty group taxes (compute 0 tax):', [(t.id, t.name, t.type_tax_use, t.active) for t in empty])
for label, ids in [('P 1/2/12/28 groups+kids', [50, 53, 56, 62, 48, 49, 51, 52, 54, 55, 60, 61]),
                   ('RC groups+kids', [93, 87, 109, 91, 92, 85, 86, 107, 108]),
                   ('empty groups', empty.ids)]:
    pol = env['purchase.order.line'].search([('taxes_id', 'in', ids)])  # noqa: F821
    aml = env['account.move.line'].search([('tax_ids', 'in', ids)])  # noqa: F821
    pos = env['pos.order.line'].search_count([('tax_ids', 'in', ids)]) if 'pos.order.line' in env else 0  # noqa: F821
    prod = env['product.template'].search_count(['|', ('taxes_id', 'in', ids), ('supplier_taxes_id', 'in', ids)])  # noqa: F821
    print('%s: PO %s | moves %s | pos lines %d | products %d' % (
        label, sorted(set(pol.order_id.mapped('name'))), sorted(set(aml.move_id.mapped(lambda m: '%s(%s)' % (m.name, m.state)))), pos, prod))
pos_all = env['purchase.order'].search([], order='id')  # noqa: F821
print('POs:', len(pos_all), [(p.name, p.state, p.amount_total, p.invoice_status) for p in pos_all][-12:])
bills = env['account.move'].search([('move_type', 'in', ['in_invoice', 'in_refund'])], order='id')  # noqa: F821
print('bills:', [(b.name, b.state, b.payment_state, b.amount_total, b.invoice_origin) for b in bills])
print('supplier taxes default:', co.account_purchase_tax_id.name, '| sale default:', co.account_sale_tax_id.name)
env.cr.rollback()  # noqa: F821
