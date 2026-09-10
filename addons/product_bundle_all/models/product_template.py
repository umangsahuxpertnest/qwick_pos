# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

import math
from odoo import api, fields, models
import sys


class ProductTemplate(models.Model):
	_inherit = 'product.template'

	is_pack = fields.Boolean(string='Is Combo Pack')
	cal_pack_price = fields.Boolean(string='Calculate Combo Pack Price')
	cal_pack_cost_price = fields.Boolean(string='Calculate Combo Pack Cost Price')
	pack_ids = fields.One2many(comodel_name='product.pack', inverse_name='bi_product_template', string='Combo Pack')

	@api.onchange('cal_pack_price','pack_ids')
	def _onchange_list_price(self):
		total = 0
		if self.is_pack and self.cal_pack_price and self.pack_ids:
			for pack in self.pack_ids:
				if pack.product_id:
					total += pack.product_id.list_price * pack.qty_uom
					self.list_price = total

	@api.onchange('cal_pack_cost_price','pack_ids')
	def _onchange_cost_price(self):
		if self.is_pack and self.pack_ids and self.cal_pack_cost_price:
			total_cost = 0
			for pack in self.pack_ids:
				total_cost += pack.product_id.standard_price * pack.qty_uom
			self.standard_price = total_cost


	@api.model_create_multi
	def create(self, vals_list):
		total = 0
		standard_price = 0
		res = super(ProductTemplate, self).create(vals_list)
		for vals in vals_list:
			# if res.cal_pack_price:
			if 'pack_ids' in vals or 'cal_pack_price' in vals:
				for pack_product in res.pack_ids:
					qty = pack_product.qty_uom
					price = pack_product.product_id.list_price
					total += qty * price
					if total > 0:
						res.list_price = total

			# if res.cal_pack_cost_price:
			if 'pack_ids' in vals or 'cal_pack_cost_price' in vals:
				for pack_product in res.pack_ids:
					qty = pack_product.qty_uom
					price = pack_product.product_id.standard_price
					standard_price += qty * price
					if standard_price > 0:
						res.standard_price = standard_price
		return res



	def write(self, vals):
		total = 0
		standard_price = 0
		res = super(ProductTemplate, self).write(vals)
		for pk in self:
			if pk.cal_pack_price:
				if 'pack_ids' in vals or 'cal_pack_price' in vals:
					for pack_product in pk.pack_ids:
						qty = pack_product.qty_uom
						price = pack_product.product_id.list_price
						total += qty * price
						if total > 0:
							self.list_price = total

			if pk.cal_pack_cost_price:
				if 'pack_ids' in vals or 'cal_pack_cost_price' in vals:
					for pack_product in pk.pack_ids:
						qty = pack_product.qty_uom
						price = pack_product.product_id.standard_price
						standard_price += qty * price
						if standard_price > 0:
							self.standard_price = standard_price
		return res

	def _compute_quantities_dict(self):
		prod_available = super(ProductTemplate, self)._compute_quantities_dict()
		product_data = self.env['product.template'].search([('is_pack', '=', True)], limit=1)
		if product_data:
			for template in self:
				incoming_qty = 0
				outgoing_qty = 0
				if template.is_pack == True:
					qty_available = 0.0
					virtual_available = 0.0
					for pid in template.pack_ids.filtered(lambda x: x.product_id.is_storable):
						if not pid.qty_uom == 0.0:
							temp = math.floor(pid.product_id.qty_available / pid.qty_uom)
							temp2 = math.floor(pid.product_id.virtual_available / pid.qty_uom)

							if qty_available == 0.0:
								qty_available = temp
							elif qty_available < temp:
								qty_available = qty_available
							elif temp < qty_available:
								qty_available = temp

							if virtual_available == 0.0:
								virtual_available = temp2
							elif virtual_available < temp2:
								virtual_available = virtual_available
							elif temp2 < virtual_available:
								virtual_available = temp2
						else:
							qty_available = 0.0
							virtual_available = 0.0

						incoming_qty += pid.product_id.incoming_qty
						outgoing_qty += pid.product_id.outgoing_qty

					qty_available = qty_available
					virtual_available = virtual_available
					prod_available[template.id] = {
						"qty_available": qty_available,
						"virtual_available": virtual_available,
						"incoming_qty": incoming_qty,
						"outgoing_qty": outgoing_qty,
					}
		return prod_available
