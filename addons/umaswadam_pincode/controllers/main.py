# -*- coding: utf-8 -*-
from odoo import _, http
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.addons.website_sale.controllers.main import WebsiteSale
# Re-exported: other modules and the tests import these names from here.
from odoo.addons.umaswadam_pincode.tools import (  # noqa: F401
    PINCODE_RE, find_state, squash, state_words,
)


class UmaPincode(http.Controller):

    @http.route('/uma/pincode/place', type='json', auth='public', website=True, methods=['POST'])
    def uma_pincode_place(self, pincode, country_id=None, **kw):
        """City and state for a pincode, to fill the address form. Only Indian pincodes are looked up."""
        try:
            country = request.env['res.country'].sudo().browse(int(country_id or 0))
        except (TypeError, ValueError):
            country = request.env['res.country']
        if not country:
            country = request.website.company_id.country_id
        if country.code != 'IN':
            return {'status': 'not_india'}

        pincode = (pincode or '').strip()
        if not PINCODE_RE.match(pincode):
            return {'status': 'invalid', 'message': _('Enter a 6-digit pincode.')}
        place = request.env['umaswadam.pincode.place'].sudo()._uma_place(pincode)
        if place is False:
            return {'status': 'unavailable'}
        if not place:
            return {'status': 'not_found'}

        district = place['districts'][0]
        # The company's own spelling when it is the same city. Read as superuser: a signed-in customer may not
        # read the company's contact, and the lookup failed silently for them before.
        company_city = request.website.company_id.sudo().partner_id.city or ''
        city = company_city if squash(district) == squash(company_city) else district
        state = find_state(request.env, country, place['state'])
        return {
            'status': 'ok',
            'country_id': country.id,
            'city': city,
            'state_id': state.id or False,
            'state_name': state.name or place['state'],
        }


class UmaWebsiteSale(WebsiteSale):

    def _validate_address_values(self, address_values, partner_sudo, address_type,
                                 use_delivery_as_billing, required_fields, is_main_address, **kwargs):
        """Checkout: an Indian address needs a 6-digit pincode that India Post knows. Other countries are not
        changed."""
        invalid_fields, missing_fields, error_messages = super()._validate_address_values(
            address_values, partner_sudo, address_type, use_delivery_as_billing,
            required_fields, is_main_address, **kwargs)
        country = request.env['res.country'].browse(address_values.get('country_id') or [])
        problem = request.env['umaswadam.pincode.place'].sudo()._uma_pincode_problem(
            address_values.get('zip'), country)
        if problem:
            invalid_fields.add('zip')
            error_messages.append(problem)
        return invalid_fields, missing_fields, error_messages

    def _check_delivery_address(self, partner_sudo):
        """A saved delivery address whose pincode India Post does not know counts as incomplete, so checkout
        sends the customer to that address to correct it. The delivery charge depends on the pincode."""
        if not super()._check_delivery_address(partner_sudo):
            return False
        return not request.env['umaswadam.pincode.place'].sudo()._uma_pincode_problem(
            partner_sudo.zip, partner_sudo.country_id)


class UmaPincodePortal(CustomerPortal):

    def details_form_validate(self, data, partner_creation=False):
        """The customer's own details page: the same pincode rule as checkout."""
        error, error_message = super().details_form_validate(data, partner_creation=partner_creation)
        try:
            country = request.env['res.country'].sudo().browse(int(data.get('country_id') or 0))
        except (TypeError, ValueError):
            country = request.env['res.country']
        problem = request.env['umaswadam.pincode.place'].sudo()._uma_pincode_problem(data.get('zipcode'), country)
        if problem:
            error['zip'] = 'error'
            error['zipcode'] = 'error'
            error_message.append(problem)
        return error, error_message
