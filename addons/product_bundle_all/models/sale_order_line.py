# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, models
from odoo.exceptions import UserError
from odoo.tools import float_compare
from odoo.exceptions import ValidationError


class InheritSaleOrder(models.Model):
	_inherit = 'sale.order'

	
	def _compute_is_product_milestone(self):
		product_data = self.env['product.template'].search([('is_pack', '=', True)], limit=1)
		if product_data:
			for order in self:
				if order.order_line.product_id.pack_ids:
				  order.is_product_milestone = order.order_line.product_id.pack_ids.product_id.filtered(lambda p: p.service_policy == 'delivered_milestones')
				else:
					order.is_product_milestone = order.order_line.product_id.filtered(lambda p: p.service_policy == 'delivered_milestones')
		else:
			return super(InheritSaleOrder, self)._compute_is_product_milestone()

	def action_confirm(self):
		product_data = self.env['product.template'].search([('is_pack', '=', True)], limit=1)
		if product_data:
			for line in self.order_line:
				for pro in line.product_id.pack_ids :
					if pro.product_id.service_policy =='delivered_milestones' and pro.product_id.service_tracking == 'project_only':
						if pro.product_id.project_template_id.id :
							new_project =  pro.product_id.project_template_id.copy()
							new_project.write({
								'sale_line_id': line.id,
								'name' :self.display_name + " " + " - "+ pro.name or '',
							})
							for task in new_project.task_ids :
								task.update({
									'sale_order_id' : line.order_id.id,
									'sale_line_id' :line.id
									})

							line.order_id.write({
								'tasks_ids': [(4, task.id) for task in new_project.task_ids],
								'project_id': new_project.id,})
						else: 
							new_project = self.env['project.project'].create({
								'name' : self.display_name + " " + " - "+ pro.name or '',
								'partner_id' : self.partner_id.id,
								'company_id': self.company_id.id,
								})
							line.order_id.write({
							 'project_id': new_project.id,})
						new_milestone = self.env['project.milestone'].create({
							'name': pro.name ,
							'project_id': pro.product_id.project_template_id.id or new_project.id,
							'sale_line_id' : line.id,
							'quantity_percentage': 1,
							'deadline' : False,
							'is_reached' : False
						})
						line.order_id.write({
							'is_product_milestone': True,
							
						})              
	 
					elif pro.product_id.service_policy =='delivered_milestones' and pro.product_id.service_tracking == 'task_in_project':
						if pro.product_id.project_template_id.id :
							new_project =  pro.product_id.project_template_id.copy()
							new_project.sudo().write({
								'name' :self.display_name + " " + " - "+ pro.name or '',
								'sale_line_id': line.id,
							})
							task_id = self.env['project.task'].create({
								'name': pro.name or '',
								'project_id': new_project.id,
								'sale_order_id' : line.order_id.id,
								'partner_id' : self.partner_id.id,
								'user_ids' : [(6,0,[])],
							})
						else:
							new_project = self.env['project.project'].create({
									'name' : self.display_name + " " + " - "+ pro.name or '',
									'partner_id' : self.partner_id.id,
									'company_id': self.company_id.id,
									})
							task_id = self.env['project.task'].create({
								'name': pro.name or '',
								'project_id': new_project.id,
								'sale_line_id': line.id,
								'sale_order_id' : line.order_id.id,
								'partner_id' : self.partner_id.id,
								'user_ids' : [(6,0,[])],
							})
						new_milestone = self.env['project.milestone'].create({
							'name': pro.name ,
							'project_id': pro.product_id.project_template_id.id or new_project.id,
							'sale_line_id' : line.id,
							'quantity_percentage': 1,
							'deadline' : False,
							'is_reached' : False
						})
						line.order_id.write({
							'is_product_milestone': True,
							'project_id': new_project.id,
						})
						for task in new_project.task_ids :
							task.update({
								'milestone_id':new_milestone.id,
								'sale_order_id' : line.order_id.id,
								'sale_line_id' :line.id
								})  

					elif pro.product_id.service_tracking == 'task_global_project':
					
						task_id = self.env['project.task'].create({
							'name': self.display_name + " " + " - "+ pro.name or '',
							'project_id': pro.product_id.project_id.id,
							'sale_order_id' : line.order_id.id,
							'partner_id' : self.partner_id.id,
							'user_ids' : [(6,0,[])],
							'sale_line_id' :line.id
						})
				   
						line.order_id.write({
							'tasks_ids' : [(4,task_id.id)],
							'project_id': pro.product_id.project_id.id,
						})


					elif pro.product_id.service_tracking == 'project_only':
						if pro.product_id.project_template_id.id :
							new_project =  pro.product_id.project_template_id.copy()
							new_project.write({
								'sale_line_id': line.id,
								'name' :self.display_name + " " + " - "+ pro.name or '',
							})
							for task in new_project.task_ids :
								task.update({
									'sale_order_id' : line.order_id.id,
									'sale_line_id' :line.id
									})
							line.order_id.write({
								'tasks_ids': [(4, task.id) for task in new_project.task_ids],
								'project_id': new_project.id,
							})
						else: 
							new_project = self.env['project.project'].create({
								'name' : self.display_name + " " + " - "+ pro.name or '',
								'partner_id' : self.partner_id.id,
								'company_id': self.company_id.id,
								})
							line.order_id.write({
								'project_id': new_project.id,
							})
							

					elif pro.product_id.service_tracking == 'task_in_project':
						if pro.product_id.project_template_id.id :
							new_project =  pro.product_id.project_template_id.copy()
							new_project.sudo().write({
								'name' :self.display_name + " " + " - "+ pro.name or '',
								'sale_line_id': line.id,
							})
							task_id = self.env['project.task'].create({
								'name': pro.name or '',
								'project_id': new_project.id,
								'sale_order_id' : line.order_id.id,
								'partner_id' : self.partner_id.id,
								'user_ids' : [(6,0,[])],
							})
							for task in new_project.task_ids :
								task.update({
									'sale_order_id' : line.order_id.id,
									'sale_line_id' :line.id
									})
							line.order_id.write({
								'project_id': new_project.id,
							})
						else:
							new_project = self.env['project.project'].create({
								'name' : self.display_name + " " + " - "+ pro.name or '',
								'partner_id' : self.partner_id.id,
								'company_id': self.company_id.id,
								})
							task_id = self.env['project.task'].create({
								'name': pro.name or '',
								'project_id': new_project.id,
								'sale_line_id': line.id,
								'sale_order_id' : line.order_id.id,
								'partner_id' : self.partner_id.id,
								'user_ids' : [(6,0,[])],
							})
							line.order_id.write({
								'project_id': new_project.id,
							})

						
		return super(InheritSaleOrder, self).action_confirm()

