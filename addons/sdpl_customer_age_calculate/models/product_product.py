from odoo import api, fields, models, _
from odoo.exceptions import UserError
from itertools import groupby
from operator import itemgetter
import itertools
import re
from datetime import date


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def at_case_size(self, product_name, lst_price, product_qty):
        prodcut_temp_id = self.env['product.template'].search([('name', '=', product_name)])
        # match = re.search(r'\((.*?)\)', product_qty)
        result =product_qty
        if prodcut_temp_id:
            prodcut_data = self.env['product.product'].search([('name', '=', prodcut_temp_id.name)])
            for data in prodcut_data:
                if data.product_template_variant_value_ids.name == str(prodcut_temp_id.case_size):
                    if data.lst_price:
                        product_case_unit_price = data.lst_price / prodcut_temp_id.case_size
                        product_case_unit_price_float = round(product_case_unit_price, 2)
                        product_case_price = float(result) * product_case_unit_price_float
                    return product_case_price



class ProductTemplate(models.Model):
    _inherit='product.template'

    case_size = fields.Integer('Case Size')
    card_price = fields.Float('Card Price')
