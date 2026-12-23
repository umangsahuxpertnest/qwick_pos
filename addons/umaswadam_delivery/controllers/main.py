# -*- coding: utf-8 -*-
from odoo import _
from odoo.exceptions import UserError
from odoo.http import request, route

from odoo.addons.website_sale.controllers.delivery import Delivery


class UmaDelivery(Delivery):

    @route('/shop/set_delivery_method', type='json', auth='public', website=True)
    def shop_set_delivery_method(self, dm_id=None, **kwargs):
        """Refuse a method the checkout does not offer, such as a free "Standard delivery" sent by a
        request made outside the page. The zone charge is the only one the shop accepts."""
        order_sudo = request.website.sale_get_order()
        if order_sudo and dm_id and int(dm_id) not in order_sudo._get_delivery_methods().ids:
            raise UserError(_(
                "It seems that a delivery method is not compatible with your address. Please"
                " refresh the page and try again."
            ))
        return super().shop_set_delivery_method(dm_id=dm_id, **kwargs)
