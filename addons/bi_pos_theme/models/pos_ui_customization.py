# models/pos_ui_customization.py
from odoo import models, fields

class POSUICustomization(models.Model):
    _name = 'pos.ui.customization'
    _description = 'POS UI Customization'

    identifier = fields.Char(required=True)  # e.g. 'Discount'
    new_label = fields.Char(required=True)   # e.g. 'Apply Discount'
    target = fields.Selection([
        ('button', 'Button'),
        ('popup', 'Popup')
    ], default='button')
    active = fields.Boolean(default=True)
