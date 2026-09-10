# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api, _
from datetime import date, time, datetime
from odoo.exceptions import UserError, ValidationError , AccessError

class ABSLInherit(models.Model):
	_inherit = 'account.bank.statement.line'

	is_cash_in_out_entry = fields.Boolean('Is Cash In Out Entry')
	reason = fields.Char("Reason")


class POSConfigSummery(models.Model):
	_inherit = 'pos.config'
	
	is_cash_in_out = fields.Boolean('Do Cash In Out From POS')
	is_print_statement = fields.Boolean('Print Statement Receipt')
	cash_threshold = fields.Float('Cash Threshold')
	cash_withdraw = fields.Float('Cash Withdraw')


class ResConfigSettings(models.TransientModel):
	_inherit = 'res.config.settings'


	is_cash_in_out = fields.Boolean(related='pos_config_id.is_cash_in_out',readonly=False)
	is_print_statement = fields.Boolean(related='pos_config_id.is_print_statement',readonly=False)
	pos_cash_threshold = fields.Float(related='pos_config_id.cash_threshold',readonly=False)
	pos_cash_withdraw = fields.Float(related='pos_config_id.cash_withdraw',readonly=False)



class pos_cash_in_out(models.Model):
	_name = 'pos.cash.in.out'
	_rec_name = 'user_id'
	_description = "POS Cash In Out"
	_order = 'create_date desc, name desc, id desc'

	name = fields.Char(string = "cash In/out Sequence" , required=True, copy=False ,readonly=True)
	user_id  = fields.Many2one('res.users','Responsible',readonly=True)
	session_id  = fields.Many2one('pos.session','Session',readonly=True)
	amount  =  fields.Float('Amount',readonly=True)
	create_date  =  fields.Datetime('Create Date', default = datetime.now(),readonly=True )
	cash_type = fields.Selection([
		('credit', 'Credit'),
		('debit', 'Debit')
		], string='Type', default='credit',readonly=True)
	reason = fields.Char("Reason",readonly=True)

	@api.model_create_multi
	def create(self,vals_list):
		for vals in vals_list:
			vals["name"] = self.env['ir.sequence'].next_by_code('pos.cash.in.out')
		res = super(pos_cash_in_out, self).create(vals_list)
		return res

	def get_statement_data(self,stmt_st_date, stmt_end_date,selected_cashier):
		cash_in_data = []
		cash_out_data = []
		credit_total = 0.0
		debit_total = 0.0
		final_data = []
		if selected_cashier == 'Select Cashier':
			statements = self.env['account.bank.statement.line'].search([
				('date', '>=', stmt_st_date ),
				('date', '<=', stmt_end_date),
				('is_cash_in_out_entry', '=', True),
			])
		else:
			statements = self.env['account.bank.statement.line'].search([
				('date', '>=', stmt_st_date ),
				('date', '<=', stmt_end_date),
				('is_cash_in_out_entry', '=', True),
				('pos_session_id.user_id', '=', int(selected_cashier)),
			])
		for line in statements:
			data = {}
			if line.amount > 0 :
				credit_total += line.amount
				data.update({'credit': line.amount, 'debit': '-', 'date':line.date,'reason':line.reason})
				cash_in_data.append(data)
			else:
				debit_total += -(line.amount)
				data.update({'credit': '-', 'debit': -(line.amount), 'date':line.date,'reason':line.reason})
				cash_out_data.append(data)
			final_data.append(data)
		return[cash_in_data,cash_out_data,final_data,credit_total,debit_total]


class PosBoxIn(models.TransientModel):
	_name = 'cash.box.in'
	_description = "POS Cash In"

	def create_cash_in(self, user, reason, amount, session_id):

		cash_in_obj = self.env['pos.cash.in.out'].sudo()
		vals = {
			'cash_type': 'credit',
			'user_id': user,
			'session_id' : session_id,
			'amount' : float(amount),
			'create_date': datetime.now().date(),
			'reason': reason,
		}
		cash_create = cash_in_obj.create(vals)
		in_amount=float(amount)
		stmt_id = self.env['pos.session'].browse(session_id)
		statement_id = stmt_id._post_statement_difference(in_amount)
		if statement_id:
			statement_id.reason = reason
		return True
		
	def create_cash_out(self, user, reason, amount, session_id):
		cash_out_obj = self.env['pos.cash.in.out'].sudo()
		account_in_obj = self.env['account.bank.statement.line'].sudo()

		vals = {
			'cash_type': 'debit',
			'user_id': user,
			'session_id' : session_id,
			'amount' : float(amount),
			'create_date': datetime.now().date(),
			'reason': reason,
		}
		cash_create = cash_out_obj.create(vals)
		out_amount= (-float(amount))
		stmt_id = self.env['pos.session'].browse(session_id)
		statement_id = stmt_id._post_statement_difference(out_amount,)
		if statement_id:
			statement_id.reason = reason
		return True


			   
# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:    
