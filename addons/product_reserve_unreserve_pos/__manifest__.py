{
    "name": "Product Reserved Unreserved POS",
    "version": "18.0",
     "depends": [
        "product","point_of_sale","cr_pos_packging_price"


    ],
    "data": [
        'security/ir.model.access.csv',
        "views/product_product.xml",
    ],
    'assets': {
        'web.assets_backend': [],
        'point_of_sale._assets_pos': [
            # 'sdpl_customer_age_calculate/static/src/js/CheckAgeButtons.js',
            # 'sdpl_customer_age_calculate/static/src/js/atcase_button.js',
            'product_reserve_unreserve_pos/static/src/**/*',
        ],
    },
    # "uninstall_hook": "uninstall_hook",
    "installable": True,
}
