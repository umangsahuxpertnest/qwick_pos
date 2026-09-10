from odoo import fields, models

class PosConfig(models.Model):
    _inherit = 'pos.config'

    def _get_default_customer_domain(self):
        # Default domain: show partners not linked to any user
        return [('user_ids', '=', False)]