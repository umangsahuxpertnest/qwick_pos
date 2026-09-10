from odoo import api, fields, models
from datetime import timedelta
import calendar
class MonthlytaxReport(models.Model):
    _inherit = ["account.tax"]
    
    
    @api.model
    def get_tax_summary(self, filters):
        """
        Calculate sales summary for each tax:
        - Tax Name
        - Exempted Sales: Sales where this specific tax is applied
        - Non-Exempted Sales: Total Sales - Exempted Sales
        - Total Sales: Sum of all sales for products associated with the tax
        - Include a row for products without any taxes
        """
        tax_summary = []

        # Base domain for POS order lines
        domain = [('order_id.state', 'in', ['paid', 'done'])]

        date_from = filters.get("date_from", False)
        date_to = filters.get("date_to", False)

        if date_from:
            domain.append(('order_id.date_order', '>=', date_from))
        if date_to:
            domain.append(('order_id.date_order', '<=', date_to))

        all_taxes = self.search([])  # Fetch all taxes
        id =0
        for tax in all_taxes:
            # Find products associated with this tax using Many2Many relation
            products_with_tax = self.env['product.template'].search([('taxes_id', 'in', [tax.id])])

            if not products_with_tax:
                continue  # Skip if no products are linked to the tax

            product_ids = products_with_tax.ids

            # Get all sales for products linked to this tax
            pos_order_lines = self.env['pos.order.line'].search(domain + [('product_id.product_tmpl_id', 'in', product_ids)])
            total_sales = sum(line.price_subtotal_incl for line in pos_order_lines)

            # Calculate exempted sales (where the tax is applied)
            non_exempted_sales = 0.0
            collected_tax = 0.0
            for line in pos_order_lines:
                if tax in line.tax_ids_after_fiscal_position:
                    print("here")
                    non_exempted_sales += line.price_subtotal
                    collected_tax += line.price_subtotal_incl - line.price_subtotal

            # Calculate non-exempted sales
            exempted_sales = total_sales - non_exempted_sales

            tax_summary.append({
                'tax_name': tax.name,
                'exempted_sales': "$" + str(round(exempted_sales,2)),
                'non_exempted_sales': "$" + str(round(non_exempted_sales,2)),
                'total_sales': "$" + str(round(total_sales,2)),
                'collected_tax': "$" + str(round(collected_tax,2)),
                "id" : id
            })
            id += 1

        # Add row for products without any taxes
        products_without_tax = self.env['product.template'].search([('taxes_id', '=', False)])
        if products_without_tax:
            product_ids_without_tax = products_without_tax.ids

            pos_order_lines_without_tax = self.env['pos.order.line'].search(
                domain + [('product_id.product_tmpl_id', 'in', product_ids_without_tax)]
            )
            total_sales_without_tax = sum(line.price_subtotal_incl for line in pos_order_lines_without_tax)

            tax_summary.append({
                'tax_name': 'No Tax',
                'exempted_sales': "$0",
                'non_exempted_sales': "$" + str(round(total_sales_without_tax,2)),
                'total_sales': "$" + str(round(total_sales_without_tax,2)),
                'collected_tax': "$0",
                "id": id
            })

        return tax_summary