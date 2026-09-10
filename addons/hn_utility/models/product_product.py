from odoo import models, fields, api

class ProductProduct(models.Model):
    _inherit = 'product.product'

    is_ebt = fields.Boolean(related='product_tmpl_id.is_ebt', store=True)

    @api.model
    def _load_pos_data_fields(self, config_id):
        data = super()._load_pos_data_fields(config_id)
        data += ['is_ebt']
        return data
	
    # @api.model
    # def _load_pos_data_domain(self, data):
    #     return []

    # @api.model
    # def _load_pos_data_fields(self, config_id):
    #     return ['is_ebt']
    
    # def _load_pos_data(self, data):
    #     fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
    #     domain = self._load_pos_data_domain(data['pos.config']['data'][0]['id'])
    #     return {
    #         'data': self.search_read(domain, fields,
    #                                  load=False),
    #         'fields': fields,
    #     }