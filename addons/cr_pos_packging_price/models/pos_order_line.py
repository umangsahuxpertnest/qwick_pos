from odoo import _, api, fields, models


class PosOrderLine(models.Model):
    _inherit = 'pos.order.line'

    cr_package_id = fields.Many2one("product.packaging", "Package")
    packing_type = fields.Selection([
        ('Case', 'Case'),
        ('Pack', 'Pack'),
    ], tracking=True, string='Packing Type')

    packing_type_not_in_product = fields.Boolean(default=True, string='Packing Type  in Product')

    session_id = fields.Many2one('pos.session', compute='_compute_session_id', store=True)

    @api.depends('order_id.session_id')
    def _compute_session_id(self):
        for line in self:
            line.session_id = line.order_id.session_id

    @api.model
    def _load_pos_data_fields(self, config_id):
        params = super()._load_pos_data_fields(config_id)
        params += ['cr_package_id']
        return params

