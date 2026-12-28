# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Product Page',
    'summary': 'Product page: gallery with full screen photos, badges and ratings, delivery check by pincode, tabs and "You may also like".',
    'description': """
Product page for the UmaSwadam shop. Installed on umaswadam only.

- Gallery: thumbnails down the left, the photos and the video of the product, the wishlist heart and a full
  screen view with arrows and the keyboard. Odoo's zoom on hover stays on.
- Out of stock: the theme's red ribbon on the photo, here and on the "You may also like" cards.
- Details: badges (special offer, bestseller), average stars and the number of approved reviews, a link to the
  video reviews, the price with the original price struck through, variants, quantity, Add to cart and Buy now.
- Delivery card: pincode check (postal lookup), the charge for each zone with its expected date, and the shop's
  promises and return policy link. Expected dates count business days, skipping Sundays.
- Tabs: Product details (description, shelf life, storage), Ingredients, Nutritional facts, Customer reviews,
  Video reviews, FAQ. A tab with no content is hidden; the two review tabs always show.
- You may also like: up to eight published products from the same eCommerce category, with a rating, the price,
  wishlist, quantity and Add to cart. Arrows scroll the row.
- Mobile: the same blocks stack in that order, and a bar with the price and Add to cart appears when the form's
  own button scrolls out of view.

Nothing here changes a controller of Odoo's. The product page is inheritance on website_sale; the only new route
is the pincode check (/uma/delivery/check). Shipping rates come from umaswadam_delivery.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.3.0',
    'license': 'LGPL-3',
    'depends': [
        'website_sale',
        'website_sale_wishlist',
        'theme_umaswadam',
        'umaswadam_delivery',
        'umaswadam_pincode',
        'umaswadam_reviews',
    ],
    'data': [
        'views/product_template_views.xml',
        'views/delivery_carrier_views.xml',
        'views/product_page.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'umaswadam_product_page/static/src/scss/product_page.scss',
            'umaswadam_product_page/static/src/js/product_page.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
