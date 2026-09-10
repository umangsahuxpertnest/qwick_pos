from odoo import models, fields, api


class ProductPackaging(models.Model):
    _inherit = 'product.packaging'

    @api.model
    def _load_pos_data_domain(self, data):
        return []

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['name','product_id', 'qty','list_price','cr_is_case']