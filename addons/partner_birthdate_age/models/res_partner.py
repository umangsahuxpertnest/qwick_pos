from odoo import models, fields, api
from datetime import date

class ResPartner(models.Model):
    _inherit = 'res.partner'

    birthdate = fields.Date(string="Birthdate")
    age = fields.Integer(string="Age", compute="_compute_age", store=True)

    @api.depends('birthdate')
    def _compute_age(self):
        for record in self:
            if record.birthdate:
                today = date.today()
                birthdate = record.birthdate
                record.age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
            else:
                record.age = 0
