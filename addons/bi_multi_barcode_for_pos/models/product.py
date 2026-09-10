# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from itertools import groupby
from datetime import datetime, timedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_is_zero, float_compare, DEFAULT_SERVER_DATETIME_FORMAT
from odoo.tools.misc import formatLang
from odoo.tools import html2plaintext
import odoo.addons.decimal_precision as dp


class ProductBarcode(models.Model):
	_inherit = "product.product"

	@api.depends('product_barcode','product_tmpl_id.product_barcode')
	def _get_multi_barcode_search_string(self):
		for rec in self:
			barcode_search_string = rec.name
			for r in rec.product_barcode:
				barcode_search_string += '|' + r.barcode

			for rc in rec.product_tmpl_id.product_barcode:
				barcode_search_string += '|' + rc.barcode
			rec.product_barcodes = barcode_search_string
		return barcode_search_string

	product_barcodes = fields.Char(compute="_get_multi_barcode_search_string",string="Barcodes",store=True)


	@api.model
	def _load_pos_data_fields(self, config_id):
		params = super()._load_pos_data_fields(config_id)
		params += ['product_barcodes']
		return params



class ProductBarcode(models.Model):
	_inherit = 'product.barcode'

	@api.model
	def _load_pos_data_domain(self, data):
		return []


	@api.model
	def _load_pos_data_fields(self, config_id):
		return ['product_id','barcode','product_tmpl_id','company_id','multi_barcode_for_product','model_ids','packaging_id']


	def _load_pos_data(self, data):
		domain = []
		fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
		data = self.search_read(domain, fields, load=False)
		return {
			'data': data,
			'fields': fields
		}
	

class BarcodeNo(models.Model):
    _inherit = 'barcode.nomenclature'

    
    @api.model
    def _load_pos_data_domain(self, data):
        return []

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['rule_ids','name', 'id', 'display_name']
    
    def _load_pos_data(self, data):
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        domain = self._load_pos_data_domain(data['pos.config']['data'][0]['id'])
        return {
            'data': self.search_read(domain, fields,
                                     load=False),
            'fields': fields,
        }
	
class BarcodeRule(models.Model):
    _inherit = 'barcode.rule'

    
    @api.model
    def _load_pos_data_domain(self, data):
        return []

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['barcode_nomenclature_id','name', 'id', 'display_name','pattern','sequence','type']
    
    def _load_pos_data(self, data):
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        domain = self._load_pos_data_domain(data['pos.config']['data'][0]['id'])
        return {
            'data': self.search_read(domain, fields,
                                     load=False),
            'fields': fields,
        }
	

class ResConfig(models.TransientModel):
    _inherit = 'res.config.settings'

    
    @api.model
    def _load_pos_data_domain(self, data):
        return []

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['id','barcode_nomenclature_id']
    
    def _load_pos_data(self, data):
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        domain = self._load_pos_data_domain(data['pos.config']['data'][0]['id'])
        return {
            'data': self.search_read(domain, fields,
                                     load=False) if domain is not False else [],
            'fields': fields,
        }


class POSOrderLoad(models.Model):
	_inherit = 'pos.session'


	@api.model
	def _load_pos_data_models(self, config_id):
		data = super()._load_pos_data_models(config_id)
		data += ['product.barcode','barcode.nomenclature','barcode.rule','res.config.settings']
		return data


	