import gzip
import hashlib
import json
import logging

from odoo import api, fields, models
from odoo.tools import SQL, json_default

_logger = logging.getLogger(__name__)

# For every cached payload, the models whose tables decide whether the cached
# blob is still current. A row added, written or removed in any of them changes
# the fingerprint and the payload is rebuilt on the next POS open.
TRACKED_MODELS = {
    'product.product': (
        'product.product',
        'product.template',
        'product.packaging',
        'product.tag',
        'account.tax',
    ),
    'product.barcode': (
        'product.barcode',
        'product.product',
    ),
}

# Fields shipped on every one of the ~7 200 products that nothing on the client
# ever reads. Each one costs its value plus its name on every row, and one more
# property to build on every product record in the browser.
#
# Established 2026-08-24 by grepping the field name across every file in
# point_of_sale._assets_pos - core `odoo/addons/*/static/src` plus every
# `addons/*/static/src` here - and checking the state of whatever module did
# match. Re-run that grep before adding to this list.
#
#   invoice_policy       no match anywhere, core or custom
#   cal_pack_price       declared by product_bundle_all, read by nothing
#   service_tracking     only pos_event / event_sale / event_booth_sale, all uninstalled
#   product_tag_ids      no match anywhere
#   all_product_tag_ids  only website_sale, which is not in the POS bundle
#
# Deliberately NOT dropped, though they look unused from the POS:
#   self_order_available  pos_self_order is installed and its overrides/ files
#                         are part of the POS bundle
#   optional_product_ids  pos_self_order_sale is installed
#   display_name          duplicates `name` byte for byte on this database, but
#                         the POS reads display_name directly - dropping it is a
#                         behaviour change, not a trim
#
# Emptied by setting pos_fast_open.drop_product_fields to False.
DROPPED_PRODUCT_FIELDS = (
    'invoice_policy',
    'cal_pack_price',
    'service_tracking',
    'product_tag_ids',
    'all_product_tag_ids',
)


