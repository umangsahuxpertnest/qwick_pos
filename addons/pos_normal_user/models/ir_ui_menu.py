from odoo import api, models, tools

# Applications a "Normal User" is allowed to see. Everything else is hidden.
ALLOWED_ROOT_XMLIDS = (
    "point_of_sale.menu_point_root",
    "purchase.menu_purchase_root",
    "pos_normal_user.menu_product_master_root",
    # The Reports dashboard is meant for every internal user, and a Normal
    # User is an internal user. Listed by name rather than imported so this
    # module keeps working when pos_reports_dashboard is not installed - the
    # loop below skips xmlids it cannot resolve.
    "pos_reports_dashboard.menu_pos_reports_root",
    # Receiving is the one job on this list a Normal User does every week,
    # so the app has to be visible to the role. Listed by name for the same
    # reason as the line above: the loop below skips xmlids it cannot
    # resolve, so this is a no-op where purchase_receipts is not installed.
    "purchase_receipts.menu_purchase_receipts_root",
    # The "main_menu" addon repurposes the navbar Apps button to open its home
    # dashboard (which is how the user switches between apps), and stores that
    # root menu in the navbar. Hiding it crashes the navbar (reading 'actionID'
    # of undefined) and removes app-switching. The home itself filters this root
    # out of its app cards, so keeping it visible does NOT add a 4th app card.
    "main_menu.main_menu_root",
)


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    @api.model
    @tools.ormcache("frozenset(self.env.user.groups_id.ids)", "debug")
    def _visible_menu_ids(self, debug=False):
        """Restrict Normal Users to the whitelisted applications only.

        We post-filter the standard visible-menu computation. The override is a
        no-op for everyone except non-admin users that hold the Normal User
        role, so administrators and all other roles keep their full menus.
        """
        visible = super()._visible_menu_ids(debug=debug)

        group = self.env.ref(
            "pos_normal_user.group_pos_normal_user", raise_if_not_found=False
        )
        if not group or group.id not in self.env.user.groups_id.ids:
            return visible
        # Never lock out a system administrator.
        if self.env.user.has_group("base.group_system"):
            return visible

        allowed_root_ids = []
        for xmlid in ALLOWED_ROOT_XMLIDS:
            menu = self.env.ref(xmlid, raise_if_not_found=False)
            if menu:
                allowed_root_ids.append(menu.id)

        allowed = set(
            self.with_context(**{"ir.ui.menu.full_list": True})
            .search([("id", "child_of", allowed_root_ids)])
            .ids
        )
        return visible & allowed
