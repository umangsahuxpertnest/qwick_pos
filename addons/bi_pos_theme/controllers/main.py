from odoo import http
from odoo.http import request
import base64
import csv
from io import StringIO
import logging

_logger = logging.getLogger(__name__)

class POSLabelController(http.Controller):

    @http.route('/pos/label_map', type='json', auth='user')
    def get_label_map(self, config_id):
        config = request.env['pos.config'].browse(config_id)
        mapping = {}
        if config and config.ui_label_csv:
            try:
                content = base64.b64decode(config.ui_label_csv).decode('utf-8')
                reader = csv.reader(StringIO(content))
                next(reader)  # skip header
                for row in reader:
                    if len(row) >= 2:
                        mapping[row[0].strip()] = row[1].strip()
            except Exception as e:
                _logger.warning("CSV parsing failed: %s", e)

        if config and config.original_name and config.update_name:
            mapping[config.original_name.strip()] = config.update_name.strip()

        for rec in config.button_mapping_ids:
            if rec.hide_button:
                mapping[rec.original_name.strip()] = '__hide__'

            elif rec.updated_name or rec.color_name or rec.sequence:
                button_info = {}

                if rec.updated_name:
                    button_info['label'] = rec.updated_name.strip()

                if rec.color_name:
                    button_info['color'] = rec.color_name

                if rec.sequence is not None:
                    button_info['sequence'] = rec.sequence

                if rec.logo:
                    # Sniff the file content to pick the right MIME type so
                    # SVG icons render alongside the existing PNG ones.
                    try:
                        head = base64.b64decode(rec.logo)[:64]
                    except Exception:
                        head = b""
                    if head.lstrip().startswith(b"<"):
                        mime = "image/svg+xml"
                    else:
                        mime = "image/png"
                    button_info['logo'] = f"data:{mime};base64,{rec.logo.decode('utf-8')}"

                mapping[rec.original_name.strip()] = button_info

            else:
                pass

        return mapping

