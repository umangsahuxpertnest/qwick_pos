# -*- coding: utf-8 -*-
"""Two stock pages this site should not show visitors (client review, 2026-12-24).

Both overrides act only on a website that uses this theme; any other website gets the stock page.
The sitemap side is in models/website.py.
"""
from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request
from odoo.addons.account.controllers.terms import TermsController
from odoo.addons.website.controllers.main import Website


def _uma_site():
    website = getattr(request, 'website', None)
    return bool(website) and website._uma_is_theme_site()


class UmaTermsController(TermsController):

    @http.route()
    def terms_conditions(self, **kwargs):
        """/terms showed the invoice terms, which here are Odoo's sample text ("You should update this
        document"). The client's terms are the /terms-and-conditions page, so /terms moves there for
        good (301): old links, and the stock "Terms and Conditions" links, land on the real terms."""
        if _uma_site():
            return request.redirect('/terms-and-conditions', code=301)
        return super().terms_conditions(**kwargs)


class UmaWebsite(Website):

    @http.route()
    def website_info(self, **kwargs):
        """/website/info lists the apps installed on the system. Visitors and customers get the
        "page not found" page; staff (internal users) still see it."""
        if _uma_site() and not request.env.user._is_internal():
            raise NotFound()
        return super().website_info(**kwargs)
