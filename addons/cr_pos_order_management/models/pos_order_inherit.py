from odoo import models, fields, api, _
import random
import string

class PosOrder(models.Model):
    _inherit = 'pos.order'

    cr_inactive_order = fields.Boolean('Inactive Order')
    cr_pos_order_number = fields.Char('POS Order Number', copy=False)

    @api.model
    def _search(self, domain, offset=0, limit=None, order=None):
        user = self.env.user
        if self.env.context.get('apply_group_filter') and user.has_group('base.group_system'):
            domain.append(('cr_inactive_order', '=', False))

        return super(PosOrder, self)._search(domain, offset, limit, order)

    def action_inactive_order(self):
        """Set cr_inactive_order to True and show a warning if not paid in cash"""
        for order in self:
            order.cr_inactive_order = True
            payment_methods = order.payment_ids.mapped('payment_method_id')
            non_cash_journals = payment_methods.filtered(lambda pm: pm.journal_id.type != 'cash')

            if non_cash_journals:
                return {
                    'name': _('Warning'),
                    'type': 'ir.actions.act_window',
                    'res_model': 'warning.wizard',
                    'view_mode': 'form',
                    'target': 'new',
                    'context': {},
                }

    def action_active_order(self):
        """Set cr_inactive_order to True and show a warning if not paid in cash"""
        for order in self:
            order.cr_inactive_order = False

    def _generate_order_number(self):
        """Generates a unique order number with prefix ORDER-"""
        random_number = ''.join(random.choices(string.digits, k=10))
        return f"ORDER-{random_number}"

    def create(self, vals_list):
        """Ensures order number is set on creation if missing."""
        for vals in vals_list:
            if not vals.get('cr_pos_order_number'):
                vals['cr_pos_order_number'] = self._generate_order_number()
        return super().create(vals_list)

    def write(self, vals):
        for order in self:
            if 'cr_pos_order_number' not in vals and not order.cr_pos_order_number:
                vals['cr_pos_order_number'] = self._generate_order_number()

        return super(PosOrder, self).write(vals)
