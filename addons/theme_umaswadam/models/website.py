# -*- coding: utf-8 -*-
import re

from odoo import models

THEME = 'theme_umaswadam'

# Pages left out of this site's sitemap (client review, 2026-12-24):
# - /terms: the account module's invoice terms (Odoo's sample text); the route now sends visitors on to
#   /terms-and-conditions, which is in the sitemap as a page of its own.
# - /website/info: the list of installed apps; hidden from visitors (controllers/site_pages.py).
# - /saas/login: the SaaS master's sign-in route (wk_saas_tool). It answers an error to anyone else.
UMA_SITEMAP_HIDDEN = {'/terms', '/website/info', '/saas/login'}
UMA_CATEGORY_URL = re.compile(r'^/shop/category/(?:[^/]*-)?(\d+)/?$')


class Website(models.Model):
    _inherit = 'website'

    def _uma_is_theme_site(self):
        """True for a website that uses this theme (sudo: visitors cannot read ir.module.module)."""
        return self[:1].sudo().theme_id.name == THEME

    def _uma_live_category_ids(self):
        """Ids of the website categories that hold a product a visitor can buy here, directly or
        through a subcategory (a category page lists its subcategories' products too)."""
        self.ensure_one()
        products = self.env['product.template'].sudo().search(
            [('is_published', '=', True), ('sale_ok', '=', True)] + self.website_domain())
        ids = set()
        for path in products.public_categ_ids.mapped('parent_path'):
            ids.update(int(part) for part in (path or '').split('/') if part)
        return ids

    def _uma_shop_categories(self):
        """Top-level categories that have something to show, in the shop's order. Used by the header
        menu (desktop and phone), the shop's left column and filter panel, and the footer, so an empty
        category is offered nowhere."""
        self.ensure_one()
        live = self._uma_live_category_ids()
        if not live:
            return self.env['product.public.category']
        return self.env['product.public.category'].search(
            [('parent_id', '=', False), ('id', 'in', list(live))] + self.website_domain())

    def _enumerate_pages(self, query_string=None, force=False):
        """The sitemap (and the editor's link suggestions) without the pages above, and without
        category pages that have no product (they show "0 results")."""
        pages = super()._enumerate_pages(query_string=query_string, force=force)
        if not self._uma_is_theme_site():
            yield from pages
            return
        live = None
        for page in pages:
            path = (page.get('loc') or '').split('?', 1)[0]
            if path in UMA_SITEMAP_HIDDEN:
                continue
            match = UMA_CATEGORY_URL.match(path)
            if match:
                if live is None:
                    live = self[:1]._uma_live_category_ids()
                if int(match.group(1)) not in live:
                    continue
            yield page
