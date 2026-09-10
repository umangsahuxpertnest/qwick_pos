from odoo import fields, models,api,_


class PosOrder(models.Model):
    _inherit = 'product.packaging'

    cr_show_in_pos = fields.Boolean("Show in POS")

    @api.model
    def _load_pos_data_fields(self, config_id):
        data = super()._load_pos_data_fields(config_id)
        print("loaded cr_show_in_pos")
        data += ['cr_show_in_pos']
        return data