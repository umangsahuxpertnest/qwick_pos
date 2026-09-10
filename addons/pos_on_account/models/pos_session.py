# -*- coding: utf-8 -*-
##############################################################################
#
# Part of Caret IT Solutions Pvt. Ltd. (Website: www.caretit.com).
# See LICENSE file for full copyright and licensing details.
#
##############################################################################

from odoo import models, api


class PosSessionAvailable(models.Model):
    _inherit = 'pos.session'

    @api.model
    def _load_pos_data_models(self, config_id):
        res = super(PosSessionAvailable, self)._load_pos_data_models(config_id)
        res.append('sale.order')
        return res

    def load_pos_data(self):
        data = {}
        sale_orders = self.env['sale.order'].search_read([('create_from_pos', '=', True)], [
            'id', 'name', 'state', 'partner_id', 'date_order',
            'order_line', 'amount_total', 'amount_tax'
        ])
        order_ids = [order['id'] for order in sale_orders]
        data['sale_order'] = sale_orders
        return data

    def _loader_params_sale_order(self):
        return {
            'search_params': {
                'domain': [('create_from_pos', '=', True)],
                'fields': [
                    'id', 'name', 'state', 'partner_id', 'date_order',
                    'order_line', 'amount_total', 'amount_tax'
                ],
            }
        }

    def _get_pos_ui_sale_order(self, params):
        return self.env['sale.order'].search_read(**params['search_params'])
