from odoo import api, fields, models
from datetime import timedelta
import calendar
class VendorReport(models.Model):
    _inherit = ["purchase.order"]

    @api.model
    def get_vendor_purchase_history(self, filters):
        """
        Fetch vendor purchase history.

        Args:
            vendor_id (int): Vendor ID.

        Returns:
            list[dict]: List of vendor purchase history records.
        """
       
        start_date = filters.get("date_from", False)
        end_date = filters.get("date_to", False)
        vendor = filters.get("vendor", False)

        print("================ ", start_date, end_date)
        print("================ filters", filters)

        
        if start_date or end_date:
            domain = []
            if start_date:
                domain.append(('create_date', '>=', start_date))
            if end_date:
                domain.append(('create_date', '<=', end_date))
            if vendor:
                domain.append(('partner_id', "in", vendor))
            
            purchase_orders = self.search(domain)
        else:
            purchase_orders = self.search([])
        
        
        result = []
        for order in purchase_orders:
            for line in order.order_line:
                result.append({
                    'name': order.partner_id.name,
                    'po': order.name,
                    'invoice_num': order.invoice_ids.mapped('name') if order.invoice_ids else None,
                    'created_date': order.create_date.strftime('%Y-%m-%d %H:%M:%S'),
                    'vendor_date': order.date_order.strftime('%Y-%m-%d %H:%M:%S') if order.date_order else None,
                    'item': line.product_id.name,
                    'quantity': line.product_qty,
                    'total_cost': "$" + str(line.price_total),
                    'received_on': line.date_planned.strftime('%Y-%m-%d %H:%M:%S') if line.date_planned else None
                })
        print(result)

        return result
