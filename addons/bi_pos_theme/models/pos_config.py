from odoo import fields, models, api, _
import base64
import base64, os
import csv
from io import StringIO
import logging
from odoo.exceptions import UserError, ValidationError
import os
_logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# The button catalog, server side.
#
# This is the seeding half of static/src/app/button_catalog.js and MUST stay in
# step with it: the ids here are the ids the browser matches on, and a row whose
# button_id is not in the JS catalog will simply never find a tile. The two
# halves are separate because they answer different questions -- Python decides
# what rows a register starts with, JS decides which handler a tile is and what
# it falls back to when there is no row at all. `addons/_ops/check_button_catalog.py`
# diffs them.
#
# `in_more` False is the shortlist that renders on the main pad out of the box:
# six actions for a counter that scans barcodes all day. Everything else is one
# tap away in the More sheet, and any of it can be promoted per register.
#
#   (button_id, default label, colour, sequence, in_more, logo file)
# ---------------------------------------------------------------------------
QP_BUTTON_CATALOG = [
    ('check-age',          'Check Age',          '#B26A00',  10, False, 'age-check.png'),
    ('qwik-item',          'Qwik Item',          '#0B69C7',  20, False, 'qwikitem.png'),
    ('product-list',       'Product List',       '#4A5259',  30, False, 'product-list.png'),
    ('reprint-receipt',    'Reprint Receipt',    '#4A5259',  40, False, 'reprint.png'),
    ('void-item',          'Void Item',          '#C42B3A',  50, False, 'void-item.png'),
    ('void-sales',         'Void Sales',         '#C42B3A',  60, False, 'void-sale.png'),

    ('discount',           'Discount',           '#0F7C8C', 200, True,  'discount.png'),
    ('refund',             'Refund',             '#C42B3A', 210, True,  'refund.png'),
    ('clear-all',          'Clear All',          '#C42B3A', 220, True,  None),
    ('reserve-order',      'Reserve Order',      '#0B69C7', 230, True,  'order-reserve.png'),
    ('quotation-order',    'Quotation/Order',    '#0B69C7', 240, True,  'order.png'),
    ('in-house',           'In House',           '#0F7C8C', 250, True,  'in-house.png'),
    ('split-bill',         'Split',              '#4A5259', 260, True,  None),
    ('transfer-order',     'Transfer / Merge',   '#4A5259', 261, True,  None),
    ('edit-order-name',    'Edit Order Name',    '#4A5259', 262, True,  None),
    ('print-bill',         'Bill',               '#4A5259', 263, True,  None),
    ('table-guests',       'Guests',             '#4A5259', 264, True,  None),
    ('takeaway',           'Takeaway',           '#4A5259', 265, True,  None),
    ('order-summary',      'Order Summary',      '#4A5259', 266, True,  None),

    ('at-case',            'At Case',            '#0F7C8C', 300, True,  'at-case.png'),
    ('reserve-product',    'Reserve Product',    '#0B69C7', 310, True,  'product-reserve.png'),
    ('unreserve-product',  'Unreserve Product',  '#C2610C', 320, True,  'product-unreserve.png'),

    ('pricelist',          'Pricelist',          '#5B34B3', 400, True,  'price-list.png'),
    ('tax',                'Tax',                '#0F7C8C', 410, True,  'tax.png'),

    ('valor-terminal',     'Valor Terminal',     '#2B3238', 500, True,  None),
    ('split-new',          'EBT',                '#0B69C7', 510, True,  'EBT.png'),
    ('on-account',         'On Account',         '#4A5259', 520, True,  None),

    ('ewallet',            'eWallet',            '#5B34B3', 600, True,  'wallet.png'),
    ('enter-code',         'Enter Code',         '#0F7C8C', 610, True,  'coupon.png'),
    ('reward',             'Reward',             '#B26A00', 620, True,  'reward.png'),
    ('reset-programs',     'Reset Programs',     '#4A5259', 630, True,  None),

    ('cash-in-out',        'Cash In/Out',        '#B26A00', 700, True,  'at-case.png'),
    ('cash-in',            'Put Money In',       '#1E7E34', 710, True,  'money-in.png'),
    ('cash-out',           'Take Money Out',     '#C2610C', 720, True,  'money-out.png'),
    ('cash-statement',     'Cash Statement',     '#4A5259', 730, True,  None),

    ('shift-report',       'Shift Report',       '#2B3238', 800, True,  'shift.png'),
    ('daily-sales-report', 'Daily Sales Report', '#4A5259', 810, True,  'daily_sales_report.png'),

    ('refresh',            'Refresh',            '#08805F', 900, True,  'refresh.png'),
    ('short-key',          'Short Key',          '#4A5259', 910, True,  None),
    ('save-order',         'Save Order',         '#4A5259', 920, True,  None),
]

