# -*- coding: utf-8 -*-
##############################################################################
#
# Copyright 2025 Odoo IT now <http://www.odooitnow.com/>
# See LICENSE file for full copyright and licensing details.
#
##############################################################################

{
    'name': 'Execute Python Code from Odoo Frontend',
    'category': 'Extra Tools',
    'summary': 'Execute python code from Odoo Frontend',

    'version': '18.0.0.1',
    'description': """
Execute python code staright from Odoo frontend
===============================================
In this module user will be able to run a python code staright from Odoo frontend.
""",
    
    'author': 'Odoo IT now',
    'website': 'http://www.odooitnow.com/',
    'license': 'Other proprietary',
    
    'depends': ['base'],
    
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'view/python_code_view.xml'
    ],
    'images': ['images/OdooITnow_screenshot.png'],
    
    'price': 10,
    'currency': 'EUR',

    'installable': True,
    'application': False,
    'auto_install': False
}
