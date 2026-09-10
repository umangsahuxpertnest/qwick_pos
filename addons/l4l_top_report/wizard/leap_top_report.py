# -*- coding: utf-8 -*-
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2023 Leap4Logic Solutions PVT LTD
#    Email : sales@leap4logic.com
#################################################

from datetime import datetime
from collections import defaultdict
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
from io import BytesIO
import base64
import xlwt


class LeapTopReport(models.TransientModel):
    _name = 'leap.top.report.wizard'

    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company, required=True)
    start_date = fields.Date(string="From Date", required=True)
    end_date = fields.Date(string="To Date", required=True)
    product_limit = fields.Integer(string="Limit", required=True, default='5')
    report_type = fields.Selection([('so_by_qty', 'Sale Top Product By Quantity'),
                                    ('so_by_price', 'Sale Top Product By Price'),
                                    ('top_customer', 'Top Customer'),
                                    ('top_vender', 'Top Vendor'),
                                    ('po_by_qty', 'Purchase Top Product By Quantity'),
                                    ('po_by_price', 'Purchase Top Product By Price')], string="Report Type", required=True, default='so_by_qty')
    currency_id = fields.Many2one('res.currency', 'Currency',
                                  default=lambda self: self.env.user.company_id.currency_id)
    excel_file = fields.Binary('Excel File')

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date and record.end_date and record.start_date > record.end_date:
                raise ValidationError(_("The 'To Date' cannot be later than the 'From Date'."))

    @api.constrains('product_limit')
    def _check_limit(self):
        for record in self:
            if record.product_limit <= 0:
                raise ValidationError(_("The 'Limit' cannot be Zero or Negative Value."))

    def get_model_domain(self, model, state='state', from_date='date_order', from_date_w=False, end_date='date_order', end_date_w=False, company='company_id', company_id=False, *args):
        model_data = self.env[model].search([(state, 'in', args), (from_date, '>=', from_date_w), (end_date, '<=', end_date_w), (company, '=', company_id)])
        return model_data

    def get_record(self):
        if self.report_type == 'so_by_qty' or self.report_type == 'so_by_price':
            sale_order_line = self.get_model_domain('sale.order.line', 'order_id.state', 'order_id.date_order', self.start_date, 'order_id.date_order', self.end_date, 'order_id.company_id', self.company_id.id, 'sale', 'done')
        # Aggregate products and their quantities
            product_qty_map = defaultdict(float)
            for line in sale_order_line:
                if self.report_type == 'so_by_qty':
                    product_qty_map[line.product_id.id] += line.product_uom_qty
                else:
                    product_amount = line.price_subtotal
                    if line.order_id.currency_id.id != self.company_id.currency_id.id:
                        product_amount = line.order_id.currency_id.with_context(date=line.order_id.date_order).compute(product_amount, self.company_id.currency_id)
                    product_qty_map[line.product_id.id] += product_amount

            # Sort products by their quantities in descending order and take top 5
            sorted_products = sorted(product_qty_map.items(), key=lambda x: x[1], reverse=True)[
                              :self.product_limit]

            # Fetch product names
            top_products = [(self.env['product.product'].browse(prod_id).display_name, qty) for prod_id, qty in
                            sorted_products]
        elif self.report_type == 'top_customer':
            sale_orders = self.get_model_domain('sale.order', 'state', 'date_order', self.start_date, 'date_order', self.end_date, 'company_id', self.company_id.id, 'sale', 'done')

            # Create a dictionary to sum sales value by customer
            customer_sales = {}
            for order in sale_orders:
                if order.partner_id.id not in customer_sales:
                    customer_amount = order.amount_total
                    if order.currency_id.id != self.company_id.currency_id.id:
                        customer_amount = order.currency_id.with_context(
                            date=order.date_order).compute(
                            customer_amount, self.company_id.currency_id)
                    customer_sales[order.partner_id.id] = customer_amount
                else:
                    customer_amount = order.amount_total
                    if order.currency_id.id != self.company_id.currency_id.id:
                        customer_amount = order.currency_id.with_context(date=order.date_order).compute(
                            customer_amount, self.company_id.currency_id)
                    customer_sales[order.partner_id.id] += customer_amount

            # Sort customers by sales value and take the top 5
            sorted_customers = sorted(customer_sales.items(), key=lambda x: x[1], reverse=True)[:self.product_limit]

            # Fetch customer names
            top_products = [(self.env['res.partner'].browse(customer_id).name, sales_value) for customer_id, sales_value in sorted_customers]
        elif self.report_type == 'po_by_qty' or self.report_type == 'po_by_price':
            purchase_order_line = self.get_model_domain('purchase.order.line', 'order_id.state', 'order_id.date_order', self.start_date, 'order_id.date_order', self.end_date, 'order_id.company_id', self.company_id.id, 'purchase', 'done')
        # Aggregate products and their quantities
            product_qty_map = defaultdict(float)
            for line in purchase_order_line:
                if self.report_type == 'po_by_qty':
                    product_qty_map[line.product_id.id] += line.product_qty
                else:
                    product_amount = line.price_subtotal
                    if line.order_id.currency_id.id != self.company_id.currency_id.id:
                        product_amount = line.order_id.currency_id.with_context(date=line.order_id.date_order).compute(product_amount, self.company_id.currency_id)
                    product_qty_map[line.product_id.id] += product_amount

            # Sort products by their quantities in descending order and take top 5
            sorted_products = sorted(product_qty_map.items(), key=lambda x: x[1], reverse=True)[
                              :self.product_limit]

            # Fetch product names
            top_products = [(self.env['product.product'].browse(prod_id).display_name, qty) for prod_id, qty in
                            sorted_products]
        else:
            purchase_orders = self.get_model_domain('purchase.order', 'state', 'date_order', self.start_date, 'date_order', self.end_date, 'company_id', self.company_id.id, 'purchase', 'done')

            # Create a dictionary to sum purchase value by vendor
            vendor_purchases = {}
            for order in purchase_orders:
                if order.partner_id.id not in vendor_purchases:
                    vender_amount = order.amount_total
                    if order.currency_id.id != self.company_id.currency_id.id:
                        vender_amount = order.currency_id.with_context(date=order.date_order).compute(
                            vender_amount, self.company_id.currency_id)
                    vendor_purchases[order.partner_id.id] = vender_amount
                else:
                    vender_amount = order.amount_total
                    if order.currency_id.id != self.company_id.currency_id.id:
                        vender_amount = order.currency_id.with_context(date=order.date_order).compute(
                            vender_amount, self.company_id.currency_id)
                    vendor_purchases[order.partner_id.id] = vender_amount

            # Sort vendors by purchase value and take the top 5
            sorted_vendors = sorted(vendor_purchases.items(), key=lambda x: x[1], reverse=True)[:self.product_limit]

            # Fetch vendor names
            top_products = [(self.env['res.partner'].browse(vendor_id).name, purchase_value) for vendor_id, purchase_value in sorted_vendors]
        return top_products

    def get_excel_report(self):
        leap_header = xlwt.easyxf('font:height 300;pattern: pattern solid, fore_color grey25;'
                                  'align:vert center, horiz center;font: color black; font:bold True;'
                                  "borders: top dashed,left dashed,right dashed,bottom dashed")
        leap_left_header = xlwt.easyxf(
            'font:height 200;pattern: pattern solid, fore_color grey25;font: color black; font:bold True;align:vert center, horiz left;borders: top thin,left thin,right thin,bottom thin')
        cell = xlwt.easyxf(
            'font:height 200;pattern: pattern solid, fore_color grey25;font:bold True, color black;align:vert center, horiz center;'
            "borders: top thin,left thin,right thin,bottom thin;")
        cell_line = xlwt.easyxf(
            'font: bold off, color black; borders: left thin, right thin, top thin, bottom thin; pattern: pattern solid, fore_color white;align:vert center;')
        cell_line_currency = xlwt.easyxf(
            'font: bold off, color black; borders: left thin, right thin, top thin, bottom thin; pattern: pattern solid, fore_color white;align:vert center;', num_format_str='#,##0.00 ' + self.currency_id.symbol)
        total_line = xlwt.easyxf(
            'font: bold True, color black; borders: left thin, right thin, top double, bottom thin; pattern: pattern solid, fore_color white;align:vert center, horiz right;')
        total_right_line = xlwt.easyxf(
            'font: bold True, color black; borders: left thin, right thin, top double, bottom thin; pattern: pattern solid, fore_color white;align:vert center;')
        total_right_line_currency = xlwt.easyxf(
            'font: bold True, color black; borders: left thin, right thin, top double, bottom thin; pattern: pattern solid, fore_color white;align:vert center;',
            num_format_str='#,##0.00 ' + self.currency_id.symbol)

        record = self.get_record()

        if record:
            self.write({'excel_file': False})
            filename = 'Top_report.xls'
            workbook = xlwt.Workbook(encoding='utf 8')
            sheet = workbook.add_sheet('Sheet')
            for i in range(0, 120):
                sheet.col(i).width = 150 * 30

            for i in range(0, 1000):
                sheet.row(i).height = 350
            col_start = 0
            sheet.write_merge(0, 1, col_start, col_start+1, self.company_id.name+'\n'+self.company_id.street+'\n'+self.company_id.state_id.name+', '+self.company_id.country_id.name+' - '+self.company_id.zip, leap_left_header)
            sheet.row(0).height = 350 * 2
            sheet.row(2).height, sheet.row(4).height = 150, 150
            sheet.col(0).width = 2962 * 5
            start_date = datetime.strftime(self.start_date, "%d/%m/%Y")
            end_date = datetime.strftime(self.end_date, "%d/%m/%Y")
            sheet.write_merge(3, 3, col_start, col_start+1,
                              'Date From : '+start_date + '\t To : ' + end_date,
                              cell)
            if self.report_type == 'so_by_qty' or self.report_type == 'so_by_price':
                sheet.write_merge(5, 6, col_start, col_start+1, 'Top Selling Products', leap_header)
                sheet.write(7, col_start, 'Product', cell)
                if self.report_type == 'so_by_qty':
                    sheet.write(7, col_start+1, 'Quantity', cell)
                else:
                    sheet.write(7, col_start+1, 'Price', cell)
            elif self.report_type == 'po_by_qty' or self.report_type == 'po_by_price':
                sheet.write_merge(5, 6, col_start, col_start+1, 'Top Purchased Products', leap_header)
                sheet.write(7, col_start, 'Product', cell)
                if self.report_type == 'po_by_qty':
                    sheet.write(7, col_start+1, 'Quantity', cell)
                else:
                    sheet.write(7, col_start+1, 'Price', cell)
            elif self.report_type == 'top_customer':
                sheet.write_merge(5, 6, col_start, col_start+1, 'Top Customer', leap_header)
                sheet.write(7, col_start, 'Customer', cell)
                sheet.write(7, col_start+1, 'Price', cell)
            else:
                sheet.write_merge(5, 6, col_start, col_start+1, 'Top Suppliers', leap_header)
                sheet.write(7, col_start, 'Supplier', cell)
                sheet.write(7, col_start+1, 'Price', cell)

            row = 8
            total = 0

            for rec in record:
                sheet.write(row, col_start, rec[0], cell_line)
                if self.report_type == 'top_customer' or self.report_type == 'po_by_price' or self.report_type == 'so_by_price' or self.report_type == 'top_vender':
                    sheet.write(row, col_start+1, rec[1], cell_line_currency)
                else:
                    sheet.write(row, col_start + 1, rec[1], cell_line)
                total += rec[1]
                row += 1

            sheet.write(row, col_start, "Total", total_line)
            if self.report_type == 'top_customer' or self.report_type == 'po_by_price' or self.report_type == 'so_by_price' or self.report_type == 'top_vender':
                sheet.write(row, col_start+1, total, total_right_line_currency)
            else:
                sheet.write(row, col_start + 1, total, total_right_line)
            stream = BytesIO()
            workbook.save(stream)
            stream.seek(0)
            excel_file = base64.b64encode(stream.read())
            excel_file = excel_file.decode("ascii")
            stream.close()
            self.write({'excel_file': excel_file})

            return {
                'type': 'ir.actions.act_url',
                'url': 'web/content/?model=leap.top.report.wizard&download=true&field=excel_file&id=%s&filename=%s' % (self.id, filename),
                'target': 'new',
            }
        else:
            raise ValidationError(_("No Record Found !!!"))

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
