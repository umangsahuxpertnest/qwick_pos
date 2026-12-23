# -*- coding: utf-8 -*-
from odoo import fields, models


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    uma_mfg_date = fields.Date(
        string="Manufacturing Date",
        help="Manufacturing date of the lot received on this line. Copied onto the lot on Validate.",
    )

    def _prepare_new_lot_vals(self):
        vals = super()._prepare_new_lot_vals()
        if self.uma_mfg_date:
            vals["uma_mfg_date"] = self.uma_mfg_date
        return vals

    def write(self, vals):
        res = super().write(vals)
        # Validate puts the lot on the row by a write, both for a lot it has just
        # created and for one that already existed under the same number. An
        # existing lot keeps the date it already has, the way it keeps its expiry.
        if vals.get("lot_id"):
            for line in self:
                if line.uma_mfg_date and line.lot_id and not line.lot_id.uma_mfg_date:
                    line.lot_id.uma_mfg_date = line.uma_mfg_date
        return res
