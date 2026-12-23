# -*- coding: utf-8 -*-
from datetime import datetime, time

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockLot(models.Model):
    _inherit = "stock.lot"

    uma_mfg_date = fields.Date(
        string="Manufacturing Date",
        help="The date the goods of this lot were made. Entered on the receipt.",
    )
    # product_expiry's expiration_date is a Datetime, and this build's datetime
    # widget ignores show_time, so the lot form showed "05/30/2027 00:00:00".
    # This is the same value as a plain date, editable, read and written in the
    # user's time zone (local midnight, as the Receipts page and the Product
    # Master write it). Not stored: expiration_date stays the one source.
    uma_expiry_date = fields.Date(
        string="Expiry Date",
        compute="_compute_uma_expiry_date",
        inverse="_inverse_uma_expiry_date",
        help="The lot's expiration date, as a date.",
    )

    @api.depends("expiration_date")
    @api.depends_context("tz")
    def _compute_uma_expiry_date(self):
        for lot in self:
            lot.uma_expiry_date = (
                fields.Datetime.context_timestamp(lot, lot.expiration_date).date()
                if lot.expiration_date
                else False
            )

    def _inverse_uma_expiry_date(self):
        tz = pytz.timezone(self.env.context.get("tz") or self.env.user.tz or "UTC")
        for lot in self:
            if not lot.uma_expiry_date:
                lot.expiration_date = False
                continue
            local = tz.localize(datetime.combine(lot.uma_expiry_date, time.min))
            lot.expiration_date = local.astimezone(pytz.utc).replace(tzinfo=None)

    @api.constrains("uma_mfg_date", "expiration_date")
    def _check_uma_mfg_before_expiry(self):
        for lot in self:
            if lot.uma_mfg_date and lot.expiration_date:
                expiry = fields.Datetime.context_timestamp(lot, lot.expiration_date).date()
                if lot.uma_mfg_date > expiry:
                    raise ValidationError(_(
                        "Lot %(lot)s: the manufacturing date (%(mfg)s) is after the expiry date (%(exp)s).",
                        lot=lot.name, mfg=lot.uma_mfg_date, exp=expiry,
                    ))
