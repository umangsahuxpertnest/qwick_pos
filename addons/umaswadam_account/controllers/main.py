# -*- coding: utf-8 -*-
from werkzeug.urls import url_encode

from odoo import http
from odoo.exceptions import AccessDenied
from odoo.http import request
from odoo.addons.auth_signup.controllers.main import AuthSignupHome
from odoo.addons.web.controllers.utils import _get_login_redirect_url


def _local_path(url):
    """A redirect target that stays on this site: one leading slash, no protocol-relative form."""
    if url and url.startswith('/') and not url.startswith('//') and '\\' not in url:
        return url
    return '/my'


def _signup_target(redirect):
    """Where a new account goes: back to the page it came from (checkout), else the information page."""
    if redirect and _local_path(redirect) != '/my':
        return _local_path(redirect)
    return '/my/account?welcome=1'


def _signed_in_target(redirect):
    """Where a signed-in visitor goes instead of a sign-in or sign-up page: back to the page they came from."""
    return _local_path(redirect) if redirect else '/shop'


def _merge_previous_carts(uid, cart_id):
    """A customer who signs in with a cart from this visit keeps the open carts from before: their products
    move into the cart in use, and the older carts are closed. Delivery lines are not moved; the delivery
    charge is worked out again at checkout."""
    if not cart_id:
        return
    SaleOrder = request.env['sale.order'].sudo()
    cart = SaleOrder.browse(cart_id).exists()
    if not cart or cart.state != 'draft':
        return
    partner = request.env['res.users'].sudo().browse(uid).partner_id
    # Only a cart that is still anonymous, or already this customer's, may take the older carts. On a shared
    # computer the session can still hold another customer's cart.
    cart_owner_is_other = cart.partner_id.user_ids.filtered(lambda user: not user._is_public()) \
        and cart.partner_id != partner
    if cart_owner_is_other:
        return
    older = SaleOrder.search([
        ('partner_id', '=', partner.id), ('state', '=', 'draft'),
        ('website_id', '!=', False), ('id', '!=', cart.id),
    ], order='write_date desc')
    for old in older:
        old.order_line.filtered(lambda line: not line.is_delivery).write({'order_id': cart.id})
        old.action_cancel()


class UmaAccountLogin(http.Controller):

    # The sign-in page for shop customers. A signed-in visitor (Back, or a bookmark) is sent on, not shown
    # a sign-in form or an "already signed in" notice.
    @http.route('/account/login', type='http', auth='public', website=True, sitemap=False)
    def uma_account_login_page(self, redirect='', **kw):
        if not request.env.user._is_public():
            return request.redirect(_signed_in_target(redirect))
        return request.render('theme_umaswadam.uma_account_login')

    @http.route('/account/register', type='http', auth='public', website=True, sitemap=False)
    def uma_account_register_page(self, redirect='', **kw):
        if not request.env.user._is_public():
            return request.redirect(_signed_in_target(redirect))
        return request.render('theme_umaswadam.uma_account_register')

    # Sign-in for shop customers. The form on /account/login posts here, so a wrong password
    # stays on the shop's page, and the customer's redirect (for example back to checkout) is kept.
    @http.route('/account/login/submit', type='http', auth='public', website=True, methods=['POST'], sitemap=False)
    def uma_account_login_submit(self, login='', password='', redirect='', **kw):
        login = (login or '').strip()
        redirect = _local_path(redirect)
        if not login or not password:
            return request.redirect(self._error_url(login, redirect))
        guest_cart_id = request.session.get('sale_order_id')
        try:
            auth_info = request.session.authenticate(request.db, {
                'login': login, 'password': password, 'type': 'password',
            })
        except AccessDenied:
            return request.redirect(self._error_url(login, redirect))
        if request.env['res.users'].sudo().browse(auth_info['uid']).has_group('base.group_user'):
            # Staff sign in on the staff screen only: the POS register checks live there.
            request.session.logout(keep_db=True)
            return request.redirect('/web/login?' + url_encode({'login': login}))
        _merge_previous_carts(auth_info['uid'], guest_cart_id)
        return request.redirect(_get_login_redirect_url(auth_info['uid'], redirect=redirect))

    @staticmethod
    def _error_url(login, redirect):
        return '/account/login?' + url_encode({'error': 1, 'login': login, 'redirect': redirect})


def _login_exists(login):
    """True when an active account already uses this sign-in email (Odoo compares logins exactly)."""
    return bool(login) and bool(request.env['res.users'].sudo().search_count([('login', '=', login)]))


def _sign_in_redirect(login, redirect):
    """An email that already has an account goes to the sign-in page, with the email filled in."""
    params = {'exists': 1, 'login': login}
    if redirect and _local_path(redirect) != '/my':
        params['redirect'] = _local_path(redirect)
    return request.redirect('/account/login?' + url_encode(params))


class UmaAuthSignupHome(AuthSignupHome):

    @http.route()
    def web_auth_signup(self, *args, **kw):
        # Read here: the sign-in step that Odoo runs after sign-up (pos_login_odoo) drops the redirect,
        # so request.params no longer has it by the time the response is back.
        next_url = kw.get('redirect')
        is_post = request.httprequest.method == 'POST'
        login = (kw.get('login') or '').strip()
        # An email that already has an account is not a sign-up error: send the customer to sign in.
        if is_post and _login_exists(login):
            return _sign_in_redirect(login, next_url)
        response = super().web_auth_signup(*args, **kw)
        # Odoo answers a failed sign-up with the sign-up page (200) and "Another user is already registered".
        # If the account exists by then, the customer is sent on as well: a signed-in customer goes to the
        # target, anyone else to the sign-in page. This covers a second request for the same email that
        # finished first, and a failure in the sign-in step after the account was created.
        if is_post and response.status_code == 200 and _login_exists(login):
            if request.session.uid:
                return request.redirect(_signup_target(next_url))
            return _sign_in_redirect(login, next_url)
        # Odoo sends a newly signed-up account to /my. A customer who came from checkout goes back there
        # (the redirect field); anyone else goes to the information page first, to fill in the details.
        # Only a successful sign-up (a 303 to /my while signed in) is changed.
        if (is_post and request.session.uid
                and response.status_code == 303
                and (response.location or '').rstrip('/').endswith('/my')):
            return request.redirect(_signup_target(next_url))
        return response
