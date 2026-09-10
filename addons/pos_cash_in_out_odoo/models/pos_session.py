# -*- coding: utf-8 -*-

from odoo import models, fields ,_
from odoo.exceptions import AccessError , UserError

class POSSession(models.Model):
	_inherit = 'pos.session'

	pos_cash_threshold_value = fields.Float('Cash Threshold Value')

	def load_data(self, models_to_load, only_data=False):
		response = super().load_data(models_to_load,only_data=only_data)
		try:
			response["users"] = self.env["res.users"]._load_pos_bi_data(response)
		except AccessError as e:
			response["users"] = {
				"data":[], 
				"fields": self.env["res.users"]._load_pos_data_fields(response['pos.config']['data'][0]['id']),
				'error': e.args[0]
			}
		return response	

	def get_pos_session_data(self,id,diff_value):
		session_id = self.search([('id', '=', id)])
		session_id.write({'pos_cash_threshold_value': diff_value})
		return session_id

	def _post_statement_difference(self, amount):
		if amount:
			if self.config_id.cash_control:
				st_line_vals = {
					'journal_id': self.cash_journal_id.id,
					'amount': amount,
					'date': self.statement_line_ids.sorted()[-1:].date or fields.Date.context_today(self),
					'pos_session_id': self.id,
					'is_cash_in_out_entry':True,
				}

			if amount < 0.0:
				if not self.cash_journal_id.loss_account_id:
					raise UserError(
						_('Please go on the %s journal and define a Loss Account. This account will be used to record cash difference.',
							self.cash_journal_id.name))

				st_line_vals['payment_ref'] = _("Cash difference observed during the counting (Loss) - closing")
				st_line_vals['counterpart_account_id'] = self.cash_journal_id.loss_account_id.id
			else:
				# self.cash_register_difference  > 0.0
				if not self.cash_journal_id.profit_account_id:
					raise UserError(
						_('Please go on the %s journal and define a Profit Account. This account will be used to record cash difference.',
							self.cash_journal_id.name))

				st_line_vals['payment_ref'] = _("Cash difference observed during the counting (Profit) - closing")
				st_line_vals['counterpart_account_id'] = self.cash_journal_id.profit_account_id.id

			created_line = self.env['account.bank.statement.line'].create(st_line_vals)

			if created_line:
				created_line.move_id.message_post(body=_(
					"Related Session: %(link)s",
					link=self._get_html_link()
				))
			return created_line

