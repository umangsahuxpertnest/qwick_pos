# -*- coding: utf-8 -*-
{
    'name': 'Customer Age calculate',
    'version': '18.0.1.0.1',
    'summary': """Customer Age calculate""",
    'description': """Customer age calculate on pos by using barcode""",
    'category': 'Point of Sale',
    'author': 'Sunray Datalinks Pvt Ltd',
    'company': 'Sunray Datainks Pvt Ltd',
    'maintainer': 'Jesing Rathod',
    'website': "https://www.sunraydatalinks.com",
    'depends': ['point_of_sale','product','cr_pos_packging_price',],
    'data': [
        'views/pos_config_view_form.xml',
        'views/product_template.xml',
    ],
    'assets': {
        'web.assets_backend': [],
        'point_of_sale._assets_pos': [
            # 'sdpl_customer_age_calculate/static/src/js/CheckAgeButtons.js',
            # 'sdpl_customer_age_calculate/static/src/js/atcase_button.js',
            'sdpl_customer_age_calculate/static/src/**/*',
            # 'sdpl_customer_age_calculate/static/src/js/age_confirm_popup_template.js',
            # 'sdpl_customer_age_calculate/static/src/xml/CheckAgeButtons.xml',
            # 'sdpl_customer_age_calculate/static/src/xml/CheckAtCase.xml',
            # 'sdpl_customer_age_calculate/static/src/xml/popup.xml',
            # 'sdpl_customer_age_calculate/static/src/xml/age_confirm_popup_template.xml',
        ]
    },
    'license': "AGPL-3",
    'installable': True,
    'application': True,
    'auto_install': False,
}
