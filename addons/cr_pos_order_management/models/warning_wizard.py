from odoo import models, fields

class WarningWizard(models.TransientModel):
    _name = "warning.wizard"
    _description = "Warning Wizard"

    def action_close(self):
        """Closes the wizard"""
        return {'type': 'ir.actions.act_window_close'}
