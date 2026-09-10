{
    'name': 'POS Fast Open',
    'summary': 'Opens the POS screen in seconds by caching the static part of the session payload',
    'description': """
Opening the POS calls ``pos.session.load_data``, which re-reads the whole
catalogue through the ORM on every single open. On a 7 000 product database
that is ~10 seconds of pure Python, even though the same bytes are produced
every time.

This module caches the session-independent part of that payload (the product
catalogue and, when installed, the multi-barcode table) in a compressed
attachment, keyed on a fingerprint of the tables it is built from. Any product,
template, packaging or tax change invalidates the cache automatically, so the
POS never serves stale data.
""",
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'license': 'LGPL-3',
    'author': 'QwikTech',
    'depends': ['point_of_sale'],
    'data': [
        'data/ir_cron.xml',
    ],
    'installable': True,
    'auto_install': False,
}
