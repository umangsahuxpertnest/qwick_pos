# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import json
import logging
import pprint
import random
import requests
import string
from werkzeug.exceptions import Forbidden
from datetime import datetime
from werkzeug.security import generate_password_hash
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError
import secrets
import re

_logger = logging.getLogger(__name__)

class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    def _get_payment_terminal_selection(self):
        return super(PosPaymentMethod, self)._get_payment_terminal_selection() + [('pax', 'PAX Terminal')]

    module_pos_pax_id = fields.Many2one('pax.master', string='Select Pax Terminal ', store=True)
    module_pos_pax_name = fields.Char('pax.master', related='module_pos_pax_id.name', store=True)
    module_pos_pax_ip = fields.Char('pax.master', related='module_pos_pax_id.ip', store=True)
    module_pos_pax_port = fields.Char('pax.master', related='module_pos_pax_id.port', store=True)
    module_pos_pax_protocol = fields.Selection('pax.master', related='module_pos_pax_id.protocol', store=True)

    @api.model
    def _load_pos_data_fields(self, config_id):
        result = super()._load_pos_data_fields(config_id)
        result.extend(['module_pos_pax_id','module_pos_pax_name','module_pos_pax_ip','module_pos_pax_port','module_pos_pax_protocol'])
        return result