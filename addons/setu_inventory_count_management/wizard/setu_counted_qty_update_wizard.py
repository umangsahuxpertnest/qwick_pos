# -*- coding: utf-8 -*-
from odoo import fields, models
from odoo.exceptions import UserError

class SetuCountedQtyUpdate(models.TransientModel):
    _name = 'setu.counted.qty.update.wizard'
    _description = "Open Wizard to update counted Quantity"

    quantity_to_update=fields.Float(string='Counted Quantity')
    reason =fields.Char(string='Reason')
    inventory_count_line_id = fields.Many2one('setu.stock.inventory.count.line', string="Inventory Count Lines")

    def update_counted_qty(self):
        if self.quantity_to_update<0:
            raise UserError("Please enter proper Counted Quantity")
        self.inventory_count_line_id.counted_qty=self.quantity_to_update
        self.inventory_count_line_id.reason=self.reason
        self.inventory_count_line_id.state='Approve'