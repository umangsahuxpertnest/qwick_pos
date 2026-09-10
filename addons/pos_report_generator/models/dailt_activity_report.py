import io
import json
from odoo import api, fields, models

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class DailyActivityReport(models.Model):
    """ Pos_report generating model """
    _name = "pos.daily.activity"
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
        select ps.id,pc."name" as PoS,rp."name" ,ps.name,ps.start_at, ps.stop_at,
        ps.cash_register_balance_start as Opening, ps.cash_register_balance_end_real as Closing,
        ps.cash_register_balance_start + sum(aml.amount_residual) as ExpectedCash,
        ps.cash_register_balance_end_real - ps.cash_register_balance_start - sum(aml.amount_residual) as CashDiff,
        sum(case when aml."name" like '%-out-%' then aml.amount_residual else 0 end) as CashOut,
        sum(case when aml."name" like '%-in-%' then aml.amount_residual else 0 end) as CashIn,
        sum(case when aml."name" = ps.name then aml.amount_residual else 0 end) as Sale,
        sum(case when aml."name" = ps.name and aj.type = 'cash' then aml.amount_residual else 0 end) as CashSale,
        sum(case when aml."name" like '%' || ps.name || '%' and aj.type = 'bank' then aml.amount_residual else 0 end) as BankSale,
        sum(case when aml."name" like '%' || ps.name || '%' and aj.type = 'miscellaneous' then aml.amount_residual else 0 end) as CreditSale
        from pos_session ps
        join account_move_line aml on aml.name like '%' || ps.name || '%'
        join account_journal aj on aml.journal_id = aj.id 
        join pos_config pc on pc.id = ps.config_id 
        join res_users ru on ru.id = ps.user_id 
        join res_partner rp on rp.id = ru.partner_id 
        where ps.stop_at is not null 
    """
        if date_1:
            query += "AND (ps.start_at >= '%s') " % date_1
            term = 'AND '
        if date_2:
            query += term + "(ps.stop_at <= '%s') " % date_2

        query += 'group by ps.id,pc."name",rp."name"  order by ps.name'
        self.env.cr.execute(query, [])
        result = self.env.cr.fetchall()
        print("Daily Sales",result)
        return result