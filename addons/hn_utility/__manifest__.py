# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'HN Utility',
    'version': '18.0.1.0.7',
    'category': 'product',
    'sequence': 26,
    'summary': 'Utility .',
    'description': """Utility.""",
    # auth_signup supplies `reset_password_enabled` / `signup_enabled` to the
    # login qcontext, which views/login_templates.xml reads.
    'depends': ['product','purchase','purchase_product_matrix','stock', 'point_of_sale', 'web', 'auth_signup'],
    'data': [
        # 'security/ir.model.access.csv',
        'views/product_template_views.xml',
        'views/product_packaging_patch_view.xml',
        'views/purchase_order_line.xml',
        'views/branding.xml',
        'views/login_templates.xml',
        'views/pos_orders.xml'
    ],
    'assets': {
        'web.assets_backend': [
            '/hn_utility/static/src/scss/custom_backend.scss',
        ],
        'web.assets_frontend': [
            '/hn_utility/static/src/scss/custom_frontend.scss',
            '/hn_utility/static/src/login/login.scss',
            '/hn_utility/static/src/login/login.js',
        ],
        'point_of_sale._assets_pos': [
            'hn_utility/static/src//**/*',
            # the login page is frontend-only; keep it out of the POS bundle
            ('remove', 'hn_utility/static/src/login/login.scss'),
            ('remove', 'hn_utility/static/src/login/login.js'),
            # 'hn_utility/static/src/xml/partner_list.xml',
            # '/hn_utility/static/src/app/patch_control_buttons.js',
        ],
    },
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'application': True,

}


