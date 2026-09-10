# -*- coding: utf-8 -*-
"""A scratch POS user with enough groups to exercise every control button.

The first probe user (qp_padcheck) lacked the accounting groups, so Shift Report
and Daily Sales Report -- both of which search_read account.payment through
pos.session -- came back as a bare RPC_ERROR in the browser console and looked
like a regression in the pad. ir.model.access results are ormcached per uid in
the long-running server and adding groups later does NOT invalidate that entry,
so this has to be a NEW login rather than an edit to the old one.
"""
out = []
def say(x=''):
    out.append(str(x))

LOGIN = 'qp_padcheck2'
PIN = '4321'
XMLIDS = [
    'base.group_user',
    'base.group_system',
    'point_of_sale.group_pos_manager',
    'account.group_account_invoice',
    'account.group_account_readonly',
    'stock.group_stock_user',
    'stock.group_stock_manager',
    'sales_team.group_sale_salesman',
    'purchase.group_purchase_user',
]
gids = []
for x in XMLIDS:
    g = env.ref(x, raise_if_not_found=False)
    if g:
        gids.append(g.id)
    else:
        say('  (no such group: %s)' % x)

user = env['res.users'].sudo().with_context(active_test=False).search([('login', '=', LOGIN)], limit=1)
if user:
    user.write({'active': True, 'groups_id': [(6, 0, gids)]})
    say('reusing user %s (id=%s)' % (LOGIN, user.id))
else:
    user = env['res.users'].sudo().create({
        'name': 'Pad Check 2',
        'login': LOGIN,
        'password': 'padcheck1234',
        'groups_id': [(6, 0, gids)],
    })
    say('created user %s (id=%s)' % (LOGIN, user.id))

emp = env['hr.employee'].sudo().with_context(active_test=False).search([('user_id', '=', user.id)], limit=1)
if emp:
    emp.write({'active': True, 'pin': PIN})
    say('reusing employee (id=%s)' % emp.id)
else:
    emp = env['hr.employee'].sudo().create({
        'name': 'Pad Check 2', 'user_id': user.id, 'pin': PIN, 'company_id': user.company_id.id,
    })
    say('created employee (id=%s)' % emp.id)

env.cr.commit()
say('groups: %s' % len(gids))
open('/tmp/probe2.txt', 'w').write('\n'.join(out) + '\n')
