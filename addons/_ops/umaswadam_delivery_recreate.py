# odoo shell script: recreate the "Delivery charge" zone delivery method on umaswadam when it is missing
# (it was deleted with the products on 23 Nov 2026; umaswadam_delivery creates it only on first install).
#
# Run it piped, with APPLY on the first line (False = dry run that rolls back):
#   { echo "APPLY = False"; cat umaswadam_delivery_recreate.py; } | ssh -i <key> <user>@<CONTAINER_HOST> \
#     'sudo docker exec -i umaswadam.vuf.qwiktech.io /opt/odoo/odoo-bin shell -c /etc/odoo/odoo-server.conf \
#      -d umaswadam.vuf.qwiktech.io --no-http'
# Dump the database first.
import traceback

try:
    APPLY
except NameError:
    APPLY = False

assert env.cr.dbname.startswith('umaswadam'), 'wrong database: %s' % env.cr.dbname
env = env(su=True)
ok = True


def check(cond, label):
    global ok
    print(('PASS ' if cond else 'FAIL ') + label)
    if not cond:
        ok = False


try:
    Carrier = env['delivery.carrier'].with_context(active_test=False)
    print('CARRIERS_BEFORE', Carrier.search([]).read(['name', 'delivery_type', 'active']))
    assert not Carrier.search([('delivery_type', '=', 'uma_zone')]), 'a zone method already exists, stopping'

    # Delivery product: a service, not sold on its own, no taxes (as the original "Standard delivery" product).
    Tmpl = env['product.template']
    vals = {
        'name': 'Delivery charge', 'type': 'service', 'sale_ok': False, 'purchase_ok': False,
        'list_price': 0.0, 'invoice_policy': 'order', 'default_code': 'Delivery_007',
    }
    for fname, fval in (('available_in_pos', False), ('is_published', False)):
        if fname in Tmpl._fields:
            vals[fname] = fval
    tmpl = Tmpl.create(vals)
    # hn_utility adds every store's default tax to a new product; the delivery product must have none.
    tmpl.write({'taxes_id': [(5, 0, 0)], 'supplier_taxes_id': [(5, 0, 0)]})

    carrier_vals = {
        'name': 'Delivery charge', 'sequence': 10, 'delivery_type': 'uma_zone',
        'product_id': tmpl.product_variant_id.id, 'is_published': True, 'uma_double_from_kg': 1.0,
        'uma_rate_same_city': 30.0, 'uma_rate_same_state': 35.0, 'uma_rate_other_state': 90.0,
    }
    if 'uma_same_city_districts' in env['delivery.carrier']._fields:  # umaswadam_delivery 18.0.1.1.0+
        carrier_vals['uma_same_city_districts'] = 'Ahmedabad'
    carrier = env['delivery.carrier'].create(carrier_vals)
    print('CREATED product', tmpl.id, 'carrier', carrier.id)

    env.invalidate_all()
    check(not tmpl.taxes_id and not tmpl.supplier_taxes_id, 'delivery product has no taxes')
    carts = env['sale.order'].search([('website_id', '!=', False), ('state', '=', 'draft')],
                                     order='write_date desc', limit=5)
    for order in carts:
        o = order.with_context(website_id=order.website_id.id)
        rate = carrier.rate_shipment(order) if order._has_deliverable_products() else {}
        print('CART', order.name, order.partner_shipping_id.zip, '| offered', o._get_delivery_methods().mapped('name'),
              '| rate', rate.get('price'))
    if carts:
        first = carts[0].with_context(website_id=carts[0].website_id.id)
        check(carrier in first._get_delivery_methods(), 'newest website cart is offered "Delivery charge"')
except Exception:
    traceback.print_exc()
    ok = False

if APPLY and ok:
    env.cr.commit()
    print('RESULT COMMITTED')
else:
    env.cr.rollback()
    print('RESULT ROLLED BACK (apply=%s, ok=%s)' % (APPLY, ok))
