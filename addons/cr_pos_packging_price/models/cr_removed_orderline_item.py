from odoo import _, api, fields, models


class CrRemovedOrderlineItem(models.Model):
    _name = 'cr.removed.orderline.item'
    _description = 'Removed Orderline Items'
    _rec_name = 'product_id'

    product_id = fields.Many2one('product.product', string="Void Item")
    employee_id = fields.Many2one('hr.employee', string="Cashier")

    @api.model
    def _load_pos_data_domain(self, data):
        return [('create_date','=',fields.Date.context_today(self))]

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['create_date','product_id', 'employee_id']
    
    def _load_pos_data(self, data):
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        domain = self._load_pos_data_domain(data['pos.config']['data'][0]['id'])
        return {
            'data': self.search_read(domain, fields,
                                     load=False) if domain is not False else [],
            'fields': fields,
        }
