# -*- coding: utf-8 -*-
##############################################################################
#
# Part of Caret IT Solutions Pvt. Ltd. (Website: www.caretit.com).
# See LICENSE file for full copyright and licensing details.
#
##############################################################################

{
    'name': 'POS Order On Account',
    'version': '1.0',
    'license': 'LGPL-3',
    'summary': 'Reserve Order and Product without paying any amount',
    'category': 'Point of Sale',
    'description': '''
        Reserve Order and Product on customer account without paying any amount
        and when customer pay amount of order then order is confirm.
        create sale order from pos front end
    ''',
    'author': 'Caret IT Solutions Pvt. Ltd.',
    'website': 'https://www.caretit.com',
    'depends': ['point_of_sale', 'sale_management', 'web'],
    'images': ['static/description/banner.jpg'],
    'installable': True,
    'application': True,
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_on_account/static/src/xml/*.xml',
            'pos_on_account/static/src/js/show_on_account_list_screen.js',
            'pos_on_account/static/src/js/on_account.js',
        ],
    }
}
