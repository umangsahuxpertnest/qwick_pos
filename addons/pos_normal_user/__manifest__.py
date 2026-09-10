{
    "name": "POS Normal User (Restricted Menus)",
    "version": "18.0.1.0.0",
    "summary": "A locked-down 'Normal User' role that only sees POS, Product Master and Purchase Order.",
    "description": """
Normal User role for the POS deployment
=======================================

Adds a single security role **Normal User**. A user with this role (and who is
NOT a system administrator) sees only three applications in the menu:

* **Point of Sale** - operate the POS (full access).
* **Product Master** - Products, Variants and Product Categories (full create/edit).
* **Purchase** - create and manage purchase orders (full access).

Every other application (Sales, Inventory, Accounting, Discuss, Calendar,
Settings, ... and any app installed later) is hidden for this role, by
overriding ``ir.ui.menu._visible_menu_ids``. The restriction only applies to
Normal Users - administrators and every other role are untouched.
    """,
    "author": "Yogashna",
    "category": "Point of Sale",
    "license": "LGPL-3",
    "depends": [
        "point_of_sale",
        "purchase",
        "product",
    ],
    "data": [
        "security/pos_normal_user_groups.xml",
        "security/ir.model.access.csv",
        "views/product_master_simple_form.xml",
        "views/purchase_quick_product_views.xml",
        "views/product_master_menus.xml",
    ],
    "installable": True,
    "application": False,
}
