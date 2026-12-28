# -*- coding: utf-8 -*-
{
    'name': 'UmaPrasad Theme',
    'summary': 'UmaPrasad online shop: Indian namkeen, snacks, farsan and sweets. Maroon, cream and gold.',
    'description': """
UmaPrasad / UmaSwadam website theme (redesign, 18.0.1.4.0).

- Header: one bar with a large logo, Shop (with the categories as a dropdown), About Us (vuf.org),
  Reviews, Contact Us, a product search, Login / Register (signed in: an account menu with My Orders,
  Wishlist and Log out), wishlist, and the cart with its item count and total. (The red announcement
  bar above it was removed in 18.0.1.11.0.)
- Phone menu: the categories, About Us, Reviews and Contact Us; Sign in and Create an account, or
  My Account, My Orders and Log out (18.0.1.14.0).
- The shop page is the front page ("/" opens it): the promotion slider (Website > Homepage Banners when
  umaswadam_banner is installed; a banner can be a text slide or a full-width picture slide) above the
  product grid; customer video reviews (umaswadam_reviews) and four feature boxes (traditional recipes,
  premium quality, delivery across India, customer support) below it, just above the footer.
  (The "Bestselling Products" row was removed in 18.0.1.11.0.)
- Shop by Category: in the shop's left column under Tags, on every shop page, and in the phone filter
  panel under Tags. Only categories with a product to buy are offered (menu, column, panel, footer,
  sitemap). No "Shop" heading and no category tabs above the grid (18.0.1.14.0).
- Product cards: photo, name, price, wishlist heart on the photo's corner, quantity selector (+ / -),
  Add to cart, hover effects.
  A product with a pack choice goes to its page to choose the pack.
- Out of stock: a red ribbon across the corner of the photo when nothing is left to sell, on the shop
  cards, the product page and "You may also like"; a grey "Out of stock" button replaces Add to cart
  when the product may not be ordered without stock (18.0.1.15.0).
- Footer: company, quick links, categories, contact details, then Policies in the same row, payment
  methods, and the copyright line (its "Terms & Condition" links to the terms page). No social icons
  (removed in 18.0.1.12.0; they stay on Contact Us, About us and Follow us).
- Policy pages (views/policies.xml): Terms and Conditions, Privacy Policy, Shipping Policy, and
  Cancellation and Refund Policy, with the text the client supplied.
- Shipping & Returns page: the delivery rates from umaswadam_delivery.
- Customer sign-in and sign-up, About us, Follow us, Contact Us (details from the company master).
- WhatsApp chat button (wa.me link to the company phone).
- /pos?db=<name> opens the backend login (a 302 rewrite in data/website_rewrite.xml, used only when no route matches).
- /terms (Odoo's sample terms) moves to /terms-and-conditions (301); /website/info (installed apps) is
  "not found" for visitors; the sitemap leaves out those two, /saas/login and empty category pages
  (controllers/site_pages.py, models/website.py). The 18.0.1.14.0 migration renames the test price list
  "product test" and clears the cached sitemap.

Opt-in: this is an Odoo theme module. It only applies to a website that chooses it
(Website > Configuration > Themes). Installing the module on its own changes nothing,
and no other module depends on it.
    """,
    'author': 'Yogashna',
    'category': 'Inventory/Inventory',
    'version': '18.0.1.15.0',
    'license': 'LGPL-3',
    'depends': ['website', 'website_sale', 'website_sale_wishlist', 'portal'],
    'data': [
        'views/layout.xml',
        'views/pages.xml',
        'views/shop.xml',
        'views/landing.xml',
        'views/shipping.xml',
        'views/policies.xml',
        'views/account.xml',
        'views/checkout.xml',
        'views/portal.xml',
        'data/website_rewrite.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'theme_umaswadam/static/src/scss/theme.scss',
            'theme_umaswadam/static/src/js/header.js',
            'theme_umaswadam/static/src/js/uma_shop.js',
            'theme_umaswadam/static/src/js/auth_forms.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
