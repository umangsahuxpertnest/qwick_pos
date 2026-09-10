# -*- coding: utf-8 -*-
"""Install and uninstall hooks.

Odoo 18 passes ``env`` to all three. pre_init and post_init only run on a fresh
install, not on ``-u``, which is what we want: the snapshot has to be taken
once, against the untouched tree.
"""

from . import menu_cleanup


def pre_init_hook(env):
    """Record the menu tree before any of this module's data is loaded."""
    menu_cleanup.snapshot(env)


def post_init_hook(env):
    """Deal with the menus that have no XML ID.

    These cannot be addressed from a data file, so they are handled here. The
    work is idempotent and can be re-run by hand after an upgrade with::

        odoo shell -d <db>
        >>> from odoo.addons.pos_menu_cleanup import menu_cleanup
        >>> menu_cleanup.fix_orphans(env); env.cr.commit()
    """
    menu_cleanup.fix_orphans(env)


def uninstall_hook(env):
    """Put every menu back, and empty the folders this module owns.

    ir.ui.menu.parent_id is ondelete="restrict", so leaving vendor menus
    parented under our folders would make the uninstall fail on a foreign key.
    """
    menu_cleanup.restore(env)