class PosLoadCache(models.AbstractModel):
    """Compressed store for the parts of the POS payload that are identical for
    every cashier, every session and every open."""

    _name = 'pos.load.cache'
    _description = 'POS Session Payload Cache'

    @api.model
    def _enabled(self):
        param = self.env['ir.config_parameter'].sudo().get_param('pos_fast_open.enabled', 'True')
        return param not in ('False', 'false', '0', '')

    @api.model
    def _dropped_product_fields(self):
        param = self.env['ir.config_parameter'].sudo().get_param(
            'pos_fast_open.drop_product_fields', 'True')
        if param in ('False', 'false', '0', ''):
            return ()
        return DROPPED_PRODUCT_FIELDS

    @api.model
    def _drop_fields(self, records, dropped):
        """Strip `dropped` from every record dict, in place."""
        if dropped:
            for record in records:
                for name in dropped:
                    record.pop(name, None)
        return records

    @api.model
    def _attachment_name(self, key, config_id):
        return 'pos_fast_open:%s:%s' % (key, config_id)

    @api.model
    def _attachments(self, key, config_id):
        return self.env['ir.attachment'].sudo().search(
            [('name', '=', self._attachment_name(key, config_id)),
             ('res_model', '=', 'pos.config'),
             ('res_id', '=', config_id)],
            order='id desc',
        )

    @api.model
    def _table_stats(self, key):
        """Row count and latest write_date of every table the payload is built
        from, as one string. Models that are not installed are skipped, so the
        same code runs on databases where the optional modules are absent."""
        parts = []
        for model_name in TRACKED_MODELS.get(key, ()):
            if model_name not in self.env:
                continue
            table = self.env[model_name]._table
            try:
                # a savepoint, not a bare try: a failed statement poisons the
                # cursor, and this runs inside the POS request's transaction
                with self.env.cr.savepoint():
                    self.env.cr.execute(SQL(
                        "SELECT count(*), max(write_date) FROM %s", SQL.identifier(table),
                    ))
                    count, last_write = self.env.cr.fetchone()
            except Exception:  # missing table / no write_date column
                _logger.warning('POS Fast Open: cannot fingerprint %s', model_name, exc_info=True)
                continue
            parts.append('%s=%s@%s' % (model_name, count, last_write))
        return ';'.join(parts)

    @api.model
    def _fingerprint(self, key, config, field_names):
        """Everything the cached payload depends on, hashed. Deliberately
        includes the field list so that installing or upgrading a module that
        adds a POS field invalidates the cache without any manual step."""
        icp = self.env['ir.config_parameter'].sudo()
        # Deliberately NOT config.write_date: opening the POS writes pos.config
        # itself, so keying on it would make every open invalidate the next one.
        # What the payload actually depends on is the product domain and limit.
        try:
            domain = str(config._get_available_product_domain())
        except Exception:
            domain = str(config.iface_available_categ_ids.ids)
        parts = [
            key,
            str(config.id),
            domain,
            str(config.company_id.id),
            str(config.currency_id.id),
            ','.join(sorted(field_names)),
            icp.get_param('point_of_sale.limited_product_count', ''),
            icp.get_param('pos_fast_open.cache_version', '1'),
            self._table_stats(key),
        ]
        # _process_pos_ui_product_product converts prices at today's rate when
        # the POS runs in another currency, so the day is part of the key too.
        if config.currency_id != config.company_id.currency_id:
            parts.append(str(fields.Date.today()))
        return hashlib.sha1('|'.join(parts).encode()).hexdigest()

    @api.model
    def _is_fresh(self, key, config_id, fingerprint):
        attachment = self._attachments(key, config_id)[:1]
        return bool(attachment) and attachment.description == fingerprint

    @api.model
    def _read(self, key, config_id, fingerprint):
        attachment = self._attachments(key, config_id)[:1]
        if not attachment or attachment.description != fingerprint:
            return None
        try:
            # .raw can raise when the filestore file went missing, which does
            # happen on this deployment - fall through and rebuild
            payload = json.loads(gzip.decompress(attachment.raw))
            if not isinstance(payload, dict) or 'data' not in payload:
                raise ValueError('malformed cached payload')
            return payload
        except Exception:
            _logger.warning('POS Fast Open: unreadable cache %s, rebuilding',
                            self._attachment_name(key, config_id), exc_info=True)
            return None

    @api.model
    def _write(self, key, config_id, fingerprint, payload):
        # json_default is what Odoo's own RPC layer uses, so a cached
        # payload serialises byte for byte like a freshly built one.
        try:
            blob = gzip.compress(
                json.dumps(payload, default=json_default).encode(), 6)
        except Exception:
            _logger.warning('POS Fast Open: could not serialise %s payload', key, exc_info=True)
            return
        name = self._attachment_name(key, config_id)
        attachments = self._attachments(key, config_id)
        vals = {
            'raw': blob,
            'description': fingerprint,
            'mimetype': 'application/gzip',
        }
        try:
            # storing the cache must never be able to break the POS open that
            # happens to be the one paying for the rebuild
            with self.env.cr.savepoint():
                if attachments:
                    attachments[:1].write(vals)
                    # a concurrent rebuild can leave a second row behind
                    attachments[1:].unlink()
                else:
                    self.env['ir.attachment'].sudo().create(dict(
                        vals, name=name, res_model='pos.config', res_id=config_id))
        except Exception:
            _logger.warning('POS Fast Open: could not store %s payload', key, exc_info=True)

    @api.model
    def _invalidate(self, key=None, config_id=None):
        domain = [('name', 'like', 'pos_fast_open:%'), ('res_model', '=', 'pos.config')]
        if key and config_id:
            domain = [('name', '=', self._attachment_name(key, config_id))]
        self.env['ir.attachment'].sudo().search(domain).unlink()
