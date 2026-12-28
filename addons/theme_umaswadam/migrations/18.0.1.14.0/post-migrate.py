# -*- coding: utf-8 -*-
"""18.0.1.14.0 (client review, 2026-12-24), on websites that use this theme only:

1. The website's price list was still called "product test". Shoppers do not see it, but its name is
   in the shop page's code. It is the site's only price list (rupees, no price rules), so it is renamed,
   not removed: the prices and the orders that use it stay as they are.
2. The sitemap is cached for 12 hours. The cached copy is deleted so the next request builds it again
   without /terms, /website/info, /saas/login and the empty category pages.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

TEST_NAME = 'product test'
NEW_NAME = 'UmaPrasad Online (INR)'


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    websites = env['website'].search([]).filtered(lambda w: w.theme_id.name == 'theme_umaswadam')
    if not websites:
        return
    pricelists = env['product.pricelist'].with_context(active_test=False).search(
        [('name', '=', TEST_NAME), ('website_id', 'in', websites.ids)])
    if pricelists:
        pricelists.write({'name': NEW_NAME})
        _logger.info('theme_umaswadam: price list %s renamed "%s" -> "%s"', pricelists.ids, TEST_NAME, NEW_NAME)
    for website in websites:
        cached = env['ir.attachment'].search(
            [('type', '=', 'binary'), ('url', '=like', '/sitemap-%d-%%' % website.id)])
        if cached:
            _logger.info('theme_umaswadam: %s cached sitemap file(s) deleted for website %s', len(cached), website.id)
            cached.unlink()
