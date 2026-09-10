# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

import re

from odoo import fields, models, api
from odoo.exceptions import ValidationError


class AddEmailToSessionReport(models.Model):
    _name = 'add.session.email.repot'
    _description = 'Session Report Email Recipient'
    _rec_name = 'email'
    _order = 'name, email'

    name = fields.Char(string='Recipient Name')
    email = fields.Char(string='Email', required=True)
    active = fields.Boolean(string='Active', default=True)

    _sql_constraints = [
        ('email_unique', 'unique(email)',
         'This email address is already in the recipient list.'),
    ]

    @api.constrains('email')
    def _check_email_format(self):
        pattern = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
        for record in self:
            if record.email and not pattern.match(record.email.strip()):
                raise ValidationError(
                    "Please enter a valid email address: %s" % record.email)