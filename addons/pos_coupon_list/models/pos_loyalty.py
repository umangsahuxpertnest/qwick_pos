from odoo import fields, models, api

class LoyaltyCard(models.Model):
    _inherit = 'loyalty.card'

    @api.model
    def _load_pos_data_fields(self, config_id):
        res = super(LoyaltyCard,self)._load_pos_data_fields(config_id)
        res.append('points_display')
        return res