class SaleOrderLine(models.Model):
	_inherit = 'sale.order.line'

	def _action_launch_stock_rule(self, previous_product_uom_qty=False):
		product_data = self.env['product.template'].search([('is_pack', '=', True)], limit=1)
		if product_data:
			precision = self.env['decimal.precision'].precision_get('Product Unit of Measure')
			procurements = []
			errors = []
			for line in self:
				if line.state != 'sale' or not line.product_id.type == 'consu':
					continue
				qty = line._get_qty_procurement(previous_product_uom_qty)
				if float_compare(qty, line.product_uom_qty, precision_digits=precision) >= 0:
					continue

				group_id = line._get_procurement_group()

				if not group_id:
					group_id = self.env['procurement.group'].create(line._prepare_procurement_group_vals())
					line.order_id.procurement_group_id = group_id
				else:
					if line.product_id.pack_ids:
						values = line._prepare_procurement_values(group_id=line.order_id.procurement_group_id)
						for val in values:
							try:
								pro_id = self.env['product.product'].browse(val.get('product_id'))
								stock_id = self.env['stock.location'].browse(val.get('partner_dest_id'))
								product_uom_obj = self.env['uom.uom'].browse(val.get('product_uom'))
								procurements.append(self.env['procurement.group'].Procurement(
									pro_id, 0, product_uom_obj,
									line.order_id.partner_shipping_id.property_stock_customer,
									val.get('name'), val.get('origin'), line.order_id.company_id, val
								))
							except UserError as error:
								errors.append(error.name)
					else:
						updated_vals = {}
						if group_id.partner_id != line.order_id.partner_shipping_id:
							updated_vals.update({'partner_id': line.order_id.partner_shipping_id.id})
						if group_id.move_type != line.order_id.picking_policy:
							updated_vals.update({'move_type': line.order_id.picking_policy})
						if updated_vals:
							group_id.write(updated_vals)

				if line.product_id.pack_ids:
					values = line._prepare_procurement_values(group_id=line.order_id.procurement_group_id)
					for val in values:
						try:
							pro_id = self.env['product.product'].browse(val.get('product_id'))
							stock_id = self.env['stock.location'].browse(val.get('partner_dest_id'))
							product_uom_obj = self.env['uom.uom'].browse(val.get('product_uom'))
							procurements.append(self.env['procurement.group'].Procurement(
								pro_id, val.get('product_qty'), product_uom_obj,
								line.order_id.partner_shipping_id.property_stock_customer,
								val.get('name'), val.get('origin'), line.order_id.company_id, val
							))
						except UserError as error:
							errors.append(error.name)
				else:
					values = line._prepare_procurement_values(group_id=group_id)
					product_qty = line.product_uom_qty - qty
					line_uom = line.product_uom
					quant_uom = line.product_id.uom_id
					product_qty, procurement_uom = line_uom._adjust_uom_quantities(product_qty, quant_uom)
					procurements.append(self.env['procurement.group'].Procurement(
						line.product_id, product_qty, procurement_uom,
						line.order_id.partner_shipping_id.property_stock_customer,
						line.name, line.order_id.name, line.order_id.company_id, values
					))

			if procurements:
				self.env['procurement.group'].run(procurements)

			orders = list(set(x.order_id for x in self))
			for order in orders:
				reassign = order.picking_ids.filtered(
					lambda x: x.state == 'confirmed' or (x.state in ['waiting', 'assigned'] and not x.printed))
				if reassign:
					reassign.action_assign()

			return True
		else:
			return super(SaleOrderLine, self)._action_launch_stock_rule(previous_product_uom_qty=previous_product_uom_qty)

	def _prepare_procurement_values(self, group_id):
		res = super(SaleOrderLine, self)._prepare_procurement_values(group_id=group_id)
		values = []
		product_data = self.env['product.template'].search([('is_pack', '=', True)], limit=1)
		if product_data:
			if self.product_id.pack_ids:
				for item in self.product_id.pack_ids:
					line_route_ids = self.env['stock.route'].browse(self.route_id.id)
					values.append({
						'name': item.product_id.name,
						'origin': self.order_id.name,
						'product_id': item.product_id.id,
						'product_qty': item.qty_uom * abs(self.product_uom_qty),
						'product_uom': item.uom_id and item.uom_id.id,
						'company_id': self.order_id.company_id,
						'group_id': group_id,
						'sale_line_id': self.id,
						'warehouse_id': self.order_id.warehouse_id and self.order_id.warehouse_id,
						'location_id': self.order_id.partner_shipping_id.property_stock_customer.id,
						'route_ids': self.route_id and line_route_ids or [],
						'partner_dest_id': self.order_id.partner_shipping_id,
						'partner_id': self.order_id.partner_id.id
					})
				return values
			res.update({
				'company_id': self.order_id.company_id,
				'group_id': group_id,
				'sale_line_id': self.id,
				'route_ids': self.route_id,
				'warehouse_id': self.order_id.warehouse_id or False,
				'partner_dest_id': self.order_id.partner_shipping_id
			})
		return res

	@api.depends('move_ids.state', 'move_ids.scrapped', 'move_ids.product_uom_qty', 'move_ids.product_uom')
	def _compute_qty_delivered(self):
		super(SaleOrderLine, self)._compute_qty_delivered()
		product_data = self.env['product.template'].search([('is_pack', '=', True)], limit=1)
		if product_data:
			for line in self:  # TODO: maybe one day, this should be done in SQL for performance sake
				if line.qty_delivered_method == 'stock_move':
					qty = 0.0
					flag = False
					if line.product_id.is_pack == True:
						list_of_sub_product = []
						for product_item in line.product_id.pack_ids:
							list_of_sub_product.append(product_item.product_id)
						for move in line.move_ids.filtered(
								lambda r: r.state == 'done' and not r.scrapped and r.product_id in list_of_sub_product):
							if move.state == 'done' and move.product_uom_qty == move._set_quantity_done:
								flag = True
							else:
								flag = False
								break
						if flag == True:
							line.qty_delivered = line.product_uom_qty

					else:
						for move in line.move_ids.filtered(
								lambda r: r.state == 'done' and not r.scrapped and line.product_id == r.product_id):
							if move.location_dest_id.usage == "customer":
								if not move.origin_returned_move_id or (move.origin_returned_move_id and move.to_refund):
									qty += move.product_uom._compute_quantity(move.product_uom_qty, line.product_uom)
							elif move.location_dest_id.usage != "customer" and move.to_refund:
								qty -= move.product_uom._compute_quantity(move.product_uom_qty, line.product_uom)
						line.qty_delivered = qty



class CustomProjectTask(models.Model):
	_inherit = 'project.task'


	@api.constrains('sale_line_id')
	def _check_sale_line_type(self):
		product_data = self.env['product.template'].search([('is_pack', '=', True)], limit=1)
		if product_data:
			for task in self.sudo():
				if task.sale_line_id:
					if not task.sale_line_id.is_service or task.sale_line_id.is_expense:
						pass
		else:
			for task in self.sudo():
				if task.sale_line_id:
					if not task.sale_line_id.is_service or task.sale_line_id.is_expense:
						raise ValidationError(_(
							'You cannot link the order item %(order_id)s - %(product_id)s to this task because it is a re-invoiced expense.',
							order_id=task.sale_line_id.order_id.name,
							product_id=task.sale_line_id.product_id.display_name,
						))