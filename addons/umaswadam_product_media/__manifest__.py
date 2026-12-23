# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Product Media',
    'summary': 'One YouTube video per product, next to its photos.',
    'description': """
Product media for umaswadam, on top of the stock eCommerce Media section.

- Photos: as many as needed, uploaded as before.
- Video: one per product, and only a YouTube link. The video plays from YouTube, so no
  video file is stored on the server.
- Vimeo, Dailymotion, Instagram and Youku links are refused, and a second video on the
  same product is refused. A product's variants count together with the product itself.

Installed on umaswadam only.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',
    'depends': ['website_sale'],
    'installable': True,
    'application': False,
    'auto_install': False,
}
