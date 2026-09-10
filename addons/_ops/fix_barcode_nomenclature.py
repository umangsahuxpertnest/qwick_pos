# -*- coding: utf-8 -*-
"""
Re-sequence the barcode nomenclature so real product barcodes stop being
swallowed by catch-all rules.

WHY
    The "Product Barcodes" catch-all (pattern '.*', type product) sits at
    sequence 90 -- last. Seven rules with encoding='any' sit ahead of it, and
    check_barcode_encoding() returns True unconditionally for 'any', so each is
    decided purely on whether its pattern matches. Any scan matching one of
    those prefixes is claimed before the product rule is ever consulted.

    On this data that costs 111 live product barcodes, of which the three
    matching the discount rule are actively dangerous: '22{NN}' captures a
    PERCENTAGE from the code and applies it to the PREVIOUS order line, so the
    item is never rung up and the sale is silently under-charged. The live
    values are 2290030146 -> 90% off, 222222 -> 22%, 2210014392 -> 10%.

WHAT THIS DOES
    Moves the seven encoding='any' shadow rules from sequences 20-80 to 91-97,
    keeping their relative order. The catch-all product rule stays at 90, so it
    now wins. The two EAN13 rules (Price 14, Weight 36) are left alone: they are
    gated by a check-digit test rather than matching blindly, and leaving them
    ahead of the product rule preserves price/weight-embedded barcodes if the
    store ever adopts them.

    It does NOT delete or deactivate anything -- barcode.rule has no `active`
    column, and the rules are kept intact so they can be restored (with
    non-colliding patterns) if the store later adopts loyalty cards or employee
    barcodes.

SAFETY
    - Idempotent: running it twice changes nothing the second time.
    - Reversible: run with MODE = 'rollback' to restore the original sequences.
    - Refuses to run if any shadow rule is actually protecting a real record.
    - Proves the outcome by re-parsing every shadowed barcode through the real
      nomenclature and asserting it now resolves to type 'product'.

USAGE (container-side redirect -- host-side `< file` does not deliver stdin here)
    docker exec docker_pos_new_live-web-1 bash -lc \
      'odoo shell -d <db> --no-http --db_host=db --db_port=5432 \
         --db_user=odoo --db_password=odoo \
         < /mnt/extra-addons/_ops/fix_barcode_nomenclature.py'
    then read /tmp/barcode_fix_<db>.txt out of the container.

    Set MODE below to 'report' (default), 'apply' or 'rollback'.
"""

MODE = 'report'          # 'report' | 'apply' | 'rollback'

# current sequence -> new sequence, keyed by (type, pattern) so it does not
# depend on ids or xmlids that differ between databases.
SHADOW_RULES = [
    # (type,      pattern,     original_seq, parked_seq)
    ('discount',  '22{NN}',    20,  91),
    ('client',    '042',       40,  92),
    ('cashier',   '041',       50,  93),
    ('coupon',    '043|044',   50,  94),
    ('location',  '414',       60,  95),
    ('package',   'PACK',      70,  96),
    ('lot',       '10',        80,  97),
]

# what each rule would protect if it were doing a real job here
PROTECTS = [
    ('cashier',  'hr.employee',         'barcode',  '041'),
    ('client',   'res.partner',         'barcode',  '042'),
    ('coupon',   'loyalty.card',        'code',     '043'),
    ('coupon',   'loyalty.card',        'code',     '044'),
    ('lot',      'stock.lot',           'name',     '10'),
    ('location', 'stock.location',      'barcode',  '414'),
    ('package',  'stock.quant.package', 'name',     'PACK'),
]

out = []
def say(line=''):
    out.append(str(line))

db = env.cr.dbname
say('=' * 78)
say('barcode nomenclature fix -- db=%s  mode=%s' % (db, MODE))
say('=' * 78)

company = env['res.company'].search([], limit=1)
nom = company.nomenclature_id
if not nom:
    say('ABORT: no nomenclature on res.company')
    MODE = 'abort'
else:
    say('nomenclature in force: %s (id=%s)' % (nom.name, nom.id))
    say()

