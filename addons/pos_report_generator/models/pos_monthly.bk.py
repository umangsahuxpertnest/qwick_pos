from odoo import api, fields, models
from datetime import timedelta,datetime
import calendar
import logging
_logger = logging.getLogger(__name__)

class MonthlyPOS(models.Model):
    _inherit = ["product.template"]

    @api.model
    def get_all_data(self, params=None):
        # def get_all_data(self):
        start_date = params.get('dateFrom')
        end_date = params.get('dateTo')

        data = []
        # OLD CODE
        # products = self.env['product.template'].search([])  # Adjust search criteria as needed
        # orders = self.env['pos.order'].search([])  # Assuming you want to fetch sale orders
  
        _logger.info("RANGE")
        _logger.info(start_date)
        _logger.info(end_date)

        orders = self.env['pos.order'].search([
            ('date_order', '>=', start_date),
            ('date_order', '<=', end_date),
        ])
  
        sold_product_tmpl_ids = set(
            line.product_id.product_tmpl_id.id
            for order in orders
            for line in order.lines
        )

        products = self.env['product.template'].search([
            ('id', 'in', list(sold_product_tmpl_ids))
        ])
        # products = self.env['product.template'].search([])  # Adjust search criteria as needed
        
        _logger.info("GOT PRODUCTS AND EVERYTHING")

        # order_lines = self.env['pos.order.line'].search([])
        unique_product_ids = {line.product_id.product_tmpl_id.id for order in orders for line in order.lines}
        # print(unique_product_ids)
        # Generate week ranges
        def get_week_start_end(date):    
            # Get the current day of the week (0 for Monday, 6 for Sunday)
            day_of_week = date.weekday()
    
            # Calculate the difference to reach the previous or same Sunday
            diff_to_sunday = -day_of_week - 1
            
            # Adjust the date backward to find the Sunday
            sunday_date = date + timedelta(days=diff_to_sunday)
            return sunday_date

        #  Genrate month Rnage
        def get_month_start_end(date):
            start = date.replace(day=1)
            last_day = calendar.monthrange(date.year, date.month)[1]
            end = date.replace(day=last_day)
            return start, end

        # Fetch product template data
        for product in products:
            
    
            # Skip the product if it's not in any order
            if product.id not in unique_product_ids:
                continue
            vendor_name = product.seller_ids[0].display_name if product.seller_ids else ''
            packaging_details = []
            for packaging in product.packaging_ids:
                if(packaging.package_type_id.name == 'Case'):
                    packaging_details.append({
                        'packaging_type': packaging.package_type_id.name,
                        'packaging_qty': packaging.qty,
                    })
            packaging_qty = product.packaging_ids[0].qty if product.packaging_ids else ''
            product_data = {
                'vendor': vendor_name,
                'item': product.name,
                'product_id': product.id,
                'on_hand': product.qty_available,
                'sales': product.list_price,
                'price': product.standard_price,
                'packaging_details': packaging_details,
                'weekly_orders': {},
                'monthly_orders':{}
            }

        # Fetch sale orders and append order data to the correct product
            for order in orders:
                if order.state != "cancel" and order.state != "draft":
                    for line in order.lines.filtered(lambda l: l.product_id.product_tmpl_id.id == product.id):
                            order_date = order.date_order.date()
                            week_start = get_week_start_end(order_date)
                            week_key = week_start.strftime('%d/%m/%Y')  # Use week ending date as key
                            product_data['weekly_orders'][week_key] = (
                                product_data['weekly_orders'].get(week_key, 0) + line.qty
                            )
                            # Handle monthly data
                            month_start, month_end = get_month_start_end(order_date)
                            month_key = f"{month_start.month}/{month_start.year}"  # This gives you 1/12 instead of 01/12
                            product_data['monthly_orders'][month_key] = (
                                product_data['monthly_orders'].get(month_key, 0) + line.qty
                            )
            data.append(product_data)
        print("\n\n>>>>>>>>> Data", data)
        return data

    @api.model
    def apply_filter(self, filters):
        weeks = filters.get('weeks', [])
        months = filters.get('months', [])
        view_type = filters.get('viewType', 'week')

        if view_type == 'week':
            # Handle week filtering
            return {
                'message': f"Filters applied for weeks: {weeks}"
            }
        else:
            # Handle month filtering
            return {
                'message': f"Filters applied for months: {months}"
            }