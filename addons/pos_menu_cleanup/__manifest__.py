# -*- coding: utf-8 -*-
{
    "name": "POS Menu Cleanup",
    "version": "18.0.1.0.0",
    "category": "Point of Sale",
    "summary": "Removes duplicated menus and groups the POS reports under one folder.",
    "description": """
POS Menu Cleanup
================

Odoo's menu tree had grown eleven entries under Point of Sale > Reporting,
coming from five different modules, including two folders that both meant
"POS reports" and several reports whose names differed by one letter.

This module regroups them under a single ``POS Reports`` folder and switches
off the menus that were exact duplicates of a menu another module already
provided.

Design rules
------------

* **No vendor module is edited.** Every change is a write on an existing
  ``ir.ui.menu`` record, made from this module's own data file. The records
  keep belonging to the modules that created them.
* **No action, report, view or model is removed.** Only ``name``,
  ``parent_id``, ``sequence`` and ``active`` are touched, so every report
  stays exactly as reachable and as functional as it was.
* **Reversible.** The state of every menu is snapshotted at install time and
  restored on uninstall. See ``hooks.py`` and the README.

Surviving vendor upgrades
-------------------------

Odoo treats an existing menu's name, parent, sequence and active flag as
customisation and does not rewrite them when the module that declared the
menu is upgraded. Verified on a copy of the live database: ``-u`` on both
``advanced_pos_reports`` and ``pos_report_generator`` left this cleanup
fully in place.

If a future Odoo version ever changes that, ``-u pos_menu_cleanup`` puts
everything back in one step - which is the reason all of this lives in one
module instead of being edited into the vendor files.

Reverting
---------

Uninstalling restores every menu to its pre-install state from the snapshot
taken by ``pre_init_hook``. Verified on a copy of the live database: install
then uninstall returns all 586 menu rows byte-identical to the original.
""",
    "author": "Yogashna",
    "license": "LGPL-3",
    "depends": [
        "point_of_sale",
        "pos_report_generator",
        "advanced_pos_reports",
        "bi_pos_closed_session_reports",
        "cr_pos_packging_price",
        "l4l_top_report",
    ],
    "data": [
        "data/pos_reporting_menus.xml",
        "data/menu_duplicates.xml",
    ],
    "pre_init_hook": "pre_init_hook",
    "post_init_hook": "post_init_hook",
    "uninstall_hook": "uninstall_hook",
    "installable": True,
    "auto_install": False,
    "application": False,
}
