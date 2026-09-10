from odoo import models,fields, api,_


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        res = super(StockPicking, self).button_validate()

        # Loop through the moves and update the updated_price
        for move in self.move_ids_without_package:
            if move.purchase_line_id.is_override_price:
                # Update the updated price to the product's standard price
                move.updated_price = move.purchase_line_id.price_unit
                move.product_cost = move.product_id.standard_price
                move.product_id.standard_price = move.purchase_line_id.price_unit
                move.product_id.list_price = move.purchase_line_id.price_unit * (1 + (move.product_id.cost_markup_percentage / 100)) if move.purchase_line_id.price_unit > 0 else 0
            else:
                # If no override, just keep it as the current product cost
                move.updated_price = move.product_id.standard_price
                move.product_cost = move.product_id.standard_price

        return res