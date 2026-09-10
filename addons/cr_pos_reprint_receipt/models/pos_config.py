from odoo import fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    # All pos.config fields are automatically loaded into the POS frontend
    # (pos.config._load_pos_data reads every field), so this flag is available
    # as `pos.config.enable_reprint_receipt` in the POS JavaScript.
    enable_reprint_receipt = fields.Boolean(
        string="Reprint Receipt Button",
        default=True,
        help="Show the dedicated 'Reprint Receipt' button in the POS so cashiers "
             "can print a duplicate copy of a previous order's receipt.",
    )
