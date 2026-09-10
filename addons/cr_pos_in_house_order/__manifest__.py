# -*- coding: utf-8 -*-
# Part of Creyox Technologies.
{
    "name": "POS In House Order",
    "author": "Creyox Technologies",
    "website": "https://www.creyox.com",
    "support": "support@creyox.com",
    "category": "Point of Sale",
    "summary": """Add an In House action button to the Odoo POS interface with a comment popup, store comments in POS orders, introduce an In House state, and provide a filter for In House orders.
    This module enhances the POS by enabling in-house order processing with zero pricing and cash payment validation.

        POS In House Button,
        Odoo POS In House Order,
        POS Comment Popup,
        In House State POS,
        POS Order Comment Field,
        Odoo POS In House Filter,
        POS In House Customization,
        Odoo 18 POS In House Module,
        POS Order State Management,
        In House Order Processing in POS,
        Odoo POS Comment Storage,
        POS In House Workflow,
        Odoo POS Order Customization,
        POS In House Status Filter,
        Odoo POS In House Solution,
        How to add In House button in Odoo 18 POS,
        Odoo POS In House Extension,
        POS In House Order Management,
        Odoo POS In House Addon,
        Best POS In House Module for Odoo.
    """,
    "version": "18.0.0.1",
    "license": "OPL-1",
    "description": """
    The POS In House Order module for Odoo 18 introduces an 'In House' action button in the Point of Sale (POS) interface. 
    When clicked, it opens a popup for clients to enter a comment. Upon confirmation, the POS order is validated with a unit price of 0, 
    using a default cash payment method, and set to a new 'In House' state. The comment is stored in a dedicated field in the POS order, 
    and a filter is added to easily view In House orders in the backend.

        POS In House Button,
        Odoo POS In House Order,
        POS Comment Popup,
        In House State POS,
        POS Order Comment Field,
        Odoo 18 POS In House Filter.

    Features:
    - In House Action Button: Adds a button to trigger in-house order processing in POS.
    - Comment Popup: Allows clients to enter comments via a user-friendly popup.
    - Zero Pricing: Automatically sets the unit price of order lines to 0.
    - Cash Payment Validation: Validates orders using the default cash payment method.
    - In House State: Introduces a new 'In House' state for POS orders.
    - Comment Storage: Stores client comments in a dedicated POS order field.
    - In House Filter: Provides a filter to view In House orders in the backend.
    - Compatible with Odoo 18: Fully optimized for the latest Odoo version.

    Why Choose This Module?
    - Streamlined Workflow: Simplifies in-house order processing with automated validation.
    - Enhanced Tracking: Stores comments and uses a dedicated state for better order management.
    - User-Friendly: Intuitive button and popup interface for POS users.
    - Customizable: Easily adapt to specific business needs.

    Use Cases:
    - Restaurants or cafes processing in-house orders with special instructions.
    - Retail businesses offering in-house services with zero-cost transactions.
    - Companies needing to track in-house orders separately in POS.

    Perfect for:
    - Businesses using Odoo POS for in-house order management.
    - Companies requiring comment storage for POS orders.
    - Organizations seeking to enhance POS order state tracking.
    """,
    "depends": ["point_of_sale","base"],
    "data": [
        "views/pos_order_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "cr_pos_in_house_order/static/src/app/custom_button/custom_button.js",
            "cr_pos_in_house_order/static/src/app/custom_button/custom_button.xml",
            "cr_pos_in_house_order/static/src/app/custom_popup/text_input_popup.js",
            "cr_pos_in_house_order/static/src/app/custom_popup/text_input_popup.xml",
        ],
    },
    "installable": True,
    "auto_install": False,
    "application": True,
    "images": ["static/description/banner.png"],
}
