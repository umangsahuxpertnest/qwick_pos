from odoo import fields, models, api
import base64
import base64, os
import csv
from io import StringIO
import logging
from odoo.exceptions import UserError, ValidationError
import os
_logger = logging.getLogger(__name__)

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



    def _create_default_button_map(self):
        self.button_mapping_ids = False
        module_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        logo_files = {
            'Check Age': 'age-check.png',
            'Discount': 'discount.png',
            'Reserve Order': 'order-reserve.png',
            'In House': 'in-house.png',
            'Customer': 'customer.png',
            'Payment': 'payment.png',
            'eWallet': 'wallet.png',
            'Tax': 'tax.png',
            'Void Sales': 'void-sale.png',
            'Void Item': 'void-item.png',
            'At Case': 'at-case.png',
            'Shift Report': 'shift.png',
            'Cash In/Out': 'at-case.png',
            'Reserve Product': 'product-reserve.png',
            'Unreserved Product': 'product-unreserve.png',
            'Put Money In': 'money-in.png',
            'Take Money Out': 'money-out.png',
            'General (USD)': 'price-list.png',
            'Default (USD)': 'price-list.png',
            'Pricelist': 'price-list.png',
            'Reward': 'reward.png',
            'Refund': 'refund.png',
            'Quotation/Order': 'order.png',
            'Enter Code': 'coupon.png',
            'Product List': 'product-list.png',
            'Qwik Item': 'qwikitem.png',
            'Split new': 'EBT.png',
            'Refresh': 'refresh.png',
            'Reprint Receipt':'reprint.png',
            'Daily Sales Report':'daily_sales_report.png',
        }

        def load_logo(filename):
            image_path = os.path.join(module_root, 'static', 'image', filename)
            _logger.info("Loading image from: %s", image_path)

            # ✅ If file doesn't exist, skip and return empty string
            if not os.path.exists(image_path):
                _logger.warning("⚠ Image not found: %s — skipping", image_path)
                return ""

            try:
                with open(image_path, 'rb') as f:
                    encoded = base64.b64encode(f.read()).decode('utf-8').strip()
                    missing_padding = len(encoded) % 4
                    if missing_padding:
                        encoded += '=' * (4 - missing_padding)
                    _logger.info("Logo Base64 length for %s: %s", filename, len(encoded))
                    return encoded  # ✅ raw base64, no prefix
            except Exception as e:
                _logger.error("⚠ Error loading %s: %s", filename, e)
                return ""

        default_buttons = [
            # Pricing / Discount
            {'original_name': 'Discount', 'updated_name': 'Discount', 'color_name': '#17a2b8'},  # Info Blue

            # Order Flow
            {'original_name': 'Reserve Order', 'updated_name': 'Order', 'color_name': '#007bff'},  # Primary Blue
            {'original_name': 'Quotation/Order', 'updated_name': 'Quotation/Order', 'color_name': '#007bff'},

            # Product / Selection
            {'original_name': 'Product List ', 'updated_name': 'Product List', 'color_name': '#6c757d'},
            # Secondary Gray
            {'original_name': 'Reprint Receipt', 'updated_name': 'Reprint Receipt', 'color_name': '#6c757d'},
            {'original_name': 'Daily Sales Report', 'updated_name': 'Daily Sales Report', 'color_name': '#6c757d'},
            {'original_name': 'Product List', 'updated_name': 'Product List', 'color_name': '#6c757d'},
            {'original_name': 'Reserve Product', 'updated_name': 'Reserve Product', 'color_name': '#007bff'},
            {'original_name': 'Unreserved Product', 'updated_name': 'Unreserved Product', 'color_name': '#fd7e14'},
            # Orange

            # Customer & Sales
            {'original_name': 'Customer', 'updated_name': 'Customer', 'color_name': '#20c997','hide_button': True},  # Teal
            {'original_name': 'Payment', 'updated_name': 'Payment', 'color_name': '#28a745'},  # Success Green
            {'original_name': 'eWallet', 'updated_name': 'eWallet', 'color_name': '#6610f2'},  # Purple
            {'original_name': 'Enter Code', 'updated_name': 'Enter Code', 'color_name': '#17a2b8'},
            {'original_name': 'Reward', 'updated_name': 'Reward', 'color_name': '#ffc107'},  # Warning Yellow

            # Pricing / Currency
            {'original_name': 'General (USD)', 'updated_name': 'General (USD)', 'color_name': '#6f42c1'},
            {'original_name': 'Default (USD)', 'updated_name': 'Default (USD)', 'color_name': '#6f42c1'},
            {'original_name': 'Pricelist', 'updated_name': 'Pricelist', 'color_name': '#6f42c1'},

            # Critical Actions
            {'original_name': 'Refund', 'updated_name': 'Refund', 'color_name': '#dc3545'},  # Danger Red
            {'original_name': 'Void Sales', 'updated_name': 'Void Sales', 'color_name': '#dc3545'},
            {'original_name': 'Void Item', 'updated_name': 'Void Item', 'color_name': '#dc3545'},

            # Tax & Reporting
            {'original_name': 'Tax', 'updated_name': 'Tax', 'color_name': '#17a2b8'},
            {'original_name': 'Shift Report', 'updated_name': 'Shift Report', 'color_name': '#343a40'},  # Dark
            {'original_name': 'Cash In/Out', 'updated_name': 'Cash In/Out', 'color_name': '#ffc107'},
            {'original_name': 'Put Money In', 'updated_name': 'Put Money In', 'color_name': '#28a745'},
            {'original_name': 'Take Money Out', 'updated_name': 'Take Money Out', 'color_name': '#fd7e14'},

            # Store Operations
            {'original_name': 'In House', 'updated_name': 'In House', 'color_name': '#20c997'},
            {'original_name': 'At Case', 'updated_name': 'At Case', 'color_name': '#20c997'},
            {'original_name': 'Check Age', 'updated_name': 'Check Age', 'color_name': '#ffc107'},

            # Quick Action
            {'original_name': 'Qwik Item', 'updated_name': 'Qwik Item', 'color_name': '#007bff'},
            {'original_name': 'Split new', 'updated_name': 'EBT', 'color_name': '#007bff'},

            # System
            {'original_name': 'Refresh', 'updated_name': 'Refresh', 'color_name': '#28C397'},  # Teal Green
        ]
        for index, button in enumerate(default_buttons):
            logo_file = logo_files.get(button['original_name'])
            if logo_file:
                button['logo'] = load_logo(logo_file)
            self.button_mapping_ids.create({
                **button,
                'config_id': self.id,
                'sequence': (index + 1) * 10,
            })


class PosButtonMapping(models.Model):
    _name = 'pos.button.mapping'
    _description = 'POS Button Mapping'
    _order = 'sequence, id'

    config_id = fields.Many2one('pos.config', string='POS Config', required=True, ondelete='cascade')
    original_name = fields.Char(string='Original Button Name', required=True)
    updated_name = fields.Char(string='Updated Name')
    hide_button = fields.Boolean(string='Hide Button')
    color_name = fields.Char(string='Color', default='#28C397')
    color = fields.Integer(string='Color')
    sequence = fields.Integer(string='Sequence')
    logo = fields.Binary(string="Button Logo")  # stores image in base64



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
            'id', 'config_id', 'original_name', 'updated_name',
            'hide_button', 'color_name', 'sequence',
        ]

    def _load_pos_data(self, data):
        config_id = data['pos.config']['data'][0]['id']
        fields = self._load_pos_data_fields(config_id)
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
