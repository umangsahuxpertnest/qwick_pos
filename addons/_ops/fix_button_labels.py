# -*- coding: utf-8 -*-
"""
SUPERSEDED (bi_pos_theme 18.0.20.0.0) -- kept for history, do not run.

Every limitation this script works around has since been fixed structurally:
rows carry a stable `button_id` so renaming no longer breaks the link, the
original_name collisions it cleaned up are merged by
`pos.config._qp_sync_button_catalog()`, and hiding a tile now moves it into the
More sheet instead of making it unreachable. Use `_ops/sync_button_catalog.py`,
or "Restore default layout" on the register's UI Button Settings page.

--- original header follows -------------------------------------------------

The safe subset of the POS button-pad cleanup: the parts that demonstrably work.

CONTEXT -- why this is only a subset
    pos.button.mapping offers four levers per register: rename, recolour, hide
    and reorder. Only the first two are reliable on this build.

    * HIDE works mechanically, but bi_pos_theme renders the pad with
      <ControlButtons showRemainingButtons="true"/> AND deletes core's overflow
      button (control_buttons.xml xpath-replaces the `more-btn`). The POS navbar
      offers no alternative route either. So hiding a tile removes the ONLY way
      to reach that function. Hiding must wait for a "More" sheet.

    * REORDER is stored but does not render. On this database the mapping rows
      were last written 2026-05-30 and carry Quotation/Order at sequence 19,
      while the pad shows it 5th; Refresh / Reprint Receipt / Daily Sales Report
      have no mapping row at all (so label_override.js sorts them to the end)
      yet they render first. The applied order is the template's, not the
      configured one.

    Renames and colours do apply -- "Reserve Order" shows as "Order" and
    "Split new" as "EBT" on the live pad, which is this table doing its job.

WHAT THIS DOES
    1. Deletes mapping rows whose original_name collides with another row in the
       same register once stripped. The controller does original_name.strip()
       when building the map, so only the last row in (sequence, id) order can
       ever take effect -- the others are dead weight that make the settings
       screen lie about which row you are editing. ('Product List ' with a
       trailing space vs 'Product List'.)
    2. Renames "Unreserved Product" -> "Unreserve Product". It currently names a
       noun where the tile performs an action.
    3. Renames the payment method "varl" -> "Card (Valor)". It is the live card
       method (use_payment_terminal='valor') and "varl" is a typo. NOTE: the
       name field is read by reference in reports, so closed-session and journal
       reports will show the new name for past sales too. Reversible.

    It deliberately does NOT hide, reorder, or rename "Cash 1"/"Cash 2" -- only
    the store knows which drawer each of those means.

SAFETY
    Idempotent. MODE = 'report' | 'apply' | 'rollback'. Deleted rows are
    snapshotted to /mnt/extra-addons/_ops/button_rows_backup.json on apply and
    restored from it on rollback.

USAGE
    docker exec docker_pos_new_live-web-1 bash -lc \
      'odoo shell -d <db> --no-http --db_host=db --db_port=5432 \
         --db_user=odoo --db_password=odoo \
         < /mnt/extra-addons/_ops/fix_button_labels.py'
    Output: /tmp/button_labels_<db>.txt
"""

MODE = 'report'          # 'report' | 'apply' | 'rollback'

RENAMES = [
    # (original_name as stored, old updated_name, new updated_name)
    ('Unreserved Product', 'Unreserved Product', 'Unreserve Product'),
]
PM_RENAMES = [
    # (old name, new name)
    ('varl', 'Card (Valor)'),
]

import json, os

BACKUP = '/mnt/extra-addons/_ops/button_rows_backup_%s.json' % env.cr.dbname

out = []
def say(line=''):
    out.append(str(line))

db = env.cr.dbname
say('=' * 78)
say('POS button label cleanup -- db=%s  mode=%s' % (db, MODE))
say('=' * 78)
say()

Mapping = env['pos.button.mapping'].sudo()
configs = env['pos.config'].sudo().search([])
say('registers: %s' % ', '.join('%s(id=%s)' % (c.name, c.id) for c in configs))
say()

# ------------------------------------------------------- 1. collided rows
say('--- 1. mapping rows that can never take effect ---')
dead = Mapping.browse()
for cfg in configs:
    rows = cfg.button_mapping_ids.sorted(lambda r: (r.sequence, r.id))
    winner = {}
    for r in rows:
        winner[(r.original_name or '').strip()] = r      # last wins, as the controller does
    for r in rows:
        key = (r.original_name or '').strip()
        if winner.get(key) != r:
            say('  %s: seq %-3s %-24r is shadowed by seq %s -- dead row'
                % (cfg.name, r.sequence, r.original_name, winner[key].sequence))
            dead |= r
