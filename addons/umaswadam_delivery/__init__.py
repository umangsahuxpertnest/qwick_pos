# -*- coding: utf-8 -*-
from . import controllers
from . import models


def _post_init_hook(env):
    """First install: create the 'Delivery charge' method on the existing 'Standard delivery' service product."""
    Carrier = env['delivery.carrier']
    if Carrier.search([('delivery_type', '=', 'uma_zone')], limit=1):
        return
    product = env['product.product'].search([('name', '=', 'Standard delivery')], limit=1)
    if not product:
        return
    Carrier.create({
        'name': 'Delivery charge',
        'delivery_type': 'uma_zone',
        'product_id': product.id,
        'is_published': True,
    })
