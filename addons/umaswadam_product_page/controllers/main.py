# -*- coding: utf-8 -*-
from odoo import _, http
from odoo.http import request
from odoo.tools import format_amount

from odoo.addons.umaswadam_pincode.tools import PINCODE_RE


class UmaProductPage(http.Controller):

    @http.route('/uma/delivery/check', type='json', auth='public', website=True, methods=['POST'])
    def uma_delivery_check(self, product_id, pincode, **kw):
        """Charge and expected date for a product, for the delivery card's pincode check."""
        pincode = (pincode or '').strip()
        if not PINCODE_RE.match(pincode):
            return {'status': 'invalid', 'message': _('Enter a 6-digit pincode.')}
        product = request.env['product.template'].sudo().search(
            [('id', '=', int(product_id))] + request.website.sale_product_domain(), limit=1)
        if not product:
            return {'status': 'error', 'message': _('This product is not available.')}

        # The same saved India Post answers as checkout, so both give the same zone.
        place = request.env['umaswadam.pincode.place'].sudo()._uma_place(pincode)
        if place is False:
            return {'status': 'unavailable',
                    'message': _('We could not check this pincode just now. Please try again.')}
        if not place:
            return {'status': 'not_found',
                    'message': _('We could not find this pincode. Check the number and try again.')}

        district, state = place['districts'][0], place['state']
        zone = product._uma_zone_for_place(place['districts'], state)
        option = next((o for o in product._uma_delivery_options() if o['zone'] == zone), None)
        if not option:
            return {'status': 'error', 'message': _('Delivery charges are not set up for this product.')}

        place_label = ', '.join(part for part in (district, state) if part)
        currency = request.website.currency_id
        if option['price'] is None:  # this product alone reaches the weight that doubles the charge
            price = format_amount(request.env, option['heavy_price'], currency)
        elif option['heavy_price'] is None:  # the charge never doubles
            price = format_amount(request.env, option['price'], currency)
        else:
            price = _('%(light)s (%(heavy)s for orders of %(kg)s kg or more)',
                      light=format_amount(request.env, option['price'], currency),
                      heavy=format_amount(request.env, option['heavy_price'], currency),
                      kg=product._uma_delivery_double_from())
        if option['date_label']:
            message = _('Delivers to %s. Charge %s, expected by %s.') % (place_label, price, option['date_label'])
        else:
            message = _('Delivers to %s. Charge %s.') % (place_label, price)
        return {'status': 'ok', 'zone': zone, 'message': message}
