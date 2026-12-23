# odoo shell script: give umaswadam's products a Weight (kg) so the delivery rule "an order of 1 kg or more pays
# double" (umaswadam_delivery 18.0.1.2.0) can see order weights. Until then every product weighs 0 and every
# order pays the single charge.
#
# Only goods products whose Weight is still 0 are changed. The weight comes from the sticker's Net quantity
# (umaswadam_product_label: 250 g -> 0.25 kg, 1 kg -> 1, 500 ml -> 0.5 as for water), or else from the pack size in
# the name ("Potato Chips - 200g"). A product with neither is listed and left at 0. A product whose Net quantity
# and name disagree is listed; the Net quantity wins.
#
# Run it piped, with APPLY on the first line (False = dry run that rolls back):
#   { echo "APPLY = False"; cat umaswadam_fill_weights.py; } | ssh -i <key> <user>@<CONTAINER_HOST> \
#     'sudo docker exec -i umaswadam.vuf.qwiktech.io /opt/odoo/odoo-bin shell -c /etc/odoo/odoo-server.conf \
#      -d umaswadam.vuf.qwiktech.io --no-http'
# Dump the database first.
import re

try:
    APPLY
except NameError:
    APPLY = False

assert env.cr.dbname.startswith('umaswadam'), 'wrong database: %s' % env.cr.dbname
env = env(su=True)

TO_KG = {'g': 0.001, 'gm': 0.001, 'gms': 0.001, 'gram': 0.001, 'grams': 0.001, 'kg': 1.0, 'kgs': 1.0,
         'ml': 0.001, 'l': 1.0, 'ltr': 1.0, 'litre': 1.0, 'liter': 1.0}
NAME_SIZE = re.compile(r'(\d+(?:\.\d+)?)\s*(kgs?|gms?|grams?|g|ml|ltr|litre|liter|l)\b', re.IGNORECASE)


def from_net(template):
    qty = template['uma_net_qty'] if 'uma_net_qty' in template._fields else 0.0
    if not qty or qty <= 0:
        return None
    return round(qty * TO_KG[template.uma_net_uom or 'g'], 3)


def from_name(name):
    found = NAME_SIZE.findall(name or '')
    if not found:
        return None
    number, unit = found[-1]
    return round(float(number) * TO_KG[unit.lower()], 3)


Product = env['product.product']
products = Product.search([('type', '=', 'consu'), ('weight', '=', 0)], order='id')
print('GOODS WITH NO WEIGHT', len(products), 'of', Product.search_count([('type', '=', 'consu')]))

changed, missing, disagree = [], [], []
for product in products:
    tmpl = product.product_tmpl_id
    net, named = from_net(tmpl), from_name(product.display_name)
    if net and named and abs(net - named) > 0.0005:
        disagree.append((product.id, product.display_name, net, named))
    weight = net or named
    if not weight:
        missing.append((product.id, product.display_name, tmpl.is_published))
        continue
    changed.append((product.id, product.display_name, weight, 'net qty' if net else 'name', tmpl.is_published))
    product.weight = weight

for pid, name, weight, source, published in changed:
    print('SET   %5d  %-45s %6.3f kg  from %-7s %s' % (pid, name[:45], weight, source,
                                                     'published' if published else ''))
for pid, name, net, named in disagree:
    print('CHECK %5d  %-45s net qty %.3f kg, name %.3f kg (net qty used)' % (pid, name[:45], net, named))
for pid, name, published in missing:
    print('LEFT  %5d  %-45s no net quantity or pack size in the name %s' % (pid, name[:45],
                                                                         '(published)' if published else ''))
print('SUMMARY set %d, left at 0: %d, to check: %d' % (len(changed), len(missing), len(disagree)))

if APPLY:
    env.cr.commit()
    print('COMMITTED')
else:
    env.cr.rollback()
    print('DRY RUN, rolled back')
