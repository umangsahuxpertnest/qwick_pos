# -*- coding: utf-8 -*-
from werkzeug.exceptions import NotFound

from odoo import _, http
from odoo.http import request

ADDRESS_FIELDS = ('name', 'phone', 'street', 'street2', 'city', 'zip')
REQUIRED_FIELDS = (('name', 'Full name'), ('phone', 'Phone'), ('street', 'Address'),
                   ('city', 'City'), ('zip', 'PIN code'))


class UmaPortalAddresses(http.Controller):
    """My Account > Delivery addresses. The customer's contact details stay on the Contact Details page; this
    manages the delivery addresses (child partners of the customer), which the checkout offers."""

    @staticmethod
    def _commercial():
        return request.env.user.partner_id.commercial_partner_id

    def _own_address(self, partner_id):
        """A delivery address of this customer. Anything else (another customer's, or the contact details) is not found."""
        partner = request.env['res.partner'].sudo().browse(partner_id).exists()
        commercial = self._commercial()
        if (not partner or partner.type != 'delivery' or partner == commercial
                or partner.commercial_partner_id != commercial):
            raise NotFound()
        return partner

    def _delivery_addresses(self):
        return request.env['res.partner'].sudo().search([
            ('parent_id', '=', self._commercial().id), ('type', '=', 'delivery'),
        ], order='id')

    @staticmethod
    def _india_states():
        return request.env['res.country.state'].sudo().search([('country_id.code', '=', 'IN')], order='name')

    def _read_form(self, post):
        """The address from the form, and the list of problems. The state must be an Indian state."""
        values = {field: (post.get(field) or '').strip() for field in ADDRESS_FIELDS}
        errors = []
        for field, label in REQUIRED_FIELDS:
            if not values.get(field):
                errors.append(_('%s is required.', label))
        india = request.env.ref('base.in')
        # The same rule as checkout: six digits, and a PIN code India Post knows (it decides the delivery charge).
        problem = request.env['umaswadam.pincode.place'].sudo()._uma_pincode_problem(values.get('zip'), india)
        if problem:
            errors.append(problem)
        state = request.env['res.country.state'].sudo().browse(int(post.get('state_id') or 0)).exists()
        if not state or state.country_id != india:
            errors.append(_('Choose a state.'))
        values['state_id'] = state.id if state and state.country_id == india else False
        values['country_id'] = india.id
        return values, errors

    def _render_form(self, partner, values, errors):
        return request.render('umaswadam_account.uma_portal_address_form', {
            'partner': partner,
            'values': values,
            'errors': errors,
            'states': self._india_states(),
            'page_name': 'uma_addresses',
        })

    @http.route('/my/addresses', type='http', auth='user', website=True, sitemap=False)
    def my_addresses(self, saved=None, removed=None, error=None, **kw):
        return request.render('umaswadam_account.uma_portal_addresses', {
            'addresses': self._delivery_addresses(),
            'saved': saved,
            'removed': removed,
            'error': error,
            'page_name': 'uma_addresses',
        })

    @http.route(['/my/addresses/new', '/my/addresses/<int:partner_id>'], type='http', auth='user',
                website=True, methods=['GET', 'POST'], sitemap=False)
    def my_address_form(self, partner_id=None, **post):
        partner = self._own_address(partner_id) if partner_id else request.env['res.partner']
        if request.httprequest.method == 'POST':
            values, errors = self._read_form(post)
            if errors:
                return self._render_form(partner, values, errors)
            if partner:
                partner.write(values)
            else:
                request.env['res.partner'].sudo().create(dict(
                    values, parent_id=self._commercial().id, type='delivery',
                ))
            return request.redirect('/my/addresses?saved=1')
        values = {field: partner[field] or '' for field in ADDRESS_FIELDS} if partner else {}
        values['state_id'] = partner.state_id.id if partner else False
        return self._render_form(partner, values, [])

    @http.route('/my/addresses/<int:partner_id>/remove', type='http', auth='user', website=True,
                methods=['POST'], sitemap=False)
    def my_address_remove(self, partner_id, **post):
        partner = self._own_address(partner_id)
        # An address in an open cart stays until the cart is changed, so the checkout never loses it.
        in_open_cart = request.env['sale.order'].sudo().search_count([
            ('partner_shipping_id', '=', partner.id), ('state', '=', 'draft'), ('website_id', '!=', False),
        ])
        if in_open_cart:
            return request.redirect('/my/addresses?error=cart')
        # Archived, not deleted: past orders keep their delivery address.
        partner.write({'active': False})
        return request.redirect('/my/addresses?removed=1')
