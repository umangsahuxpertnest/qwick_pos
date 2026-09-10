from odoo import api, fields, models
import sys
from datetime import datetime, timedelta

class ReportPosOfflineSession(models.AbstractModel):
    """Generate ongoing session report of pos"""
    _name = 'report.advanced_pos_reports.pos_date_session_report_template'
    _description = "Ongoing POS Session Report"

    def get_date_sessions_details(self, date=False, end_date=False):
        print(date,'=date')
        total_sale = 0
        total_product_sale = 0
        total_amount_tax = 0
        total_void_sale_item = 0
        total_void_sale = 0
        total_refund_order = 0
        total_refund_amount = 0
        total_sale_amount = 0
        total_in_house  = 0
        total_in_house_item  = 0
        total_count_card_payment  = 0
        total_card_payment  = 0
        total_cash_payment  = 0
        total_count_cash_payment  = 0
        if date:
            pos_payment_method = self.env['pos.order'].search([('date_order', '>=', date),('date_order','<=', end_date),('state','in',('done','paid'))])
            date_str = date # Or just "2025-05-12" if no time
            print(date_str,'=date_str')
            dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")  # Adjust format as needed
            current_date = dt.date()

            for rec in pos_payment_method:
                for data_rec in rec:
                    pos_payment_method = self.env['pos.payment'].search([('pos_order_id', '=', data_rec.id)])
                    for rec_type in pos_payment_method:
                        if rec_type.payment_method_id.name == 'Card':
                            total_count_card_payment += 1
                            total_card_payment += rec_type.amount
                        elif rec_type.payment_method_id.name == 'Cash':
                            total_count_cash_payment += 1
                            total_cash_payment += rec_type.amount

            pos_in_house_order = self.env['pos.order'].search([('date_order', '>=', date),('date_order','<=', end_date),('state','=','in_house')])
            for rec_in_house in pos_in_house_order:
                total_in_house  += 1
            for rec_in_house in pos_in_house_order.lines:
                total_in_house_item  += 1


            pos_order = self.env['pos.order'].search([('date_order', '>=', date),('date_order','<=', end_date),('amount_total','>',0),('state','in',('done','paid'))])
            for rec_date in pos_order:
                total_sale += 1
                total_amount_tax += rec_date.amount_tax
                total_sale_amount += rec_date.amount_total
            for rec_product_line in pos_order.lines:
                if rec_product_line.product_id.type == 'consu':
                    total_product_sale += 1

            pos_cancel_order = self.env['pos.order'].search([('date_order', '>=', date),('date_order','<=', end_date),('state','=','cancel')])
            for rec in pos_cancel_order:
                total_void_sale += 1
            # for rec_product_line in pos_cancel_order.lines:
            #     if rec_product_line.product_id.type == 'consu':
            #         total_void_sale_item += 1
            #         total_sale_amount += round(rec_product_line.price_subtotal,2)

            pos_paid_order = self.env['pos.order'].search([('date_order', '>=', date),('date_order','<=', end_date),('amount_total','<',0),('state','in',('done','paid'))])
            for rec in pos_paid_order:
                total_refund_order += 1


                total_refund_amount += abs(rec.amount_total)
        return {
            'date':date,
            'current_date':current_date,
            'total_sale':total_sale,
            'total_amount_tax':total_amount_tax,
            'total_card_payment':total_card_payment,
            'total_count_cash_payment':total_count_cash_payment,
            'total_in_house_item':total_in_house_item,
            'total_in_house':total_in_house,
            'total_count_card_payment':total_count_card_payment,
            'total_cash_payment':total_cash_payment,
            'total_product_sale':total_product_sale,
            'total_void_sale':total_void_sale,
            'total_void_sale_item':total_void_sale_item,
            'total_refund_order':total_refund_order,
            'total_sale_amount':total_sale_amount,
            'total_refund_amount':total_refund_amount,
        }

    @api.model
    def _get_report_values(self, docids, data=None):
        """Get ongoing session report values"""
        data = dict(data or {})
        data.update(self.get_date_sessions_details(data['start_date'],data['end_date']))

        return data
