# -*- coding: utf-8 -*-
from odoo import models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    def _uma_is_out_of_stock(self):
        """True when nothing of this product is free to sell (on hand minus reserved, in the website's
        warehouse). Drives the red "Out of stock" ribbon (template uma_stock_ribbon).

        A product with packs is out of stock only when every pack is. A product whose stock is not
        tracked never is. The quantity is the one Odoo's shop uses (website_sale_stock); without that
        module there is no stock to show. sudo: visitors cannot read stock.
        """
        self.ensure_one()
        website = self.env['website'].get_current_website()
        if not hasattr(website, '_get_product_available_qty'):
            return False
        product = self.sudo()
        if not product.is_storable or not product.product_variant_ids:
            return False
        return all(website._get_product_available_qty(variant) <= 0 for variant in product.product_variant_ids)

    def _uma_is_sold_out(self):
        """Out of stock and not orderable: "Continue selling when out-of-stock" is off. The cards show a
        grey "Out of stock" button instead of Add to cart (the cart would refuse the product)."""
        self.ensure_one()
        return self._uma_is_out_of_stock() and not self.sudo().allow_out_of_stock_order
