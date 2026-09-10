# __manifest__.py
{
    'name': 'Pos Display Date ',
    'version': '18.0',
    'category': 'Tools',
    "author": "xpertnest",
    "website": "https://xpertnest.com/",
    'summary': 'Extracts the information from the vendor bills in image or pdf formatt and creates bill.',
    'depends': ['point_of_sale','base_setup'],

    'assets': {
        'point_of_sale._assets_pos': [
            'xp_pos_display_date_on_pos_screen/static/src/**/*',
        ],
    },
    'data': [
        'data/ir_corn_email.xml',
        'views/xp_pos_config.xml',

    ],
    'images': ['static/description/download.jpeg'],

    'installable': True,
    'application': True,
}
