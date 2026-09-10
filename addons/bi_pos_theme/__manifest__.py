# -*- coding: UTF-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'BI POS Theme',
    # 20, not 2. This module shipped as bare '18.0' for a long time, and Odoo's
    # adapt_version() turns a version equal to the series into '<series>.<version>'
    # -- so what is recorded in ir_module_module is 18.0.18.0. Anything starting
    # 18.0.2 therefore reads as a DOWNGRADE and every migration script is
    # silently skipped (no error, no log line). Do not renumber this downwards.
    'version': '18.0.20.0.0',
    'description': """
        Changed the layout of the pos screen
    """,
    # Deliberately NOT depending on pos_product_master, even though the Qwik
    # Items picker opens its create page: this server runs several databases
    # out of one container, and pos_product_master is installed on some of
    # them only. An installed module whose dependency is uninstalled is
    # dropped from the registry at startup, so the dependency would take the
    # whole theme down on every database that does not have it. The picker
    # picks the create page up through the `product_master_components`
    # registry instead, and falls back to its own form view when nothing is
    # registered there.
    'depends':['point_of_sale',
               # 'cr_pos_packging_price',
               'sdpl_customer_age_calculate',
               ],
    'assets': {
        'point_of_sale._assets_pos': [
            'bi_pos_theme/static/src/product_screen/product_screen.xml',
            'bi_pos_theme/static/src/product_screen/control_buttons.xml',
            'bi_pos_theme/static/src/product_screen/product_screen.js',
            'bi_pos_theme/static/src/product_screen/keypad_dock.js',

            # Superseded by scss/qwikpos_theme.scss, which carries over every
            # live rule from this file (numpad stacking, actionpad ordering,
            # control-button grid) on top of the Product Master design system.
            # 'bi_pos_theme/static/src/css/control_buttons.css',
            'bi_pos_theme/static/src/scss/qwikpos_theme.scss',
            # Superseded by the three files below: the map now ships with the
            # POS session instead of being fetched by an RPC from an async
            # setup(), buttons are matched on a stable id stamped onto the
            # template instead of on their visible text, and hidden tiles move
            # into the More sheet rather than becoming unreachable. To roll
            # back, comment the three out and restore this line.
            # 'bi_pos_theme/static/src/app/label_override.js',
            #
            # Order matters only for readability: button_stamp.js registers a
            # template processor, and templates are not parsed until the first
            # component mounts, which is after the whole bundle has evaluated.
            'bi_pos_theme/static/src/app/button_catalog.js',
            'bi_pos_theme/static/src/app/button_stamp.js',
            'bi_pos_theme/static/src/app/button_pad.js',
            # 'bi_pos_theme/static/src/css/control_buttons_deprecated.css',
            # 'bi_pos_theme/static/src/css/control_buttons_old.css',
            'bi_pos_theme/static/src/product_screen/qwik_items_button.js',
            'bi_pos_theme/static/src/product_screen/qwik_items_button.xml',
            'bi_pos_theme/static/src/product_screen/qwik_saver_screen.xml',
            'bi_pos_theme/static/src/saver_screen/qwick_saver_screen.js',
            # 'bi_pos_theme/static/src/xml/rename_buttons_popup.xml'
        ],
    },
    'data': [
        'security/ir.model.access.csv',

        'views/pos_config_views.xml',
        'views/qwik_items_views.xml',
    ],
    'auto_install': False,
    'application': True,
    'installable':True,
}
