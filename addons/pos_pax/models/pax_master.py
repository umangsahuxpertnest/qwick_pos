from odoo import models, fields

# from datetime import datetime, date


class PaxMaster(models.Model):
    """
    Pax Device Master class
    """

    _name = "pax.master"
    _rec_name = "name"
    _order = "name desc"

    name = fields.Char(string="Pax Device name", tracking=True, index=True)
    ip = fields.Char(string="Pax Device IP Address", tracking=True)
    port = fields.Char(string="Device Protocol (Port)", tracking=True)
    protocol = fields.Selection([
        ('http', 'Http'),
        ('https', 'Https'),
        ], string="Protocol",default='http',tracking=True)
    status = fields.Selection(
        [
            ("online", "Online"),
            ("offline", "Offline"),
        ],
        default="offline",
        string="Status",
    )

    def get_pax_device_status(self):
        """
        Get Pax Device Status here then save it
        """
        pass
