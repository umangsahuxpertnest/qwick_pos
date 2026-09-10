from odoo import models, fields, api


class Product(models.Model):
    _inherit = 'product.product'

    pos_reserver_qty = fields.Integer("POS Reserve Qty")
    pos_reserver_ids = fields.One2many('pos.reserver.product.details', 'product_id')

    @api.model
    def get_picking_location(self, pickingTypeId=None):
        if pickingTypeId:
            picking_type_record = self.env['stock.picking.type'].browse(pickingTypeId)
            return picking_type_record.default_location_src_id.id


class StockQuant(models.Model):
    _inherit = "stock.quant"

    @api.model
    def update_available_quantity_public(self, product_id, location_id, quantity, customer_id, reserved_quantity=0,
                                         lot_id=None, package_id=None, owner_id=None):
        """Public method to call the private '_update_available_quantity'"""
        product = self.env['product.product'].browse(product_id)
        location = self.env['stock.location'].browse(location_id)
        customer = self.env['res.partner'].browse(customer_id)
        # lot = self.env['stock.production.lot'].browse(lot_id) if lot_id else None
        # package = self.env['stock.quant.package'].browse(package_id) if package_id else None
        # owner = self.env['res.partner'].browse(owner_id) if owner_id else None

        # Call the private method
        self.env['pos.reserver.product.details'].sudo().create({
            'product_id': product.id,
            'partner_id': customer.id,
            'reserver_qty': quantity,
            'location_id':location.id,
        })
        product.pos_reserver_qty += quantity
        quantity = quantity * -1
        available_quantity, in_date = self._update_available_quantity(
            product, location, quantity
        )
        return {
            'available_quantity': available_quantity,
            'in_date': in_date,
        }
