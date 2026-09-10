# from odoo import models

# class POSConfig(models.Model):
#     _inherit = 'pos.config'

#     def _pos_ui_models_to_load(self):
#         result = super()._pos_ui_models_to_load()
#         result.append('pos.ui.customization')
#         return result

#     def _loader_params_pos_ui_customization(self):
#         return {'search_params': {'domain': [('active', '=', True)]}}

#     def _get_pos_ui_customization(self, params):
#         return self.env['pos.ui.customization'].search_read(
#             params['search_params']['domain'],
#             ['identifier', 'new_label', 'target']
#         )
