# -*- coding: utf-8 -*-

from odoo import models , api 


class ResUsere(models.Model):
    _inherit = "res.users"

    def _load_pos_bi_data_fields(self):
        return ["name","groups_id"]

    @api.model
    def _load_pos_bi_data(self,data):
        domain = []
        fields = self._load_pos_bi_data_fields()
        data = self.search_read(domain,fields,load=False)
        return {
            "data":data, 
            "fields":fields,
        }