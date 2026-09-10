from odoo import fields, models


class PosOrder(models.Model):
    _inherit = 'pos.order'

    state = fields.Selection(selection_add=[
        ('cancel', 'Void Sales')
    ])