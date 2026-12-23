# -*- coding: utf-8 -*-
import base64

from odoo import api, models
from odoo.tools import file_open
from odoo.tools.barcode import check_barcode_encoding


def _static_data_uri(path):
    """A file of this module as a data URI: the PDF engine then needs no HTTP request for it."""
    with file_open('umaswadam_product_label/static/img/%s' % path, 'rb') as image:
        return 'data:image/png;base64,%s' % base64.b64encode(image.read()).decode()


class StickerReport(models.AbstractModel):
    _name = 'report.umaswadam_product_label.report_sticker'
    _description = 'UmaPrasad product sticker'

    @api.model
    def _barcode_data_uri(self, value):
        """The barcode as a PNG data URI: EAN-13, EAN-8 or UPC-A when the code is valid for it,
        otherwise Code 128 (ir.actions.report.barcode makes that choice for 'auto')."""
        symbology = 'UPCA' if check_barcode_encoding(value, 'upca') else 'auto'
        try:
            png = self.env['ir.actions.report'].barcode(
                symbology, value, width=900, height=240, humanreadable=0, quiet=0)
        except Exception:  # noqa: BLE001 - a code reportlab cannot draw prints as text only
            return ''
        return 'data:image/png;base64,%s' % base64.b64encode(png).decode()

    @api.model
    def _get_report_values(self, docids, data=None):
        wizards = self.env['umaswadam.sticker.wizard'].browse(docids)
        stickers = []
        for line in wizards.line_ids:
            if line.quantity > 0:
                stickers.extend([line._uma_sticker_values()] * line.quantity)
        company = wizards[:1].company_id or self.env.company
        return {
            'doc_ids': docids,
            'doc_model': 'umaswadam.sticker.wizard',
            'docs': wizards,
            'stickers': stickers,
            'company': company,
            'logo_src': _static_data_uri('uma_logo.png'),
            'fssai_src': _static_data_uri('fssai.png'),
        }
