import logging

from odoo import api, models
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)

# Models loaded on every POS open whose payload does not depend on the session,
# the cashier or the moment, and which are big enough to be worth caching.
# ``product.product`` is not here: it caches itself, because it has to strip the
# products pulled in by the current session's draft orders first.
CACHED_MODELS = ('product.barcode',)

# bi_multi_barcode_for_pos loads every barcode row with seven fields; the POS
# front end only ever reads three of them, and there are ~2.5 barcodes per
# product, so the unread ones cost more in the browser than the products do.
# Emptied by setting pos_fast_open.trim_fields to False.
TRIMMED_FIELDS = {
    'product.barcode': ('id', 'barcode', 'product_id', 'packaging_id'),
}


class PosSession(models.Model):
    _inherit = 'pos.session'

    def load_data(self, models_to_load, only_data=False):
        """Same loop as point_of_sale, with a cache lookup per model.

        Kept as a copy rather than a hook because ``load_data`` builds its
        response dict locally and offers no place to inject one.
        """
        response = {}
        response['pos.session'] = self._load_pos_data(response)
        self._load_pos_data_relations('pos.session', response)

        # dict.fromkeys: modules append to the model list without checking, so a
        # model can appear several times and be loaded (and shipped) once per
        # occurrence - product.packaging is in there three times on this build.
        # De-duplicating has to happen here rather than in an override of
        # _load_pos_data_models, which modules loaded later would just append to.
        for model in dict.fromkeys(self._load_pos_data_models(self.config_id.id)):
            if models_to_load and model not in models_to_load:
                continue

            try:
                response[model] = self._pos_fast_open_load(model, response)
            except AccessError as e:
                response[model] = {
                    'data': [],
                    'fields': self.env[model]._load_pos_data_fields(
                        response['pos.config']['data'][0]['id']),
                    'error': e.args[0],
                }

            if not only_data:
                self._load_pos_data_relations(model, response)

        return response

    def _pos_fast_open_load(self, model, response):
        Model = self.env[model]
        cache = self.env['pos.load.cache']
        # pos.config carries the key this cache is filed under, so without it
        # (a caller asking for a subset of the models) there is nothing to look up
        if (model not in CACHED_MODELS or not cache._enabled()
                or not (response.get('pos.config') or {}).get('data')):
            return self._pos_fast_open_trim(model, Model._load_pos_data(response))

        config_id = response['pos.config']['data'][0]['id']
        config = self.env['pos.config'].browse(config_id)
        # the *effective* field list goes into the key, so flipping the trim
        # setting invalidates the blob instead of replaying a trimmed one
        fingerprint = cache._fingerprint(
            model, config,
            self._pos_fast_open_kept_fields(model, Model._load_pos_data_fields(config_id)))

        payload = cache._read(model, config_id, fingerprint)
        if payload is None:
            payload = self._pos_fast_open_trim(model, Model._load_pos_data(response))
            cache._write(model, config_id, fingerprint, payload)
        return payload

    def _pos_fast_open_kept_fields(self, model, field_names):
        keep = TRIMMED_FIELDS.get(model)
        param = self.env['ir.config_parameter'].sudo().get_param('pos_fast_open.trim_fields', 'True')
        if not keep or param in ('False', 'false', '0', ''):
            return list(field_names)
        return [name for name in field_names if name in keep]

    def _pos_fast_open_trim(self, model, payload):
        """Drop fields the POS front end never reads from a loaded payload."""
        field_names = payload.get('fields') or []
        kept = self._pos_fast_open_kept_fields(model, field_names)
        if len(kept) == len(field_names):
            return payload

        keep = set(kept)
        return dict(
            payload,
            fields=kept,
            data=[{name: value for name, value in record.items() if name in keep or name == 'id'}
                  for record in payload.get('data') or []],
        )

    @api.model
    def _pos_fast_open_prewarm(self):
        """Rebuild stale caches in the background so a cashier never pays for
        the rebuild that a price change triggered."""
        cache = self.env['pos.load.cache']
        if not cache._enabled():
            return
        param = self.env['ir.config_parameter'].sudo().get_param('pos_fast_open.prewarm', 'True')
        if param in ('False', 'false', '0', ''):
            return

        for config in self.env['pos.config'].search([]):
            # Build with the rights of a cashier who actually opens this POS, so
            # the blob is the one they would have built themselves.
            session = self.search(
                [('config_id', '=', config.id), ('user_id.active', '=', True)],
                order='id desc', limit=1)
            if not session:
                continue
            builder = session.with_user(session.user_id).with_company(config.company_id)

            product = builder.env['product.product']
            fingerprint = cache._fingerprint(
                'product.product', config, product._load_pos_data_fields(config.id))
            if cache._is_fresh('product.product', config.id, fingerprint):
                continue

            try:
                # A real load_data rather than a hand-made stub: other modules
                # hook these loaders and read parts of the response a stub does
                # not have (pos_loyalty wants pos.session, for one).
                builder.load_data([])
                self.env.cr.commit()
                _logger.info('POS Fast Open: rebuilt cache for %s', config.display_name)
            except Exception:
                self.env.cr.rollback()
                _logger.warning('POS Fast Open: prewarm failed for %s',
                                config.display_name, exc_info=True)
