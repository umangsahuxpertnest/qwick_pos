# odoo shell script: set the umaswadam "Delivery charge" rates (client, 2026-12-23):
#   Ahmedabad (same city)      Rs 30 under 1 kg, Rs 60 from 1 kg
#   rest of Gujarat            Rs 35 under 1 kg, Rs 70 from 1 kg
#   rest of India              Rs 90 under 1 kg, Rs 180 from 1 kg
# The doubling from 1 kg is umaswadam_delivery 18.0.1.2.0 (field uma_double_from_kg): upgrade it first.
#
# Run it piped, with APPLY on the first line (False = dry run that rolls back):
#   { echo "APPLY = False"; cat umaswadam_delivery_rates.py; } | ssh -i <key> <user>@<CONTAINER_HOST> \
#     'sudo docker exec -i umaswadam.vuf.qwiktech.io /opt/odoo/odoo-bin shell -c /etc/odoo/odoo-server.conf \
#      -d umaswadam.vuf.qwiktech.io --no-http'
# Dump the database first.
try:
    APPLY
except NameError:
    APPLY = False

assert env.cr.dbname.startswith('umaswadam'), 'wrong database: %s' % env.cr.dbname
env = env(su=True)
RATES = {'uma_rate_same_city': 30.0, 'uma_rate_same_state': 35.0, 'uma_rate_other_state': 90.0}
FIELDS = list(RATES) + ['uma_double_from_kg', 'uma_same_city_districts', 'is_published']
ok = True


def check(cond, label):
    global ok
    print(('PASS ' if cond else 'FAIL ') + label)
    ok = ok and bool(cond)


Carrier = env['delivery.carrier']
check('uma_double_from_kg' in Carrier._fields, 'umaswadam_delivery 18.0.1.2.0 is installed (doubling field exists)')
carriers = Carrier.search([('delivery_type', '=', 'uma_zone')])
check(len(carriers) == 1, 'exactly one zone-charge method (found %d)' % len(carriers))
for carrier in carriers:
    print('BEFORE', carrier.id, carrier.name, carrier.read(FIELDS)[0])
    carrier.write(RATES)
    print('AFTER ', carrier.id, carrier.name, carrier.read(FIELDS)[0])
    check(carrier.uma_double_from_kg == 1.0, 'doubles from 1 kg')
    for zone, light, heavy in (('same_city', 30, 60), ('same_state', 35, 70), ('other_state', 90, 180)):
        price = carrier._uma_zone_price(zone)
        check(price * carrier._uma_weight_factor(0.75) == light and price * carrier._uma_weight_factor(1.0) == heavy,
              '%s: Rs %s under 1 kg, Rs %s from 1 kg' % (zone, light, heavy))

if APPLY and ok:
    env.cr.commit()
    print('RESULT COMMITTED')
else:
    env.cr.rollback()
    print('RESULT ROLLED BACK (apply=%s, ok=%s)' % (APPLY, ok))
