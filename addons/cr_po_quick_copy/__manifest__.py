# -*- coding: utf-8 -*-
# Part of Creyox Technologies
{
    "name": "Purchase Order Duplication",
    "author": "Creyox Technologies",
    "website": "https://www.creyox.com",
    "support": "support@creyox.com",
    "version": "18.0",
    "summary":
        """
        Adding Duplicate button in Purchase oreder Form & Tree view
        """,
    "sequence": 1,
    "description":
        """
        Adding Duplicate button in Purchase oreder Form & Tree view
        """,
    "category": "Purchase",
    # "price": "79",
    # "currency": "USD",
    "license": "AGPL-3",
    "depends": ["base", "purchase"],
    "data": [
        "views/purchase_order.xml",
    ],
    "installable": True,
    "auto_install": False,
    "application": True,
    "images": ["static/description/banner.png"],
}