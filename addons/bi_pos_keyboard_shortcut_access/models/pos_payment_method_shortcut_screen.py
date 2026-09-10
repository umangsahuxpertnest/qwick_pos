# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

class POSPaymentShortcutScreen(models.Model):
	_name = 'pos.payment.method.shortcut.screen'
	_description = "Shortcut Screen Payment Method"
	_rec_name = "payment_method_id"
	
	payment_method_id = fields.Many2one('pos.payment.method',required=True)
	payment_shortcut_screen_type = fields.Selection(
		[('payment_screen', 'Payment Screen')], 
		string=" Shortcut Screen Type", default="payment_screen",required=True)
	key_string = fields.Char(string="Shortcut Key")

	@api.onchange('payment_method_id')
	def _onchange_payment_method_id(self):
		for rec in self:
			if rec.payment_method_id.is_cash_count == True:
				rec.update({'key_string': 'Control'})
			elif rec.payment_method_id.is_cash_count == False and rec.payment_method_id.split_transactions == False:								
				rec.update({'key_string': 'B'})
			elif rec.payment_method_id.is_cash_count == False and rec.payment_method_id.split_transactions == True:								
				rec.update({'key_string': 'A'})

			key_obj = self.env['pos.payment.method.shortcut.screen'].search([])

			for val in key_obj:
				if val.payment_method_id == rec.payment_method_id:
					raise ValidationError(('Payment Method is already added for another Shortcut Screen.'))

	@api.model
	def _load_pos_data_fields(self, config_id):
		return ['payment_method_id','payment_shortcut_screen_type','key_string']

	def _load_pos_data(self, data):
		domain = []
		fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
		data = self.search_read(domain, fields, load=False)
		return {
			'data': data,
			'fields': fields
		}