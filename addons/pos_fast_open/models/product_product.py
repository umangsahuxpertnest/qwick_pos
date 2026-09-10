import logging

from odoo import models

_logger = logging.getLogger(__name__)


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def _load_pos_data(self, data):
        """Serve the catalogue from a cached blob.

        The expensive part of opening the POS is this method: reading ~40
        fields off every sellable product through the ORM costs ~9s on 7 000
        products, against 0.07s for the same rows in plain SQL. The result is
        identical for every session though, so it is built once and replayed
        until a product, template, packaging or tax changes.
        """
        cache = self.env['pos.load.cache']
        if not cache._enabled():
            return super()._load_pos_data(data)

        config_id = data['pos.config']['data'][0]['id']
        config = self.env['pos.config'].browse(config_id)
        dropped = set(cache._dropped_product_fields())
        # The *effective* field list goes into the key, so flipping
        # pos_fast_open.drop_product_fields invalidates the blob instead of
        # replaying one built under the other setting.
        effective = [name for name in dict.fromkeys(self._load_pos_data_fields(config_id))
                     if name not in dropped]
        fingerprint = cache._fingerprint('product.product', config, effective)

        # Products only referenced by the draft orders of *this* session must
        # not end up in the shared blob, so they are added back afterwards.
        order_lines = (data.get('pos.order.line') or {}).get('data') or []
        payload = cache._read('product.product', config_id, fingerprint)

        if payload is None:
            base = dict(data)
            if order_lines:
                base['pos.order.line'] = dict(data['pos.order.line'], data=[])
            result = super()._load_pos_data(base)
            payload = {
                'data': cache._drop_fields(result['data'], dropped),
                'fields': [name for name in result['fields'] if name not in dropped],
                'default_values': data['pos.config']['data'][0].get('_product_default_values'),
            }
            cache._write('product.product', config_id, fingerprint, payload)

        data['pos.config']['data'][0]['_product_default_values'] = payload.get('default_values')

        products = payload['data']
        if order_lines:
            # whatever _add_missing_products appends comes straight from the ORM
            # with the full field set, so it needs the same treatment
            appended_from = len(products)
            self._add_missing_products(products, config_id, data)
            cache._drop_fields(products[appended_from:], dropped)
        return {'data': products, 'fields': payload.get('fields') or []}
