# -*- coding: utf-8 -*-
"""Prove the missing-column fallback in pos.button.mapping._load_pos_data.

One container serves every database off one copy of this code, so between
upgrading the first database and the last there is a window where the model
class declares button_id and the table does not. This is the read the POS
performs on open; if it raised, the register would not load at all.
"""
out = []
say = lambda x='': out.append(str(x))

cr = env.cr
cr.execute("""select count(*) from information_schema.columns
              where table_name='pos_button_mapping' and column_name='button_id'""")
has_col = cr.fetchone()[0]
say('database: %s   button_id column present: %s' % (cr.dbname, bool(has_col)))

cfg = env['pos.config'].sudo().search([], limit=1)
say('register: %s (id=%s)' % (cfg.display_name, cfg.id))

data = {'pos.config': {'data': [{'id': cfg.id}]}}
try:
    res = env['pos.button.mapping']._load_pos_data(data)
    say('OK - _load_pos_data returned %s row(s)' % len(res['data']))
    say('fields shipped: %s' % res['fields'])
    say('button_id in payload: %s' % ('button_id' in res['fields']))
    sample = res['data'][:3]
    for r in sample:
        say('  %s' % {k: r[k] for k in ('id', 'original_name', 'updated_name', 'hide_button', 'sequence') if k in r})
except Exception as e:
    say('FAILED: %s: %s' % (type(e).__name__, e))

env.cr.rollback()
open('/tmp/check_fallback_%s.txt' % cr.dbname, 'w').write('\n'.join(out) + '\n')
