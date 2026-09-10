# -*- coding: utf-8 -*-
# Part of Softhealer Technologies.
{
    'name': "FSN (Fast,Slow & Non-Moving) Inventory Report",
    'author': 'Softhealer Technologies',
    'website': 'https://www.softhealer.com',
    "support": "support@softhealer.com",
    'category': 'Warehouse',
    'version': '0.0.1',
    "summary": "FSN Report FSN Inventory Report Inventory Fast Moving Product Report Slow Moving Product Report Inventory Non Moving Product Report Inventory FSN Analysis Report Fast Moving Report Slow Moving Report Non Moving Report FSN Odoo Inventory Fast Moving Products Inventory slow moving products Inventory non moving products Fast Moving stock Slow moving stock Non moving stock Product FSN Reports FSN (Fast,Slow & Non-Moving) Inventory Report FSN Report FSN Inventory Report Fast,Slow & Non-Moving Inventory Report Odoo",
    "description": """We have made an FSN inventory report that helps to classify inventory items according to the product movement or rate of consumption. FSN classified in 3 groups,
F - Fast Moving,
S - Slow Moving,
N - Non Moving.
This module helps to generate and print stock FSN eports in PDF as well as excel format.""",
    "depends": ['base_setup', 'web', 'stock', 'sale_management'],
    "application": True,
    "data": [
        'security/sh_fsn_report_groups.xml',
        'security/ir.model.access.csv',
        'wizard/sh_advance_inventory_wizard_views.xml',
        'report/sh_advance_inventory_templates.xml',
    ],
    "auto_install": False,
    "installable": True,
    'images': ['static/description/background.png', ],
    "price": 50,
    "license": "OPL-1",
    "currency": "EUR"
}
