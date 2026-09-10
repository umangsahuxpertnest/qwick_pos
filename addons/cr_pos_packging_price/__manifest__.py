# -*- coding: utf-8 -*-

{
    'name': 'POS Packaging Price',
    'version': '18.0.1.0.2',
    'category': 'product',
    'sequence': 6,
    'summary': 'POS Packaging Price .',
    'description': """POS Packaging Price.""",
    'depends': ['base','web','product','hn_utility','point_of_sale','stock','pos_hr','base_setup'],
    "data": [
        "security/ir.model.access.csv",
        "data/ir_server_action.xml",
        "data/decimal_precision_data.xml",
        "views/pos_order_line_views.xml",
        "views/product_pricelist_item_views.xml",
        "views/cr_removed_orderline_item_views.xml",
        "views/stock_scrap_views.xml",
        "views/cancelled_orders_views.xml",
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'cr_pos_packging_price/static/src/app/**/*',
            'cr_pos_packging_price/static/src/overrides/**/*',
        ],
    },
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