# Captions the old seed created rows for that were never part of this pad at
# all: Customer is the cart toolbar's partner button and Payment is the
# actionpad, neither of which lives in the control-button grid. The rows have
# never done anything; they are dropped on sync so UI Button Settings stops
# offering two switches that are not wired to anything.
QP_RETIRED_NAMES = {'Customer', 'Payment'}

# Captions rows were keyed on before button_id existed, mapped onto the stable
# id. Mirrors QP_LEGACY_NAMES in button_catalog.js. Several captions collapse
# onto one id on purpose -- 'General (USD)' and 'Default (USD)' were both the
# pricelist tile, named after whichever pricelist happened to be active when the
# row was written.
QP_LEGACY_NAMES = {
    'Check Age': 'check-age',
    'Qwik Item': 'qwik-item',
    'Product List': 'product-list',
    'Reprint Receipt': 'reprint-receipt',
    'Void Item': 'void-item',
    'Void Sales': 'void-sales',
    'Discount': 'discount',
    'Refund': 'refund',
    'Clear All': 'clear-all',
    'Reserve Order': 'reserve-order',
    'Quotation/Order': 'quotation-order',
    'In House': 'in-house',
    'At Case': 'at-case',
    'Reserve Product': 'reserve-product',
    'Unreserved Product': 'unreserve-product',
    'Unreserve Product': 'unreserve-product',
    'Pricelist': 'pricelist',
    'General (USD)': 'pricelist',
    'Default (USD)': 'pricelist',
    'Tax': 'tax',
    'Valor Terminal': 'valor-terminal',
    'Split new': 'split-new',
    'eWallet': 'ewallet',
    'Enter Code': 'enter-code',
    'Reward': 'reward',
    'Cash In/Out': 'cash-in-out',
    'Put Money In': 'cash-in',
    'Take Money Out': 'cash-out',
    'Shift Report': 'shift-report',
    'Daily Sales Report': 'daily-sales-report',
    'Refresh': 'refresh',
}

class ProductCategory(models.Model):
    _inherit = 'product.category'

    qwik_items = fields.Boolean(string='Qwik Items', default=False)


class PosCategory(models.Model):
    _inherit = 'pos.category'

    qwik_items = fields.Boolean(string='Qwik Items', default=False)

    @api.model
    def _load_pos_data_fields(self, config_id):
        fields = super()._load_pos_data_fields(config_id)
        if 'qwik_items' not in fields:
            fields.append('qwik_items')
        return fields


