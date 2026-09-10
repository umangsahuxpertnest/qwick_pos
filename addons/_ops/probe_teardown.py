# -*- coding: utf-8 -*-
"""Archive the scratch pad-check users.

Not deleted: an hr.employee cannot be unlinked while a POS session is open and
the res.users then fails its own FK, so archiving both is the reliable teardown
(see the project notes on driving the POS UI).
"""
out = []
say = lambda x='': out.append(str(x))
for login in ('qp_padcheck', 'qp_padcheck2'):
    u = env['res.users'].sudo().with_context(active_test=False).search([('login', '=', login)], limit=1)
    if not u:
        say('%s: not present' % login)
        continue
    e = env['hr.employee'].sudo().with_context(active_test=False).search([('user_id', '=', u.id)])
    e.write({'active': False, 'pin': False})
    u.write({'active': False})
    say('%s: archived (user %s, %s employee record(s))' % (login, u.id, len(e)))
env.cr.commit()
open('/tmp/teardown.txt', 'w').write('\n'.join(out) + '\n')
