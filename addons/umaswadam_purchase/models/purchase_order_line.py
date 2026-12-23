# -*- coding: utf-8 -*-
from odoo import api, models


class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    def _included_taxes(self):
        self.ensure_one()
        return self.taxes_id.flatten_taxes_hierarchy().filtered('price_include')

    def cr_onchange_packaging_price(self):
        """hn_utility starts a line at the product's cost, which is before GST.

        With the store's purchase GST "Included in Price", that cost was then
        read as GST-included and lost 5 % again. Start at cost plus the
        included taxes instead. A typed pack price is left as typed.
        """
        res = super().cr_onchange_packaging_price()
        for line in self:
            if line.packaging_price and line.product_packaging_id.qty:
                continue
            included = line._included_taxes()
            if not line.price_unit or not included:
                continue
            line.price_unit = included.compute_all(
                line.price_unit,
                currency=line.order_id.currency_id or line.company_id.currency_id,
                quantity=1.0,
                product=line.product_id,
                partner=line.order_id.partner_id,
                handle_price_include=False,
            )['total_included']
        return res

    def _unit_price_before_tax(self):
        """Unit price after discount and without any tax included in it."""
        self.ensure_one()
        price = self.price_unit * (1.0 - (self.discount or 0.0) / 100.0)
        if not self.taxes_id:
            return price
        return self.taxes_id.compute_all(
            price,
            currency=self.order_id.currency_id or self.company_id.currency_id,
            quantity=1.0,
            product=self.product_id,
            partner=self.order_id.partner_id,
        )['total_excluded']

    @api.depends('price_unit', 'discount', 'taxes_id', 'product_cost')
    def _compute_is_above_cost(self):
        """Red when the price before GST is above the cost (hn_utility compared
        the GST-included price with the cost before GST: always red)."""
        for line in self:
            currency = line.order_id.currency_id or line.company_id.currency_id or self.env.company.currency_id
            line.is_above_cost = currency.compare_amounts(line._unit_price_before_tax(), line.product_cost) > 0
