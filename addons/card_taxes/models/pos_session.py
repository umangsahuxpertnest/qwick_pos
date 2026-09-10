# -*- coding: utf-8 -*-
from odoo import models, api, _


class PosSession(models.Model):
    _inherit = 'pos.session'

    @api.model
    def _load_pos_data_models(self, config_id):
        res = super()._load_pos_data_models(config_id)
        res += ['product.packaging']
        return res


    def _loader_params_pos_session(self):
        result = super()._loader_params_pos_session()
        result['search_params']['fields'].append('id')
        return result

    def _loader_params_pos_config(self):
        result = super()._loader_params_pos_config()
        result['search_params']['fields'].append('card_percentage')
        result['search_params']['fields'].append('allow_the_card_price')
        result['search_params']['fields'].append('without_tax_price')
        return result

    def _get_pos_ui_pos_session(self, params):
        result = super()._get_pos_ui_pos_session(params)
        icp = self.env['ir.config_parameter'].sudo()

        result['allow_the_card_price'] = icp.get_param(
            'cr_pos_packging_price.allow_the_card_price'
        ) == 'True'

        return result

