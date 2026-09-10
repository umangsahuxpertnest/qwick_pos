# -*- coding: utf-8 -*-
from odoo import models, api, _


class POSConfigPayemtnhod(models.Model):
    _inherit = 'pos.payment.method'

    def update_the_card_payment_percentage_pos(self):
        bank_id = self.env['account.journal'].search(
            [('type', '=', 'bank')], limit=1)
        data = self.env['pos.payment.method'].search([('journal_id','=',bank_id.id)],limit=1)
        for rec in data:
            product_id = self.env['product.product'].search([('name', '=', 'Bank Charge')], limit=1)
            if not product_id:
                product_id = self.env['product.product'].create({'name': 'Bank Charge',
                                                                 'available_in_pos': True,
                                                                 'type': 'service',
                                                                 })




            icp = self.env['ir.config_parameter'].sudo()

            allow = icp.get_param(
                'cr_pos_packging_price.allow_the_card_price'
            ) == 'True'
            if allow == True:
                percentage = float(
                    icp.get_param('cr_pos_packging_price.card_percentage', 0.0)
                )
                rec.is_bank_charge = True
                rec.cahrges_type = 'percentage'
                rec.cahrges_amount  = percentage
                rec.bank_charge_prod_id = product_id.id
            else:
                if rec.is_bank_charge == True:
                    rec.is_bank_charge = False


