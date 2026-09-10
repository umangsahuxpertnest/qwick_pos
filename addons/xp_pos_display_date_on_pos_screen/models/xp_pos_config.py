# -*- coding: utf-8 -*-
from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo import fields, models,tools,api
import logging


class XpResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    alcohol_cutoff_month = fields.Integer(string='Alcohol Cutoff Month',   config_parameter="xp_pos_display_date_on_pos_screen.alcohol_cutoff_month")
    alcohol_cutoff_years = fields.Integer(string='Alcohol Cutoff Years' , config_parameter="xp_pos_display_date_on_pos_screen.alcohol_cutoff_years")
    tobacco_cutoff_month = fields.Integer(string='Tobacco Cutoff Month', config_parameter="xp_pos_display_date_on_pos_screen.tobacco_cutoff_month")
    tobacco_cutoff_years = fields.Integer(string='Tobacco Cutoff Years', config_parameter="xp_pos_display_date_on_pos_screen.tobacco_cutoff_years")


    def action_calculate_tobacco_cutoff(self):
        data = self.env['pos.config'].search([])
        for rec in data:
            rec.update_tobacco_cutoff_date()


    def action_calculate_alcohol_cutoff(self):
        data = self.env['pos.config'].search([])
        for rec in data:
            rec.update_alcohol_cutoff_date()



class xp_pos_config(models.Model):
    _inherit = 'pos.config'

    alcohol_cutoff_date = fields.Date(string="Alcohol Cutoff Date", compute='update_alcohol_cutoff_date',   default=fields.Date.today(),  store=False)
    tobacco_cutoff_date = fields.Date(string="Tobacco Cutoff Date", compute='update_tobacco_cutoff_date',   default=fields.Date.today(),  store=False)
    future_date = fields.Date(string="Future Date")

    @api.depends()
    def update_alcohol_cutoff_date(self):
        # Get and safely convert values
        month_str = self.env['ir.config_parameter'].sudo().get_param(
            'xp_pos_display_date_on_pos_screen.alcohol_cutoff_month', default='0')
        year_str = self.env['ir.config_parameter'].sudo().get_param(
            'xp_pos_display_date_on_pos_screen.alcohol_cutoff_years', default='21')

        try:
            alcohol_cutoff_month = int(month_str)
            alcohol_cutoff_years = int(year_str)
        except ValueError:
            alcohol_cutoff_month = 0
            alcohol_cutoff_years = 21

        current_date = fields.Date.today()
        future_date = current_date - relativedelta(
            years=alcohol_cutoff_years, months=alcohol_cutoff_month)

        for record in self.search([]):
            datetime_future_date = datetime.combine(future_date, datetime.min.time())
            record.alcohol_cutoff_date = datetime_future_date

    @api.depends()
    def update_tobacco_cutoff_date(self):
        # Fetch and convert to integers
        month_str = self.env['ir.config_parameter'].sudo().get_param(
            'xp_pos_display_date_on_pos_screen.tobacco_cutoff_month', default='0')
        year_str = self.env['ir.config_parameter'].sudo().get_param(
            'xp_pos_display_date_on_pos_screen.tobacco_cutoff_years', default='21')

        try:
            tobacco_cutoff_month = int(month_str)
            tobacco_cutoff_years = int(year_str)
        except ValueError:
            tobacco_cutoff_month = 0
            tobacco_cutoff_years = 21

        # Get today's date
        current_date = fields.Date.today()

        # Subtract years and months safely
        future_date = current_date - relativedelta(
            years=tobacco_cutoff_years, months=tobacco_cutoff_month)

        # Update all pos.config records
        for record in self.search([]):
            record.tobacco_cutoff_date = datetime.combine(future_date, datetime.min.time())