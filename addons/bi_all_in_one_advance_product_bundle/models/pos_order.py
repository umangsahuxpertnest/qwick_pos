# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from itertools import groupby

class PosOrder(models.Model):
	_inherit = 'pos.order'

	def _create_invoice(self, move_vals):
		res = super(PosOrder,self)._create_invoice(move_vals)
		for inv in res :
			invoice = inv
			config_id = self.config_id
			values = []
			invoice_lines = self.env['account.move.line']
			if config_id.pos_invoice_option_pack == 'main_budle_items' :
				for line in invoice.invoice_line_ids :
					if line.product_id.is_pack == True :
						for pack in line.product_id.pack_ids :
							vals = {    
								'product_id' : pack.product_id.id, 
								'quantity' : line.quantity * pack.qty_uom,
								'price_unit' :0 ,
								'name': pack.product_id.name,
								'move_id' : inv.id,
								'account_id': line.account_id.id,
								'product_uom_id':  pack.product_id.uom_id.id,
								'tax_ids' :line.tax_ids.ids 
							}
							values.append((0,0,vals))
				invoice.write({'invoice_line_ids' :values })
		return res

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
