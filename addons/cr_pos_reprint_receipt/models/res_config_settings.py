from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_enable_reprint_receipt = fields.Boolean(
        related='pos_config_id.enable_reprint_receipt',
        readonly=False,
    )
