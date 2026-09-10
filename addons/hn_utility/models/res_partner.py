from odoo import api, models
import logging

_logger = logging.getLogger(__name__)

class ResPartner(models.Model):
    _inherit = 'res.partner'

    @api.model
    def _load_pos_data_fields(self, config_id):
        """ Override method to add custom fields to POS data """
        fields = super()._load_pos_data_fields(config_id)
        fields.append('customer_rank')  
        return fields
    
    @api.model
    def create(self, vals):
        """Ensure new customers sync properly"""
        partner = super().create(vals)
        _logger.info('Vals')
        _logger.info(vals)
        if 'supplier_rank' not in vals:
            partner.customer_rank = 1  # Ensure it's a customer
        return partner