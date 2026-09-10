# -*- coding: utf-8 -*-
# Part of Creyox Technologies
from datetime import datetime

from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError


class InventoryCountSession(models.Model):
    _inherit = ['setu.inventory.count.session']

    def open_scan_barcode(self):
        return {
            'type': 'ir.actions.client',
            'tag': 'cr_product_barcode_scanner.event_barcode_scan_view',
            'params': {
                'default_record_id': self.id,
            },
        }
