{
    'name': 'POS Order Reservation',
    'version': '1.0',
    'category': 'Point of Sale',
    'summary': 'Allows reserving POS orders for later fulfillment',
    'depends': ['point_of_sale','stock'],
    'data': [
        'views/pos_order_views.xml',
    ],

    'assets': {
        'point_of_sale._assets_pos': [
            'xp_pos_order_reservation/static/src/**/*',
        ],
    },
    'installable': True,
    'application': True,
}
