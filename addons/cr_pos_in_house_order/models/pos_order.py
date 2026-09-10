from odoo import api, fields, models

class PosOrder(models.Model):
    _inherit = 'pos.order'

    in_house_comment = fields.Text(string='In House Comment')
    state = fields.Selection(
        selection_add=[('in_house', 'In House')],
        string='Status'
    )

    @api.model
    def set_in_house_state(self, order_uuid, in_house_comment):
        orders = self.search([('pos_reference', '=', order_uuid)])
        for order in orders:
            if order.state == 'paid':
                print(f"Updating order {order.id} to in_house")
                order.write({
                    'state': 'in_house',
                    'in_house_comment': in_house_comment,
                })
        if not orders:
            pass
        return True