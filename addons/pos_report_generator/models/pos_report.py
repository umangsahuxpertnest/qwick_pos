import io
import json
from odoo import api, fields, models

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class PosReportGenerator(models.Model):
    """ Pos_report generating model """
    _name = "pos.report"
    _description = "Model to generate Point of Sale report."

    pos_report = fields.Char(string="PoS Report", help="Point Of Sale Report")
    date_from = fields.Datetime(string="Date From", help="Date From")
    date_to = fields.Datetime(string="Date to", help="Date To")
    

    @api.model
    def compute_daily_sales(self, filters):
       
        date_1 = filters.get("date_1")
        date_2 = filters.get("date_2")

        print(date_1,date_2)

        # Define the GROUP BY clause based on the selection
    

        query = """
        select pc."name" as POS,po.cashier,ps.name as session,po.pos_reference,po.date_order,
			pt.name->>'en_US' as ProductName,
			cps.name,
			pt.default_code,
            pol.price_subtotal amount_before_tax,
            (pol.price_subtotal_incl - pol.price_subtotal) amount_tax,
            pol.price_subtotal_incl amount_total,
            pol.qty,
        	COALESCE((select 'Y'
        	from pos_payment_method pm
	        	left join pos_payment pp on pp.pos_order_id =po.id
	        	where pm.id =pp.payment_method_id
	        	and pm.name->>'en_US' = 'Cash'
        	limit 1),'N') as Cash,
        	COALESCE((select 'Y'
        	from pos_payment_method pm
	        	left join pos_payment pp on pp.pos_order_id =po.id
	        	where pm.id =pp.payment_method_id
	        	and pm.name->>'en_US' = 'Credit'
        	limit 1),'N') as Credit,
        	COALESCE((select 'Y'
        	from pos_payment_method pm
	        	left join pos_payment pp on pp.pos_order_id =po.id
	        	where pm.id =pp.payment_method_id
	        	and (pm.name->>'en_US' = 'PAX Terminal' or pm.name->>'en_US' = 'Card')
        	limit 1),'N') as Card
            from pos_order as po
            left join pos_session ps on po.session_id = ps.id
            left join pos_config pc on pc.id =po.config_id
            left join pos_order_line pol on po.id = pol.order_id
            left join product_product pp on pol.product_id = pp.id
            left join product_template pt ON pp.product_tmpl_id =  pt.id
            left join cr_product_size cps ON pt.cr_size = cps.id
    """
        if date_1:
            query += "Where (po.date_order >= '%s') " % date_1
            term = 'AND '
        if date_2:
            query += term + "(po.date_order <= '%s') " % date_2


        self.env.cr.execute(query, [])
        result = self.env.cr.fetchall()
        print("Daily Sales",result)
        return result