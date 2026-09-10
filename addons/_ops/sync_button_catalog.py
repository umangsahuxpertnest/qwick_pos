# -*- coding: utf-8 -*-
"""Run the button-catalog sync on every register of the current database.

Same code path the module's post-migrate script uses. Needed on a database whose
module version already moved past the migration (david_1, upgraded once against
an earlier revision of the sync), and useful as a repair after editing the
catalog.
"""
out = []
def say(x=''):
    out.append(str(x))

say('database: %s' % env.cr.dbname)
configs = env['pos.config'].sudo().with_context(active_test=False).search([])
for cfg in configs:
    before = len(cfg.button_mapping_ids)
    cfg._qp_sync_button_catalog(reset_placement=True)
    rows = cfg.button_mapping_ids
    primary = rows.filtered(lambda r: not r.hide_button)
    say('%s: %s -> %s rows, %s on the main pad' % (cfg.display_name, before, len(rows), len(primary)))
    for r in primary.sorted(lambda x: (x.sequence, x.id)):
        say('    %4s  %-20s %-22s %s' % (r.sequence, r.button_id or '(none)', r.updated_name or r.original_name, r.color_name))
env.cr.commit()
say()
say('done')
open('/tmp/sync_buttons.txt', 'w').write('\n'.join(out) + '\n')
