# -*- coding: utf-8 -*-
"""Read-only: fiscal-position usage and party states on umaswadam (rolls back)."""
env.cr.rollback()  # noqa: F821
assert env.cr.dbname.startswith('umaswadam'), env.cr.dbname  # noqa: F821
co = env.company  # noqa: F821
FP = env['account.fiscal.position'].with_context(active_test=False)  # noqa: F821
print('fpos:', [(f.id, f.name, f.sequence, f.auto_apply, f.country_id.code, f.state_ids.mapped('code'), f.vat_required) for f in FP.search([])])
for model, label in (('purchase.order', 'PO'), ('sale.order', 'SO'), ('account.move', 'move'), ('pos.order', 'POS')):
    if model in env:  # noqa: F821
        env.cr.execute('SELECT fiscal_position_id, count(*) FROM %s GROUP BY 1 ORDER BY 1' % env[model]._table)  # noqa: F821
        print(label, 'by fpos:', env.cr.fetchall())  # noqa: F821
env.cr.execute("SELECT res_id, value_reference FROM ir_property WHERE name='property_account_position_id'") if env['ir.model.fields'].search_count([('model', '=', 'ir.property')]) else None  # noqa: F821
props = env['res.partner'].with_context(active_test=False).search([('property_account_position_id', '!=', False)])  # noqa: F821
print('partners with manual fpos:', [(p.id, p.name, p.property_account_position_id.name) for p in props])
print('pos configs default fpos:', [(c.name, c.default_fiscal_position_id.name, c.fiscal_position_ids.mapped('name')) for c in env['pos.config'].search([])])  # noqa: F821
print('websites:', [(w.name, w.partner_id.name, w.partner_id.country_id.code) for w in env['website'].search([])] if 'website' in env else None)  # noqa: F821
vendors = env['purchase.order'].search([]).partner_id  # noqa: F821
print('PO vendors:', [(v.id, v.name, v.state_id.code, v.country_id.code, v.vat) for v in vendors])
bills = env['account.move'].search([('move_type', 'in', ('in_invoice', 'in_refund'))]).partner_id  # noqa: F821
print('bill vendors not on POs:', [(v.id, v.name, v.state_id.code, v.country_id.code) for v in bills - vendors])
sos = env['sale.order'].search([])  # noqa: F821
from collections import Counter
print('SO count', len(sos), 'website', len(sos.filtered('website_id')), 'states(shipping):',
      Counter((s.partner_shipping_id.country_id.code, s.partner_shipping_id.state_id.code) for s in sos))
print('SO samples:', [(s.name, s.state, s.partner_shipping_id.state_id.code, s.fiscal_position_id.name, s.amount_tax, s.amount_total) for s in sos[:15]])
custs = env['res.partner'].search([('customer_rank', '>', 0)])  # noqa: F821
print('customers', len(custs), 'by (country,state):', Counter((p.country_id.code, p.state_id.code) for p in custs).most_common(12))
sup = env['res.partner'].search([('supplier_rank', '>', 0)])  # noqa: F821
print('suppliers', len(sup), 'by (country,state):', Counter((p.country_id.code, p.state_id.code) for p in sup).most_common(12))
print('company partner', co.partner_id.state_id.code, co.partner_id.country_id.code, 'vat', co.vat)
dc = env['delivery.carrier'].search([]) if 'delivery.carrier' in env else []  # noqa: F821
print('carriers:', [(c.name, c.product_id.name, c.product_id.taxes_id.mapped('name'), c.country_ids.mapped('code'), c.state_ids.mapped('code')[:5]) for c in dc])
print('invoices out:', env['account.move'].search_count([('move_type', 'in', ('out_invoice', 'out_refund'))]),  # noqa: F821
      [(m.name, m.state, m.fiscal_position_id.name, m.amount_total) for m in env['account.move'].search([('move_type', 'in', ('out_invoice', 'out_refund'))], limit=8, order='id desc')])  # noqa: F821
print('website show tax:', env['ir.config_parameter'].sudo().get_param('account.show_line_subtotals_tax_selection'),  # noqa: F821
      [(w.name, getattr(w, 'show_line_subtotals_tax_selection', None)) for w in env['website'].search([])] if 'website' in env else None)  # noqa: F821
print('account_tax_python installed:', env['ir.module.module'].search([('name', '=', 'account_tax_python')]).state)  # noqa: F821
env.cr.rollback()  # noqa: F821
