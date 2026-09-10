# -*- coding: utf-8 -*-
# Part of Creyox Technologies

from odoo import models, api


class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    def action_duplicate(self):
        # Create a list to hold the new order IDs
        new_order_ids = []

        # Loop through each record in the recordset
        for order in self:
            # Call the copy method to duplicate the record
            new_order = order.copy()
            new_order_ids.append(new_order.id)

        # If duplicating from the tree view, return an action to open the form view of the last duplicated record
        if len(new_order_ids) == 1:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.order',
                'res_id': new_order_ids[0],
                'view_mode': 'form',
                'view_type': 'form',
                'target': 'current',
            }
        else:
            # If multiple records were duplicated, you might want to return a different action
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'purchase.order',
                'domain': [('id', 'in', new_order_ids)],
                'view_mode': 'list,form',
                'view_type': 'form',
                'target': 'current',
            }

    # @api.model
    # def copy(self, default=None):
    #     return super(PurchaseOrder, self).copy(default)