# Copyright (C) Softhealer Technologies.
# Part of Softhealer Technologies.
{
    "name": "Internal Category To POS Category Management",
    "author": "Softhealer Technologies",
    "license": "OPL-1",
    "website": "https://www.softhealer.com",
    "support": "support@softhealer.com",
    "version": "0.0.2",
    "category": "Point Of Sale",
    "summary": "Internal Category To POS Category Management Manage Product Category Set Internal To Pos Category Sync Product Category Linking Product Category To POS Category Merge Product Categories POS Category From Internal Category Odoo",
    "description": """ Category Management is the collaborative process of organizing categories as independent business units, aimed at producing business results by focusing on delivering value to a customer. Many shops have troubling to manage product category with the PoS category that's the reason for consumer decline. So that's why we create a module to manage your product internal category with the PoS category. This module will help you to add the PoS category from the product category. Also If you have a plethora of products and you want to set PoS Category in one click so you can do that thing with this module. You can sync a new category while you create it with the PoS category. While you linked all products with the corresponding PoS category that time you can also enable the option 'Available in PoS' default in one click.
 Internal Category To POS Category Management Odoo.
 Manage Product Category And POS Category Module, Product Category Sync With POS Category, Linking OF Product Category With POS Category, Feature Of Merge Product Categories, Set Product Internal Category To POS Category Odoo.
 Manage Product Category App, Set Internal To Pos Category, Sync Product Category Module, Linking Product Category To POS Category, Merge Product Categories Odoo.""",
    "depends": ['product', 'point_of_sale'],
    "data": [
        'security/ir.model.access.csv',
        'views/pos_config_settings.xml',
        'views/view.xml',
        'wizard/merge_category_wizard.xml',
    ],
    "images": ['static/description/background.png', ],
    "installable": True,
    "auto_install": False,
    "application": True,
    "price": "35",
    "currency": "EUR"
}
