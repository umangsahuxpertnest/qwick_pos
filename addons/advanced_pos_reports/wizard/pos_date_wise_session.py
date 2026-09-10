from odoo import fields, models



class PosSaleDateWiseDate(models.TransientModel):
    """Generate wizard for generate ongoing session report"""
    _name = 'pos.sale.date.wise'
    _description = 'Point of Sale Offline Session Report'


    start_date = fields.Datetime(string='Start Time')
    end_date = fields.Datetime(string='End Time')

    def action_generate_date_report(self):
        """Function to generate ongoing session report"""
        data = {'start_date': self.start_date, 'end_date':self.end_date}
        return self.env.ref(
            'advanced_pos_reports.pos_date_wise_session_report').report_action(
            [], data=data)

