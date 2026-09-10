from odoo import models, fields, api


class POSProduct(models.Model):
    _inherit = 'product.product'

    cr_vendor_ids = fields.Many2many('res.partner', string='Vendors', compute='_compute_cr_vendor_ids',store=True)

    @api.depends('seller_ids')
    def _compute_cr_vendor_ids(self):
        for record in self:
            record.cr_vendor_ids = record.seller_ids.partner_id

    @api.model
    def _load_pos_data_fields(self, config_id):
        data = super()._load_pos_data_fields(config_id)
        data += ['cr_vendor_ids']
        return data


class ResPartner(models.Model):
    _inherit = 'res.partner'
   
    @api.model
    def _load_pos_data_domain(self, data):
        return []
