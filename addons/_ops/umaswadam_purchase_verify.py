# -*- coding: utf-8 -*-
"""Read-only check after umaswadam_purchase + clean-up (rolls back)."""
import re
env.cr.rollback()  # noqa: F821
co = env.company  # noqa: F821
print('company Round Off:', co.purchase_cash_rounding_id.name, co.purchase_cash_rounding_id.rounding,
      co.purchase_cash_rounding_id.rounding_method, co.purchase_cash_rounding_id.strategy,
      'loss', co.purchase_cash_rounding_id.loss_account_id.code, 'profit', co.purchase_cash_rounding_id.profit_account_id.code)
for po in env['purchase.order'].search([], order='id'):  # noqa: F821
    tt = po.tax_totals
    groups = ', '.join('%s %.2f' % (g['group_name'], g['tax_amount_currency']) for s in tt['subtotals'] for g in s['tax_groups'])
    print('%s untaxed %.2f | %s | Round Off %+.2f | total %.2f (stored %.2f)' % (
        po.name, tt['base_amount_currency'], groups, tt.get('cash_rounding_base_amount_currency', 0.0),
        tt['total_amount_currency'], po.amount_total))
po = env['purchase.order'].search([('name', '=', 'P00031')])  # noqa: F821
html = env['ir.actions.report']._render_qweb_html('purchase.report_purchaseorder', po.ids)[0].decode()  # noqa: F821
i = html.find('Round Off')
print('P00031 PDF:', re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html[max(0, i - 500):i + 200])).strip()[-160:])
for b in env['account.move'].search([('move_type', 'in', ['in_invoice', 'in_refund'])], order='id'):  # noqa: F821
    r = b.line_ids.filtered(lambda l: l.display_type == 'rounding')
    taxes = {l.tax_line_id.name: l.balance for l in b.line_ids.filtered('tax_line_id')}
    print('%s %s %s total %.2f round off %s balance %.2f taxes %s' % (
        b.name, b.state, b.payment_state, b.amount_total, ['%+.2f %s' % (l.balance, l.account_id.code) for l in r],
        sum(b.line_ids.mapped('balance')), taxes))
# hn_utility links the default tax on top of a chosen one: products with two purchase / sale GST taxes
Tmpl = env['product.template'].with_context(active_test=False)  # noqa: F821
two_p = Tmpl.search([]).filtered(lambda t: len(t.supplier_taxes_id) > 1)
two_s = Tmpl.search([]).filtered(lambda t: len(t.taxes_id) > 1)
print('products with >1 purchase tax: %d %s' % (len(two_p), [(t.name, t.supplier_taxes_id.mapped('name')) for t in two_p[:8]]))
print('products with >1 sale tax: %d %s' % (len(two_s), [(t.name, t.taxes_id.mapped('name')) for t in two_s[:8]]))
print('tax 23:', env['account.tax'].browse(23).name)  # noqa: F821
env.cr.rollback()  # noqa: F821
