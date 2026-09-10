# -*- coding: utf-8 -*-
#
#    OpenERP, Open Source Management Solution
#    Copyright (C) 2023 Leap4Logic Solutions PVT LTD
#    Email : sales@leap4logic.com
#################################################

{
    'name': "Top Sale Purchase Report",
    'category': 'Extra Tools',
    'version': '18.0.1.0',
    'sequence': 1,
    'summary': """Top Report, Top Sales, Top Purchase, Sales Top Product Report, Purchase Top Product Report, Top Customer, Top Supplier, Top Vendor, Sale, Purchase, Product, Top, Top Product, Top Sale, Top Purchase, Top Selling Product Report, Top Purchased Product Report,  Top Purchased Product Customers,Top Purchased Product Suppliers.""",
    'description': """This Plugin will Help to Print Top Products Sale Based on Higher Quantity or Price as well as the Top Customers and Top Products Purchased Based on Higher Quantity or Price as well as the Top Suppliers in PDF and Excel.""",
    'author': 'Leap4Logic Solutions Private Limited',
    'website': 'https://leap4logic.com/',
    'depends': ['sale', 'purchase'],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'report/top_report.xml',
        'wizard/leap_top_report.xml',
    ],
    'installable': True,
    'application': True,
    'images': ['static/description/banner.gif'],
    'license': 'OPL-1',
    'price': '15.99',
    'currency': 'USD',
    'live_test_url': 'https://youtu.be/xzUZkMtkIv8',
}

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
