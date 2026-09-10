from odoo import api, fields, models
from datetime import timedelta
import calendar

class HourlyPOS(models.Model):
    _inherit = ['pos.order']

    @api.model
    def get_all_data(self):
        # Initialize the data structure
        data = {
            'order_date': {}
        }
        total_tax_inc = 0

        clean_data = {}

        # Fetch all orders
        orders = self.env['pos.order'].search([])

        # Loop through each order
        for order in orders:
            order_date = order.date_order.date()
            order_date_str = order_date.strftime('%Y-%m-%d')  # Convert date to string

            order_hour = order.date_order.hour + 6  # Get the hour of the order

            # Ensure the date key exists in 'order_date'
            if order_date_str not in data['order_date']:
                data['order_date'][order_date_str] = {}

            # Ensure the hour key exists for this specific date
            if order_hour not in data['order_date'][order_date_str]:
                data['order_date'][order_date_str][order_hour] = []

            # Loop through each line in the order
            for line in order.lines:
                # Check if a record for this product already exists for this hour
                existing_record = next((item for item in data['order_date'][order_date_str][order_hour] if item['product_id'] == line.product_id.id), None)
                
                if existing_record:
                    # If the record exists, add quantity and price
                    existing_record['quantity'] += line.qty
                    existing_record['price'] += line.price_unit  # Assuming price is per quantity
                    existing_record['tax_inc'] += line.price_subtotal_incl
                else:
                    # If no existing record for this product in this hour, create one
                    data['order_date'][order_date_str][order_hour].append({
                        'order_id': order.name,
                        'product_id': line.product_id.id,
                        'quantity': line.qty,
                        'price': line.price_unit,  # Price per item multiplied by quantity
                        'tax_inc': line.price_subtotal_incl
                    })
                
        for date_str in data['order_date']:
            clean_data[date_str] = {
                'hours': {}
            }
            
            # Initialize all hours with zero values
            for hour in range(24):
                clean_data[date_str]['hours'][hour] = {
                    'total_tax': 0.0,
                    'total_quantity': 0.0
                }
            
            # Fill in actual values where they exist
            for hour, orders in data['order_date'][date_str].items():
                hour_int = int(hour)
                if hour_int < 24:  # Ensure hour is valid
                    total_tax = round(sum(order['tax_inc'] for order in orders),2)
                    total_quantity = sum(order['quantity'] for order in orders)
                    
                    clean_data[date_str]['hours'][hour_int] = {
                        'total_tax': '$' + str(total_tax),
                        'total_quantity': total_quantity
                    }
        return {"cleaned_data":clean_data}

    @api.model
    def apply_filter(self, filters):
        print("\n\n>>>>>>>>>>>>>Filters", filters)
        return "Filters applied for Hours"
