# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    # The fixed texts of the sticker. The defaults are the client's design ("UMA PRASAD - LABEL",
    # 2026-11-17); an existing company gets them when the module is installed.
    uma_sticker_brand = fields.Char(
        string='Sticker: brand line', default='UMAPRASAD (Umashish Pvt.Ltd.)',
        help='Printed after "A QUALITY PRODUCT OF -".')
    uma_sticker_address = fields.Text(
        string='Sticker: address',
        default='Vishv Umiyadham - Jaspur Road, Opp. Vaishnodevi Temple, S.G. Highway, Ahmedabad-382721')
    uma_sticker_phone = fields.Char(string='Sticker: customer care phone', default='+91 72020 85551')
    uma_sticker_email = fields.Char(string='Sticker: email', default='umashish@gmail.com')
    uma_sticker_fssai = fields.Char(string='Sticker: FSSAI licence no.', default='10724998001073')
    uma_sticker_mfg_by = fields.Text(
        string='Sticker: manufactured by',
        help='Name and address printed after "Mfg. By:". Leave empty to print only the FSSAI licence number.')
