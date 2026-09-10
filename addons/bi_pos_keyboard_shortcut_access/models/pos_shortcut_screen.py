# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

class POSShortcutScreen(models.Model):
	_name = 'pos.shortcut.screen'
	_description = "POS Shortcut Screen"
	_rec_name = "shortcut_screen_value_id"

	shortcut_screen_value_id = fields.Many2one('shortcut.value', string="Shortcut Value", required=True)
	shortcut_screen_type = fields.Selection([
		('product_screen','Product Screen'),
		('customer_screen','Customer Screen'),
		('payment_screen','Payment Screen'),      
		('receipt_screen','Receipt Screen'),      
		('order_screen','Order Screen'),  
		('all','All'),  
		], string='Shortcut Screen Type', required=True)
	key_string = fields.Char(string="Shortcut Key")
	screen_value_ids = fields.Many2many('shortcut.value', string="Shortcut Values")

	@api.model
	def _load_pos_data_fields(self, config_id):
		return ['shortcut_screen_value_id','shortcut_screen_type','key_string','screen_value_ids']

	def _load_pos_data(self, data):
		domain = []
		fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
		data = self.search_read(domain, fields, load=False)
		return {
			'data': data,
			'fields': fields
		}


	@api.onchange('shortcut_screen_type')
	def _onchange_shortcut_screen_type(self):
		domain = False

		if(self.shortcut_screen_type == "product_screen"):
			domain = self.env['shortcut.value'].search([('product_flag', '=', True)])
		elif(self.shortcut_screen_type == "customer_screen"):
			domain = self.env['shortcut.value'].search([('customer_flag', '=', True)])
		elif(self.shortcut_screen_type == "payment_screen"):
			domain = self.env['shortcut.value'].search([('payment_flag', '=', True)])
		elif(self.shortcut_screen_type == "receipt_screen"):
			domain = self.env['shortcut.value'].search([('receipt_flag', '=', True)])
		elif(self.shortcut_screen_type == "order_screen"):
			domain = self.env['shortcut.value'].search([('order_flag', '=', True)])
		elif(self.shortcut_screen_type == "all"):
			domain = self.env['shortcut.value'].search([('all_flag', '=', True)])
		if domain:
			values = self.env['shortcut.value'].sudo().search([('id', 'in',domain.ids)])
			self.screen_value_ids = [(6, 0, values.ids)]

	@api.onchange('shortcut_screen_value_id')
	def _onchange_shortcut_screen_value_id(self):
		for rec in self:
			if rec.shortcut_screen_value_id.name == 'Go To Payment Screen':
				rec.update({'key_string': 'P'})
			if rec.shortcut_screen_value_id.name == 'Select Quantity Mode':
				rec.update({'key_string': 'Q'})
			if rec.shortcut_screen_value_id.name == 'Select Discount Mode':
				rec.update({'key_string': 'D'})
			if rec.shortcut_screen_value_id.name == 'Select Price Mode':
				rec.update({'key_string': 'R'})
			if rec.shortcut_screen_value_id.name == 'Search Product':
				rec.update({'key_string': 'F'})
			if rec.shortcut_screen_value_id.name == 'Select Up OrderLine':
				rec.update({'key_string': 'ArrowUp'})
			if rec.shortcut_screen_value_id.name == 'Select Down OrderLine':
				rec.update({'key_string': 'ArrowDown'})

			if rec.shortcut_screen_value_id.name == 'Search Customer':
				rec.update({'key_string': 'F'})
			if rec.shortcut_screen_value_id.name == 'Edit Customer':
				rec.update({'key_string': 'E'})
			if rec.shortcut_screen_value_id.name == 'Save Customer':
				rec.update({'key_string': 'S'})
			if rec.shortcut_screen_value_id.name == 'Create Customer':
				rec.update({'key_string': '+'})

			if rec.shortcut_screen_value_id.name == 'Validate Order':
				rec.update({'key_string': 'V'})
			if rec.shortcut_screen_value_id.name == 'Delete paymentline':
				rec.update({'key_string': 'Delete'})
			if rec.shortcut_screen_value_id.name == 'Select up paymentline':
				rec.update({'key_string': 'ArrowUp'})
			if rec.shortcut_screen_value_id.name == 'Select down paymentline':
				rec.update({'key_string': 'ArrowDown'})
			if rec.shortcut_screen_value_id.name == '+10':
				rec.update({'key_string': 'F10'})
			if rec.shortcut_screen_value_id.name == '+20':
				rec.update({'key_string': 'F2'})
			if rec.shortcut_screen_value_id.name == '+50':
				rec.update({'key_string': 'F3'})

			if rec.shortcut_screen_value_id.name == 'Next Order':
				rec.update({'key_string': 'N'})

			if rec.shortcut_screen_value_id.name == 'Go to Order Screen':
				rec.update({'key_string': 'G'})
			if rec.shortcut_screen_value_id.name == 'Search Order':
				rec.update({'key_string': 'F'})
			if rec.shortcut_screen_value_id.name == 'Destory Current Order':
				rec.update({'key_string': 'Delete'})

			if rec.shortcut_screen_value_id.name == 'Go To Customer Screen':
				rec.update({'key_string': 'C'})
			if rec.shortcut_screen_value_id.name == 'Go to Previous Screen':
				rec.update({'key_string': 'Escape'})


			key_obj = self.env['pos.shortcut.screen'].search([])

			for val in key_obj:
				if val.shortcut_screen_value_id.name == rec.shortcut_screen_value_id.name:
					raise ValidationError(('Shortcut Value is already added for another Shortcut Screen.'))
		return


class ShortcutValue(models.Model):
	_name = 'shortcut.value'
	_description = "Shortcut Value"
	_rec_name = "name"

	name = fields.Char(string="Shourtcut Value")

	product_flag = fields.Boolean(string="Product Flag")
	customer_flag = fields.Boolean(string="Customer Flag")
	payment_flag = fields.Boolean(string="Payment Flag")
	receipt_flag = fields.Boolean(string="Receipt Flag")
	order_flag = fields.Boolean(string="Order Flag")
	all_flag = fields.Boolean(string="All Flag")


	@api.model
	def _load_pos_data_fields(self, config_id):
		return ['name','product_flag','customer_flag','payment_flag','receipt_flag','order_flag','all_flag']

	def _load_pos_data(self, data):
		domain = []
		fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
		data = self.search_read(domain, fields, load=False)
		return {
			'data': data,
			'fields': fields
		}