class POSConfig(models.Model):
    _inherit = 'pos.config'

    ui_label_csv = fields.Binary(string="UI Label Mapping CSV")
    ui_label_csv_filename = fields.Char("CSV Filename")
    original_name = fields.Char(string='Original Name')
    update_name = fields.Char(string='Update Name')
    button_mapping_ids = fields.One2many('pos.button.mapping', 'config_id', string='Button Mappings')

    def _setup_default_payment_method(self):
        """Create journal, payment method, and settings if not already present"""
        for rec in self:
            # Journal
            journal = self.env['account.journal'].search([
                ('name', '=', rec.name + '-Cash'),
                ('type', '=', 'cash')
            ], limit=1)
            if not journal:
                journal = self.env['account.journal'].create({
                    'name': rec.name + '-Cash',
                    'type': 'cash',
                })

            # Payment Method
            pos_payment = self.env['pos.payment.method'].search([
                ('name', '=', rec.name + '-Cash'),
                ('journal_id', '=', journal.id)
            ], limit=1)
            if not pos_payment:
                pos_payment = self.env['pos.payment.method'].create({
                    'name': rec.name + '-Cash',
                    'journal_id': journal.id,
                })

            # Link to POS Config if missing
            if pos_payment not in rec.payment_method_ids:
                rec.payment_method_ids = [(4, pos_payment.id)]

            # Config Settings (create only once)
            settings = self.env['res.config.settings'].search([
                ('pos_config_id', '=', rec.id)
            ], limit=1)
            if not settings:
                settings = self.env['res.config.settings'].create({
                    'pos_config_id': rec.id,
                })
            settings.pos_allow_posted_session_report = True
            settings.pos_enable_session_report = True


    def get_ui_label_map(self):
        mapping = {}
        if self.ui_label_csv:
            try:
                content = base64.b64decode(self.ui_label_csv).decode('utf-8')
                reader = csv.reader(StringIO(content))
                next(reader)  # skip header
                for row in reader:
                    if len(row) >= 2:
                        original, updated = row[0].strip(), row[1].strip()
                        mapping[original] = updated
            except Exception as e:
                _logger.warning("Failed to parse label CSV: %s", e)
        return mapping

    def _get_pos_ui_data(self):
        res = super()._get_pos_ui_data()
        res['ui_label_map'] = self.get_ui_label_map()
        return res

    @api.model_create_multi
    def create(self, vals_list):
        companies = super().create(vals_list)
        for company in companies:

            company._create_default_button_map()
            company._setup_default_payment_method()
        return companies

    # ------------------------------------------------------------------
    # Button catalog
    #
    # `_create_default_button_map` used to hold the catalog inline and key every
    # row on the caption the button shipped with, which is why editing
    # 'Product List ' (trailing space) did nothing while 'Product List' worked:
    # two rows, one key, last one wins. Rows are keyed on `button_id` now -- the
    # same stable id static/src/app/button_catalog.js stamps onto the template --
    # and seeding, repairing and upgrading a register all go through the one
    # method below.
    # ------------------------------------------------------------------

    def _create_default_button_map(self):
        """Seed a brand-new register with the full catalog."""
        self.button_mapping_ids.unlink()
        self._qp_sync_button_catalog(reset_placement=True)

    def action_qp_sync_button_catalog(self):
        """`Restore default layout` on the UI Button Settings page."""
        self._qp_sync_button_catalog(reset_placement=True)
        return True

    def action_qp_add_missing_buttons(self):
        """Create rows for catalog buttons this register has none for, and leave
        every existing row exactly as the user configured it."""
        self._qp_sync_button_catalog(reset_placement=False)
        return True

    def _qp_load_button_logo(self, filename):
        """The seeded artwork, read off disk as base64 for a Binary field."""
        if not filename:
            return False
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'static', 'image', filename,
        )
        if not os.path.exists(path):
            _logger.warning("bi_pos_theme: button logo not found, skipping: %s", path)
            return False
        try:
            with open(path, 'rb') as f:
                return base64.b64encode(f.read())
        except Exception as e:  # noqa: BLE001 - artwork is decoration, never fatal
            _logger.error("bi_pos_theme: could not read button logo %s: %s", filename, e)
            return False

    def _qp_sync_button_catalog(self, reset_placement=False):
        """Bring this register's button rows in line with the catalog.

        Runs in four passes, in this order for a reason:

          1. Resolve. Every row predating `button_id` is keyed on the caption its
             button shipped with, so group rows by the stable id those captions
             resolve to. Doing this first is what lets an upgraded register keep
             the labels, colours and artwork someone configured instead of being
             handed a fresh set.
          2. Merge. Where a group holds more than one row, one of them is the
             duplicate this model has always been able to produce -- 'Product
             List' and 'Product List ' differ by a space and collapse to one key,
             and 'Pricelist', 'General (USD)' and 'Default (USD)' were three rows
             for one button, named after whichever pricelist was active when each
             was written. Keep the row that is actually named after the button,
             give it any artwork the losers held, and drop them.
          3. Retire. Rows for buttons that were never in this grid.
          4. Fill. Create a row for every catalog entry still without one.

        `reset_placement` additionally rewrites `sequence`/`hide_button` from the
        catalog. That is the whole point of the six-tile pad, so it is what an
        install and an explicit "restore default layout" do -- but it discards a
        deliberate arrangement, so adding newly-shipped buttons does not.
        """
        Mapping = self.env['pos.button.mapping']
        catalog = {row[0]: row for row in QP_BUTTON_CATALOG}

        for cfg in self:
            rows = cfg.button_mapping_ids.sorted(lambda r: (r.sequence, r.id))

            # 1. resolve
            groups = {}
            retired = Mapping.browse()
            for row in rows:
                bid = (row.button_id or '').strip() or QP_LEGACY_NAMES.get((row.original_name or '').strip())
                if bid:
                    groups.setdefault(bid, []).append(row)
                elif (row.original_name or '').strip() in QP_RETIRED_NAMES:
                    retired |= row
                # Anything else is a row for something the catalog does not know
                # about. Leave it alone: someone may be relying on it.

            # 2. merge
            claimed = {}
            doomed = Mapping.browse()
            for bid, group in groups.items():
                label = catalog[bid][1] if bid in catalog else None
                # A row that already carries the id wins; failing that, the one
                # actually named after the button; failing that, the first by
                # (sequence, id). Without the middle rule the pricelist tile ends
                # up captioned 'General (USD)' purely because that row happened
                # to be seeded first.
                survivor = next((r for r in group if (r.button_id or '').strip() == bid), None)
                if not survivor and label:
                    survivor = next((r for r in group if (r.original_name or '').strip() == label), None)
                survivor = survivor or group[0]

                for loser in group:
                    if loser != survivor:
                        if loser.logo and not survivor.logo:
                            survivor.logo = loser.logo
                        doomed |= loser

                vals = {}
                if (survivor.button_id or '').strip() != bid:
                    vals['button_id'] = bid
                # Compared raw, not stripped: 'Product List ' resolves to the
                # right button either way, but leaving the trailing space in the
                # stored value keeps the collision that produced it readable as
                # a real difference in Settings.
                if label and (survivor.original_name or '') != label:
                    was = (survivor.original_name or '').strip()
                    vals['original_name'] = label
                    # An updated_name that only ever echoed the original was
                    # never a choice anyone made, so it follows the rename. One
                    # that differs is a deliberate caption and is left alone.
                    if (survivor.updated_name or '').strip() in ('', was):
                        vals['updated_name'] = label
                if reset_placement:
                    vals['sequence'] = catalog[bid][3] if bid in catalog else survivor.sequence
                    vals['hide_button'] = catalog[bid][4] if bid in catalog else survivor.hide_button
                if vals:
                    survivor.write(vals)
                claimed[bid] = survivor

            # 3. retire
            for label, group in (('duplicate', doomed), ('retired', retired)):
                if group:
                    _logger.info(
                        "bi_pos_theme: %s - dropping %s %s button row(s): %s",
                        cfg.display_name, len(group), label,
                        ', '.join(sorted(r.original_name or '?' for r in group)),
                    )
            (doomed | retired).unlink()

            # 4. fill
            created = 0
            for bid, label, color, sequence, in_more, logo in QP_BUTTON_CATALOG:
                if bid in claimed:
                    continue
                Mapping.create({
                    'config_id': cfg.id,
                    'button_id': bid,
                    'original_name': label,
                    'updated_name': label,
                    'color_name': color,
                    'sequence': sequence,
                    'hide_button': in_more,
                    'logo': cfg._qp_load_button_logo(logo),
                })
                created += 1
            if created:
                _logger.info(
                    "bi_pos_theme: %s - added %s button row(s) from the catalog",
                    cfg.display_name, created,
                )


