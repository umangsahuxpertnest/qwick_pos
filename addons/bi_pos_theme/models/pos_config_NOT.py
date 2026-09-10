# models/pos_config.py
from odoo import fields, models
import base64
import csv
from io import StringIO

class POSConfig(models.Model):
    _inherit = 'pos.config'

    ui_label_csv = fields.Binary(string="UI Label Mapping CSV")
    ui_label_csv_filename = fields.Char("CSV Filename")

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
    
    def _get_pos_config(self, params):
        res = super()._get_pos_config(params)
        config_ids = [r['id'] for r in res]
        configs = self.browse(config_ids)
        for conf, conf_data in zip(configs, res):
            conf_data['ui_label_map'] = conf.get_ui_label_map()
        return res
    
    def _pos_ui_models_to_load(self):
        result = super()._pos_ui_models_to_load()
        result.append('pos.config')
        return result

    def _loader_params_pos_config(self):
        return {
            'search_params': {'domain': []},
            'params': {'ui_label_map': True},
        }

    def _get_pos_ui_data(self):
        res = super()._get_pos_ui_data()
        res['ui_label_map'] = self.get_ui_label_map()
        return res