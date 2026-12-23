# -*- coding: utf-8 -*-
{
    'name': 'UmaSwadam Homepage Banners',
    'summary': 'The homepage slider banners for umaswadam, edited from the back end.',
    'description': """
Homepage banners for umaswadam.

Website > Site > Homepage Banners lists the slides of the shop's homepage slider: picture, headline,
sub-headline, button text and button link, the order, and on/off. The theme (theme_umaswadam)
shows the active ones, in order.

Two kinds of slide:

- Text slide: headline, sub-headline and button, with an optional square picture beside them
  (cropped to 1000 x 1000 px when saved).
- Picture slide (18.0.1.1.0): a finished banner design, 1920 x 600 px, fills the whole slide and the
  whole slide opens the button link. An optional 800 x 800 px phone picture replaces it on phones.
  Other sizes are cropped from the centre to those shapes when saved.

Installed on umaswadam only. Sites that have the theme without this module keep their own slider.
    """,
    'author': 'Yogashna',
    'category': 'Website/Website',
    'version': '18.0.1.1.1',
    'license': 'LGPL-3',
    'depends': ['website'],
    'data': [
        'security/ir.model.access.csv',
        'views/umaswadam_banner_views.xml',
        'data/umaswadam_banner_data.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
