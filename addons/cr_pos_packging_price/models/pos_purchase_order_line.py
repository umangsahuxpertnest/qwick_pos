from odoo import http
from odoo.http import request
from odoo.addons.web.controllers.main import Home

class PurchaseOrderController(http.Controller):

    @http.route('/create_purchase_order_from_pos', type='json', auth='user', methods=['POST'])
    def create_po_from_pos(self, order_data):
        """
        This method creates a Purchase Order (RFQ) from POS order data
        """
        # Extract the data received from the client-side
        partner_id = order_data.get('partner_id')
        order_lines_data = order_data.get('order_lines', [])

        # Validate the order data
        if not partner_id or not order_lines_data:
            return {'error': 'Missing partner or order lines'}

        # Create a purchase order (RFQ) using Odoo ORM
        PurchaseOrder = request.env['purchase.order']
        purchase_order = PurchaseOrder.create({
            'partner_id': partner_id,
            'date_order': fields.Datetime.now(),  # Set the current date/time for the PO
            'order_line': [(0, 0, {
                'product_id': line['product_id'],
                'product_qty': line['product_qty'],
                'price_unit': line['price_unit'],
                'name': line['name'],
                'date_planned': line['date_planned'],
            }) for line in order_lines_data]
        })

        # Return the ID of the created Purchase Order (RFQ)
        return {'success': 'Purchase Order created', 'purchase_order_id': purchase_order.id}
