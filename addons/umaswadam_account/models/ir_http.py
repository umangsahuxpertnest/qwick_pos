# -*- coding: utf-8 -*-
import logging

from werkzeug.urls import url_encode

from odoo import models
from odoo.http import request

# Shop pages a signed-out customer can be sent to. When one of them is asked for on the staff
# sign-in screen (/web/login?redirect=...), the visitor goes to the shop's sign-in page instead.
CUSTOMER_PATHS = ('/my', '/shop', '/payment', '/reviews', '/uma', '/account')


# Pages that show a customer's own data or a sign-in form. The browser must ask the server again for them,
# otherwise Back shows a copy from before a sign-in or sign-out (the back-forward cache keeps it).
NO_STORE_PATHS = ('/my', '/account', '/shop/checkout', '/shop/address', '/shop/payment', '/shop/cart',
                  '/shop/confirm', '/shop/ablepay', '/shop/wishlist', '/web/signup', '/web/reset_password')


def _is_no_store_path(path):
    return any(path == p or path.startswith(p + '/') for p in NO_STORE_PATHS)


def _is_customer_path(url):
    path = url.split('?', 1)[0]
    if not path.startswith('/') or path.startswith('//') or '\\' in url:
        return False
    return any(path == p or path.startswith(p + '/') for p in CUSTOMER_PATHS)


class UmaSignInRedirect(Exception):
    """Raised before a request is served; `_handle_error` turns it into a 303."""

    # An expected redirect, not an error: Odoo logs an exception with a traceback unless it has a loglevel.
    loglevel = logging.DEBUG

    def __init__(self, url):
        super().__init__(url)
        self.url = url


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    @classmethod
    def _pre_dispatch(cls, rule, args):
        super()._pre_dispatch(rule, args)
        httprequest = request.httprequest
        if httprequest.method != 'GET' or httprequest.path != '/web/login':
            return
        target = httprequest.args.get('redirect', '')
        if not _is_customer_path(target) or not request.env.user._is_public():
            return
        # Only a website that uses the UmaSwadam theme has /account/login. Other databases keep /web/login.
        website = request.env['website'].sudo().get_current_website()
        if website.theme_id.name != 'theme_umaswadam':
            return
        raise UmaSignInRedirect('/account/login?' + url_encode({'redirect': target}))

    @classmethod
    def _post_dispatch(cls, response):
        super()._post_dispatch(response)
        if response is None or not hasattr(response, 'headers') or 'Cache-Control' in response.headers:
            return
        path = request.httprequest.path
        # Backend and asset routes keep their own caching.
        if path.startswith('/web/') and not path.startswith(('/web/signup', '/web/reset_password')):
            return
        # A route with auth='none' has no user at all: request.env.user is empty, and _is_public()
        # then raises ValueError (Expected singleton), which turned the response into a 500.
        try:
            signed_in = bool(request.env.uid) and not request.env.user._is_public()
        except (AttributeError, ValueError):
            signed_in = False
        if signed_in or _is_no_store_path(path):
            response.headers['Cache-Control'] = 'no-store'

    @classmethod
    def _handle_error(cls, exception):
        # A raised HTTPException on a website route is rendered as an error page (418 here), so a
        # redirect is returned as a response instead. Odoo serves `error_response` as it is.
        if isinstance(exception, UmaSignInRedirect):
            return request.redirect(exception.url, code=303)
        return super()._handle_error(exception)
