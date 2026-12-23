# -*- coding: utf-8 -*-
from odoo import models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _get_delivery_methods(self):
        """The shop charges delivery by the customer's city, state and weight, so the zone charge is the only
        method offered. Other methods (the free "Standard delivery") are not shown at checkout, and the
        carrier update refuses them."""
        return super()._get_delivery_methods().filtered(lambda carrier: carrier.delivery_type == 'uma_zone')

    def _is_delivery_ready(self):
        """A cart still on another method (an old cart on "Standard delivery") goes back to checkout, which
        sets the zone charge. Otherwise it would be paid without the delivery charge."""
        if not super()._is_delivery_ready():
            return False
        if not self._has_deliverable_products():
            return True
        return self.carrier_id in self._get_delivery_methods()
