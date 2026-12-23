# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class GoogleSiteVerification(http.Controller):
    """Google Search Console ownership file, served at the site root."""

    @http.route('/googlee1fe56257e0732cf.html', type='http', auth='public',
                website=True, sitemap=False)
    def google_site_verification(self, **kw):
        return request.make_response(
            'google-site-verification: googlee1fe56257e0732cf.html',
            headers=[('Content-Type', 'text/html; charset=utf-8')])
