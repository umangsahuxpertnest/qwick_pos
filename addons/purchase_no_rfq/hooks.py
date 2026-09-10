# Copyright (C) 2021-Today GRAP (http://www.grap.coop)
# @author: Sylvain LE GAL (https://twitter.com/legalsylvain)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api


def uninstall_hook(env):
    """
    Uninstall hook to unhide the RFQ menu and restore its sequence,
    and recreate the purchase report action.
    """
    menu_rfq = env.ref("purchase.menu_purchase_rfq", raise_if_not_found=False)
    if menu_rfq:
        menu_rfq.write(
            {
                "groups_id": [(5,)],
                "sequence": 0,
            }
        )

    report_action = env.ref("purchase.report_purchase_quotation", raise_if_not_found=False)
    if report_action:
        report_action.create_action()
