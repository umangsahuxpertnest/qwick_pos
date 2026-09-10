# -*- coding: utf-8 -*-
"""Exercise _qp_sync_button_catalog against a synthetic PRE-upgrade register.

david_1 has already been migrated, so its rows no longer prove anything about
the legacy path. This builds a throwaway pos.config carrying exactly the row
shapes the old seeder produced -- captions only, no button_id, the trailing
-space duplicate, the three pricelist rows, and the two inert Customer/Payment
rows -- runs the sync, asserts the outcome, and rolls the whole thing back.
"""
out = []
def say(x=''):
    out.append(str(x))

fails = []
def check(label, got, want):
    ok = got == want
    if not ok:
        fails.append(label)
    say('  %-58s %s   got=%r want=%r' % (label, 'ok ' if ok else 'FAIL', got, want))

Config = env['pos.config'].sudo()
Mapping = env['pos.button.mapping'].sudo()

# A config created through create() seeds itself, so start from the seeded set
# and rewrite it into the old shape.
cfg = Config.create({'name': 'QP SYNC TEST'})
cfg.button_mapping_ids.unlink()

LEGACY_ROWS = [
    # (original_name, updated_name, colour, sequence, hide_button)
    ('Check Age',          'Check Age',    '#ffc107',  10, False),
    ('Discount',           'Discount',     '#17a2b8',  20, False),
    ('Reserve Order',      'Order',        '#007bff',  30, False),
    ('Product List ',      'Product List', '#6c757d',  40, False),   # trailing space
    ('Product List',       'Product List', '#6c757d',  50, False),   # the duplicate
    ('General (USD)',      'General (USD)','#6f42c1', 170, False),
    ('Default (USD)',      'Default (USD)','#6f42c1', 180, False),
    ('Pricelist',          'Pricelist',    '#6f42c1', 190, False),
    ('Refund',             'Return Item',  '#6610f2', 200, False),   # a real rename
    ('Tax',                'Tax',          '#17a2b8', 210, True),
    ('Customer',           'Customer',     '#20c997', 220, True),    # never in this pad
    ('Payment',            'Payment',      '#28a745', 230, False),   # never in this pad
    ('Some Vendor Button', 'Whatever',     '#123456', 240, False),   # unknown: must survive
]
for name, updated, color, seq, hide in LEGACY_ROWS:
    Mapping.create({
        'config_id': cfg.id, 'original_name': name, 'updated_name': updated,
        'color_name': color, 'sequence': seq, 'hide_button': hide,
    })
say('seeded %s legacy-shaped rows' % len(LEGACY_ROWS))

cfg._qp_sync_button_catalog(reset_placement=True)
rows = cfg.button_mapping_ids
by_id = {(r.button_id or '').strip(): r for r in rows if r.button_id}

say()
say('after sync: %s rows (%s with a button_id)' % (len(rows), len(by_id)))
say()

check('every catalog button has exactly one row',
      len([r for r in rows if r.button_id]), 40)
check('no duplicate button_id',
      len(by_id), len([r for r in rows if r.button_id]))
check('the trailing-space duplicate is gone (one product-list row)',
      len(rows.filtered(lambda r: (r.button_id or '') == 'product-list')), 1)
check('three pricelist rows collapsed to one',
      len(rows.filtered(lambda r: (r.button_id or '') == 'pricelist')), 1)
check("pricelist kept the button's own name, not 'General (USD)'",
      by_id['pricelist'].original_name, 'Pricelist')
check('pricelist caption follows the rename',
      by_id['pricelist'].updated_name, 'Pricelist')
check('a deliberate rename survives',
      by_id['refund'].updated_name, 'Return Item')
check('a configured colour survives',
      by_id['refund'].color_name, '#6610f2')
check("the inert 'Customer' row is retired",
      len(rows.filtered(lambda r: (r.original_name or '') == 'Customer')), 0)
check("the inert 'Payment' row is retired",
      len(rows.filtered(lambda r: (r.original_name or '') == 'Payment')), 0)
check("the trailing space is normalised out of the stored name",
      by_id['product-list'].original_name, 'Product List')
check('an unknown row is left alone',
      len(rows.filtered(lambda r: (r.original_name or '') == 'Some Vendor Button')), 1)
check('six buttons on the main pad',
      len(rows.filtered(lambda r: r.button_id and not r.hide_button)), 6)
check('main pad is the intended six',
      sorted(rows.filtered(lambda r: r.button_id and not r.hide_button).mapped('button_id')),
      sorted(['check-age', 'qwik-item', 'product-list', 'reprint-receipt', 'void-item', 'void-sales']))
check('Discount was demoted into More',
      by_id['discount'].hide_button, True)

# idempotence: running it again must not churn
before = sorted((r.button_id, r.original_name, r.updated_name, r.sequence, r.hide_button) for r in rows if r.button_id)
cfg._qp_sync_button_catalog(reset_placement=True)
after = sorted((r.button_id, r.original_name, r.updated_name, r.sequence, r.hide_button)
               for r in cfg.button_mapping_ids if r.button_id)
check('running the sync twice changes nothing', after, before)

# add-missing must not touch placement
by_id['discount'].hide_button = False
cfg._qp_sync_button_catalog(reset_placement=False)
check('add-missing leaves a deliberate placement alone',
      cfg.button_mapping_ids.filtered(lambda r: r.button_id == 'discount').hide_button, False)

say()
say('MAIN PAD, in order:')
for r in cfg.button_mapping_ids.sorted(lambda x: (x.sequence, x.id)):
    if r.button_id and not r.hide_button:
        say('  %4s  %-20s %s' % (r.sequence, r.button_id, r.updated_name))

say()
say('RESULT: %s' % ('ALL CHECKS PASSED' if not fails else '%s FAILED: %s' % (len(fails), fails)))

env.cr.rollback()
say('(rolled back - nothing was kept)')
open('/tmp/test_button_sync.txt', 'w').write('\n'.join(out) + '\n')