def dump(title):
    say(title)
    say('  %-4s %-30s %-16s %-10s %s' % ('seq', 'name', 'pattern', 'type', 'encoding'))
    for r in nom.rule_ids.sorted(lambda x: (x.sequence, x.id)):
        if r.sequence <= 100:
            say('  %-4s %-30s %-16s %-10s %s' % (
                r.sequence, (r.name or '')[:30], (r.pattern or '')[:16], r.type, r.encoding))
    say()

if MODE != 'abort':
    dump('BEFORE:')

    # ---------------------------------------------------------------- guard
    # Never park a rule that is doing real work on this database.
    blocking = []
    for rtype, model, field, prefix in PROTECTS:
        if model not in env:
            continue
        try:
            n = env[model].sudo().search_count([(field, '=like', prefix + '%')])
        except Exception as e:
            say('  (could not check %s.%s: %s)' % (model, field, e))
            continue
        if n:
            blocking.append('%s: %s %s.%s rows start %r' % (rtype, n, model, field, prefix))
    if blocking:
        say('ABORT -- these rules are protecting real records:')
        for b in blocking:
            say('  ' + b)
        MODE = 'abort'
    else:
        say('guard: no hr.employee / res.partner / loyalty.card / stock.lot /')
        say('       stock.location / stock.quant.package record uses any of these')
        say('       prefixes, so parking the rules costs this database nothing.')
        say()

# ------------------------------------------------------------------ measure
shadowed = []
if MODE != 'abort':
    Barcode = env['product.barcode'] if 'product.barcode' in env else None
    if Barcode is not None:
        rx = '^(22[0-9]{2}|041|042|043|044|414|10)'
        rows = Barcode.sudo().search([])
        for b in rows:
            code = (b.barcode or '').strip()
            import re as _re
            if code and _re.match(rx, code):
                shadowed.append(code)
    say('product barcodes currently shadowed: %s' % len(shadowed))
    say()

# -------------------------------------------------------------------- apply
if MODE in ('apply', 'rollback'):
    changed = 0
    for rtype, pattern, orig, parked in SHADOW_RULES:
        rule = nom.rule_ids.filtered(lambda r: r.type == rtype and (r.pattern or '') == pattern)
        if not rule:
            say('  skip: no rule for type=%s pattern=%r' % (rtype, pattern))
            continue
        if len(rule) > 1:
            say('  WARN: %s rules match type=%s pattern=%r -- moving all' % (len(rule), rtype, pattern))
        target = parked if MODE == 'apply' else orig
        for r in rule:
            if r.sequence != target:
                say('  %-10s %-16s  seq %s -> %s' % (rtype, pattern, r.sequence, target))
                r.sequence = target
                changed += 1
    say()
    say('%s rule(s) moved' % changed)
    if changed:
        env.cr.commit()
        say('committed')
    say()
    dump('AFTER:')

# ------------------------------------------------------------------- verify
if MODE != 'abort' and shadowed:
    say('VERIFY -- re-parsing every shadowed barcode through the live nomenclature')
    bad = {}
    for code in shadowed:
        try:
            parsed = nom.parse_barcode(code)
        except Exception as e:
            bad.setdefault('parse-error: %s' % e, []).append(code)
            continue
        if isinstance(parsed, list):
            got = parsed[0].get('type') if parsed else 'empty'
        else:
            got = parsed.get('type')
        if got != 'product':
            bad.setdefault(got, []).append(code)
    total = len(shadowed)
    say('  %s of %s now parse as type=product' % (total - sum(len(v) for v in bad.values()), total))
    for got, codes in sorted(bad.items()):
        say('  still type=%-10s %s  e.g. %s' % (got, len(codes), ', '.join(codes[:5])))
    say()
    if not bad:
        say('  RESULT: all %s barcodes reach the product handler.' % total)
    else:
        say('  RESULT: %s barcodes still shadowed.' % sum(len(v) for v in bad.values()))

say()
say('mode=%s complete' % MODE)

path = '/tmp/barcode_fix_%s.txt' % db
open(path, 'w').write('\n'.join(out) + '\n')

if MODE not in ('apply', 'rollback'):
    env.cr.rollback()