class PosButtonMapping(models.Model):
    _name = 'pos.button.mapping'
    _description = 'POS Button Mapping'
    _order = 'sequence, id'

    config_id = fields.Many2one('pos.config', string='POS Config', required=True, ondelete='cascade')
    # The stable identity. Matches the `data-qp-button-id` that
    # static/src/app/button_stamp.js writes onto the template from the button's
    # own `t-on-click` expression -- so it survives a rename, which is exactly
    # what `original_name` could not do.
    button_id = fields.Char(
        string='Button ID', index=True,
        help="Stable identifier of the POS button this row configures. Set from "
             "the button catalog; do not edit unless you are adding a button "
             "the catalog does not know about.",
    )
    original_name = fields.Char(string='Original Button Name', required=True)
    updated_name = fields.Char(string='Updated Name')
    hide_button = fields.Boolean(
        string='Show in More',
        help="Move this button off the main pad and into the More sheet. It "
             "stays fully available there - nothing is ever removed.",
    )
    color_name = fields.Char(string='Color', default='#28C397')
    color = fields.Integer(string='Color')
    sequence = fields.Integer(string='Sequence')
    logo = fields.Binary(string="Button Logo")  # attachment-backed, no column

    # ------------------------------------------------------------------
    # POS data loading
    #
    # The pad used to fetch this table with an rpc('/pos/label_map') fired from
    # an async setup(), then rewrite the rendered DOM once it came back. setup()
    # runs before the component mounts, so that only worked because the network
    # round-trip happened to outlast the render -- on a slow till it showed as a
    # flash of default labels, and the reorder half did not apply at all.
    #
    # Shipping the rows with the session removes the race entirely: the map is
    # in memory before the first paint.
    # ------------------------------------------------------------------
    @api.model
    def _load_pos_data_fields(self, config_id):
        return [
            'id', 'config_id', 'button_id', 'original_name', 'updated_name',
            'hide_button', 'color_name', 'sequence',
        ]

    def _load_pos_data(self, data):
        config_id = data['pos.config']['data'][0]['id']
        fields = self._load_pos_data_fields(config_id)
        try:
            rows = self.search_read([('config_id', '=', config_id)], fields, load=False)
        except Exception:
            # One container serves several databases off one copy of this code,
            # so a database that has not had the module upgraded yet has no
            # button_id column while the model class already declares one. The
            # pad falls back to matching on original_name through its legacy
            # table, so the register still opens and still works -- rather than
            # the POS failing to load over a column that is about to exist.
            _logger.warning(
                "bi_pos_theme: pos.button.mapping is missing a column on this "
                "database - falling back to legacy fields. Upgrade bi_pos_theme "
                "here to restore stable button ids."
            )
            self.env.cr.rollback()
            fields = [f for f in fields if f != 'button_id']
            rows = self.search_read([('config_id', '=', config_id)], fields, load=False)

        # `logo` is an attachment-backed Binary -- 54 of them, ~500 kB on this
        # database. Shipping the base64 with the session would put half a
        # megabyte on the critical path of every POS open for artwork the
        # browser can cache. Send a flag instead and let the tile load
        # /web/image/pos.button.mapping/<id>/logo on demand.
        with_logo = set()
        if rows:
            attachments = self.env['ir.attachment'].sudo().search_read(
                [
                    ('res_model', '=', 'pos.button.mapping'),
                    ('res_field', '=', 'logo'),
                    ('res_id', 'in', [r['id'] for r in rows]),
                ],
                ['res_id'], load=False,
            )
            with_logo = {a['res_id'] for a in attachments}
        for r in rows:
            r['has_logo'] = r['id'] in with_logo

        return {'data': rows, 'fields': fields + ['has_logo']}


class PosSessionButtonPad(models.Model):
    _inherit = 'pos.session'

    @api.model
    def _load_pos_data_models(self, config_id):
        data = super()._load_pos_data_models(config_id)
        if 'pos.button.mapping' not in data:
            data += ['pos.button.mapping']
        return data


class ResConfigSettingsButtonPad(models.TransientModel):
    _inherit = 'res.config.settings'

    def action_qp_open_button_settings(self):
        """Open the selected register's form, where UI Button Settings lives.

        The button rows belong to pos.config, not to res.config.settings, so
        they cannot be edited from the Settings page itself -- but Settings is
        the first place anyone looks for them, and following a link beats being
        told the tab is somewhere else.
        """
        self.ensure_one()
        if not self.pos_config_id:
            raise UserError(_("Choose a point of sale at the top of this page first."))
        return {
            'type': 'ir.actions.act_window',
            'name': _('UI Button Settings'),
            'res_model': 'pos.config',
            'res_id': self.pos_config_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