if not dead:
    say('  none')
say()

# ------------------------------------------------------- 2. tile renames
say('--- 2. tile renames ---')
to_rename = []
for orig, old, new in RENAMES:
    rows = Mapping.search([('original_name', '=', orig)])
    for r in rows:
        if (r.updated_name or '') == new:
            say('  already done: %r on config %s' % (new, r.config_id.name))
        elif (r.updated_name or '') == old:
            say('  %s: %r -> %r' % (r.config_id.name, r.updated_name, new))
            to_rename.append((r, old, new))
        else:
            say('  SKIP %s: expected %r, found %r -- leaving alone'
                % (r.config_id.name, old, r.updated_name))
if not to_rename:
    say('  (nothing to change)')
say()

# ------------------------------------------------ 3. payment method rename
say('--- 3. payment method renames ---')
PM = env['pos.payment.method'].sudo()
pm_todo = []
for old, new in PM_RENAMES:
    target = old if MODE != 'rollback' else new
    want = new if MODE != 'rollback' else old
    recs = PM.search([('name', '=', target)])
    if not recs:
        already = PM.search([('name', '=', want)])
        say('  %r: %s' % (target, 'already renamed to %r' % want if already else 'not found'))
        continue
    for r in recs:
        used_by = ', '.join(c.name for c in configs if r in c.payment_method_ids) or 'no register'
        say('  %r -> %r   (terminal=%s, used by: %s)'
            % (r.name, want, r.use_payment_terminal or 'none', used_by))
        pm_todo.append((r, want))
if not pm_todo:
    say('  (nothing to change)')
say()

# -------------------------------------------------------------- apply
if MODE == 'apply':
    if dead:
        snapshot = [{
            'config_id': r.config_id.id,
            'original_name': r.original_name,
            'updated_name': r.updated_name,
            'color_name': r.color_name,
            'sequence': r.sequence,
            'hide_button': r.hide_button,
        } for r in dead]
        try:
            with open(BACKUP, 'w') as fh:
                json.dump(snapshot, fh, indent=2)
            say('snapshotted %s dead row(s) to %s' % (len(snapshot), BACKUP))
        except Exception as e:
            say('COULD NOT WRITE BACKUP (%s) -- not deleting anything' % e)
            dead = Mapping.browse()
        if dead:
            dead.unlink()
            say('deleted %s dead row(s)' % len(snapshot))
    for r, old, new in to_rename:
        r.updated_name = new
    if to_rename:
        say('renamed %s tile(s)' % len(to_rename))
    for r, want in pm_todo:
        r.name = want
    if pm_todo:
        say('renamed %s payment method(s)' % len(pm_todo))
    env.cr.commit()
    say('committed')

elif MODE == 'rollback':
    restored = 0
    if os.path.exists(BACKUP):
        with open(BACKUP) as fh:
            for vals in json.load(fh):
                if not Mapping.search_count([
                        ('config_id', '=', vals['config_id']),
                        ('original_name', '=', vals['original_name'])]):
                    Mapping.create(vals)
                    restored += 1
        say('restored %s previously-deleted row(s)' % restored)
    else:
        say('no backup file at %s -- nothing to restore' % BACKUP)
    for orig, old, new in RENAMES:
        for r in Mapping.search([('original_name', '=', orig), ('updated_name', '=', new)]):
            r.updated_name = old
            say('reverted tile %r -> %r' % (new, old))
    for r, want in pm_todo:
        r.name = want
        say('reverted payment method -> %r' % want)
    env.cr.commit()
    say('committed')

# -------------------------------------------------------------- verify
say()
say('--- resulting label map (what the register will apply) ---')
for cfg in configs:
    rows = cfg.button_mapping_ids.sorted(lambda r: (r.sequence, r.id))
    keys = {}
    for r in rows:
        keys[(r.original_name or '').strip()] = r
    dupes = len(rows) - len(keys)
    say('  %s: %s rows, %s distinct keys%s'
        % (cfg.name, len(rows), len(keys), '' if not dupes else '  <-- %s STILL COLLIDING' % dupes))
say()
say('  payment methods: %s' % ', '.join(sorted(PM.search([]).mapped('name'))))

say()
say('mode=%s complete' % MODE)
open('/tmp/button_labels_%s.txt' % db, 'w').write('\n'.join(out) + '\n')
if MODE == 'report':
    env.cr.rollback()
