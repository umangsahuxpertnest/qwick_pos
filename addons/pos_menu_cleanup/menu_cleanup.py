# -*- coding: utf-8 -*-
"""Menu de-duplication logic.

These are plain functions taking ``env`` rather than methods on an
``ir.ui.menu`` override, for two reasons:

* ``pre_init_hook`` runs before Odoo registers this module's own models, so a
  method on ``ir.ui.menu`` simply does not exist yet at the point the snapshot
  has to be taken.
* A module that inherits ``ir.ui.menu`` cannot be installed into a running
  server safely - the long-lived process ends up with two versions of
  ``load_menus`` in its ormcache keys and every user gets an empty menu until
  the service is restarted. Not overriding the model at all avoids that
  entirely, which matters when the target is a live shop.

Everything changed here is a write on a menu another module created. Odoo will
not undo those on uninstall, so the original values are snapshotted first.
"""

import json
import logging

_logger = logging.getLogger(__name__)

SNAPSHOT_PARAM = "pos_menu_cleanup.snapshot"

#: Every vendor-owned menu written to by data/pos_reporting_menus.xml and
#: data/menu_duplicates.xml. Keep this in step with those files - it is the
#: list the snapshot and the restore both work from.
TOUCHED_XMLIDS = (
    # regrouped under POS Reports > Sales
    "advanced_pos_reports.pos_sale_daily_menu",
    "pos_report_generator.pos_daily_sales_report",
    "pos_report_generator.pos_report_hourly_report",
    "pos_report_generator.pos_report_monthly_weakly_report",
    "advanced_pos_reports.pos_sale_top_selling_menu",
    "pos_report_generator.sale_profit_report_menu",
    # regrouped under POS Reports > Sessions
    "advanced_pos_reports.pos_sale_ongoing_menu",
    "bi_pos_closed_session_reports.close_session_report_1",
    "pos_report_generator.pos_daily_activity_report",
    "bi_pos_closed_session_reports.pos_session_report",
    # regrouped under POS Reports > Voids
    "cr_pos_packging_price.cr_removed_orderline_item_menu",
    "cr_pos_packging_price.menu_pos_order_line_cancel",
    # regrouped under POS Reports > Finance & Stock
    "pos_report_generator.pos_report_sub_menu",
    "pos_report_generator.pos_report_tax_report",
    "pos_report_generator.pos_report_vendor_report",
    "pos_report_generator.inventory_report_menu",
    # switched off as duplicates
    "pos_report_generator.pos_report_menu",
    "l4l_top_report.l4l_top_report_analysis_sales_menu",
)

#: Menus this module owns outright. Vendor menus get re-parented under these,
#: and ir.ui.menu.parent_id is ondelete="restrict", so uninstalling without
#: emptying them first raises a foreign key error.
OWNED_FOLDER_XMLIDS = (
    "pos_menu_cleanup.menu_pos_reports_sales",
    "pos_menu_cleanup.menu_pos_reports_sessions",
    "pos_menu_cleanup.menu_pos_reports_voids",
    "pos_menu_cleanup.menu_pos_reports_finance",
)

#: Where a re-parented menu goes if the snapshot cannot say where it came from.
FALLBACK_PARENT_XMLID = "point_of_sale.menu_point_rep"


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------

def _menus(env):
    """ir.ui.menu, with inactive records visible."""
    return env["ir.ui.menu"].with_context(active_test=False)


def _orphan_ids_by_name(env):
    """Menus with no ir_model_data row, grouped by their English name.

    Read through SQL so inactive menus are included and no context has to be
    threaded through.
    """
    env.cr.execute(
        """
        SELECT m.id, m.name->>'en_US'
          FROM ir_ui_menu m
     LEFT JOIN ir_model_data d
            ON d.model = 'ir.ui.menu' AND d.res_id = m.id
         WHERE d.id IS NULL
        """
    )
    orphans = {}
    for menu_id, name in env.cr.fetchall():
        orphans.setdefault(name, []).append(menu_id)
    return orphans


def _read_snapshot(env):
    raw = env["ir.config_parameter"].sudo().get_param(SNAPSHOT_PARAM)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        _logger.error("pos_menu_cleanup: stored snapshot is not readable JSON")
        return None


def _write_snapshot(env, snapshot):
    env["ir.config_parameter"].sudo().set_param(
        SNAPSHOT_PARAM, json.dumps(snapshot)
    )


def _clear_menu_cache(env):
    """Drop the cached menu tree so the navbar reflects the new layout."""
    try:
        env.registry.clear_cache()
    except AttributeError:  # pragma: no cover - older API
        env.registry.clear_caches()


# ----------------------------------------------------------------------
# snapshot / restore
# ----------------------------------------------------------------------

def snapshot(env):
    """Record the state of every menu this module is about to rewrite.

    Called from pre_init_hook, which Odoo runs before the data files are
    loaded, so what is captured here is genuinely the "before" state.
    """
    menus = {}
    for xmlid in TOUCHED_XMLIDS:
        menu = env.ref(xmlid, raise_if_not_found=False)
        if not menu:
            _logger.warning(
                "pos_menu_cleanup: %s not found, nothing to snapshot", xmlid
            )
            continue
        menu = menu.with_context(active_test=False)
        menus[xmlid] = {
            "name": menu.name,
            "parent_id": menu.parent_id.id or False,
            "sequence": menu.sequence,
            "active": menu.active,
        }

    # Orphans are keyed by database id: they have no xmlid to key on.
    orphans = {}
    for name, ids in _orphan_ids_by_name(env).items():
        for menu_id in ids:
            menu = _menus(env).browse(menu_id)
            orphans[str(menu_id)] = {
                "name": name,
                "parent_id": menu.parent_id.id or False,
                "sequence": menu.sequence,
                "active": menu.active,
            }

    # account.menu_finance is moved by the orphan fix but is not one of the
    # menus the data files touch, so it needs recording separately.
    extra = {}
    finance = env.ref("account.menu_finance", raise_if_not_found=False)
    if finance:
        finance = finance.with_context(active_test=False)
        extra["account.menu_finance"] = {
            "name": finance.name,
            "parent_id": finance.parent_id.id or False,
            "sequence": finance.sequence,
            "active": finance.active,
        }

    data = {"menus": menus, "extra": extra, "orphans": orphans, "relinked": []}
    _write_snapshot(env, data)
    _logger.info(
        "pos_menu_cleanup: snapshotted %s vendor menus, %s extra, %s orphans",
        len(menus),
        len(extra),
        len(orphans),
    )
    return data


def restore(env):
    """Put every menu back the way it was before this module was installed.

    Runs from uninstall_hook, i.e. before Odoo deletes the four folders this
    module owns. Emptying them here is what stops that delete from hitting the
    parent_id foreign key.
    """
    data = _read_snapshot(env)
    if not data:
        _logger.warning(
            "pos_menu_cleanup: no snapshot stored, leaving menus as they are"
        )
        return False

    fallback = env.ref(FALLBACK_PARENT_XMLID, raise_if_not_found=False)

    # 1. vendor menus, and account.menu_finance: name, parent, sequence, active
    for group in ("menus", "extra"):
        for xmlid, before in data.get(group, {}).items():
            menu = env.ref(xmlid, raise_if_not_found=False)
            if not menu:
                continue
            menu.with_context(active_test=False).write(
                {
                    "name": before["name"],
                    "parent_id": before["parent_id"],
                    "sequence": before["sequence"],
                    "active": before["active"],
                }
            )

    # 2. orphans: name, parent, sequence and active
    for menu_id, before in data.get("orphans", {}).items():
        menu = _menus(env).browse(int(menu_id))
        if not menu.exists():
            continue
        values = {
            "parent_id": before["parent_id"],
            "active": before["active"],
        }
        # name and sequence were added to the snapshot later than parent_id,
        # so tolerate an older snapshot that does not carry them.
        if before.get("name") is not None:
            values["name"] = before["name"]
        if before.get("sequence") is not None:
            values["sequence"] = before["sequence"]
        menu.write(values)

    # 3. drop the ir_model_data rows this module forged
    for model, module, name in data.get("relinked", []):
        env["ir.model.data"].sudo().search(
            [("module", "=", module), ("name", "=", name), ("model", "=", model)]
        ).unlink()

    # 4. anything still parented under our folders would block the delete
    for xmlid in OWNED_FOLDER_XMLIDS:
        folder = env.ref(xmlid, raise_if_not_found=False)
        if not folder:
            continue
        strays = _menus(env).search([("parent_id", "=", folder.id)])
        if strays:
            _logger.warning(
                "pos_menu_cleanup: %s menus were still under %s, moving them to "
                "%s so the folder can be removed",
                len(strays),
                xmlid,
                FALLBACK_PARENT_XMLID,
            )
            strays.write({"parent_id": fallback.id if fallback else False})

    env["ir.config_parameter"].sudo().set_param(SNAPSHOT_PARAM, "")
    _clear_menu_cache(env)
    _logger.info("pos_menu_cleanup: menus restored to their pre-install state")
    return True


# ----------------------------------------------------------------------
# orphans
# ----------------------------------------------------------------------

def fix_orphans(env):
    """Deal with the menus that have no XML ID.

    An orphan cannot be updated or removed by the module that declared it,
    which is how the Product Barcode duplicate below comes about. Nothing here
    deletes a record: menus are switched off, which restore() undoes.
    """
    data = _read_snapshot(env) or {
        "menus": {},
        "extra": {},
        "orphans": {},
        "relinked": [],
    }
    orphans = _orphan_ids_by_name(env)

    _fix_product_barcode(env, orphans, data)
    _fix_invoicing_root(env, orphans)
    _fix_query_deluxe_menus(env, orphans)

    _write_snapshot(env, data)
    _clear_menu_cache(env)


def _fix_product_barcode(env, orphans, data):
    """Give bi_multi_barcode_for_product its menu and action back.

    The module is installed and views/product.xml still declares both, but
    their ir_model_data rows were deleted - presumably so the menu could be
    moved to the POS root without the module snapping it back. The side effect
    is that the next upgrade of that module recreates both, leaving two Product
    Barcode menus, one of which nothing can manage.

    Restoring the two rows makes the existing records the ones the module owns
    again, so an upgrade updates them instead of creating a second set. Nothing
    visible changes today.
    """
    module = "bi_multi_barcode_for_product"
    candidates = orphans.get("Product Barcode", [])
    if len(candidates) != 1:
        _logger.info(
            "pos_menu_cleanup: expected exactly one orphan Product Barcode menu, "
            "found %s - skipping",
            len(candidates),
        )
        return

    menu = _menus(env).browse(candidates[0])

    # ir.ui.menu.action is a Reference field, so reading it gives a recordset,
    # not the "model,id" string stored in the column.
    action = menu.action
    if not action or action._name != "ir.actions.act_window":
        _logger.info(
            "pos_menu_cleanup: Product Barcode menu has no act_window - skipping"
        )
        return
    action_id = action.id
    if action.res_model != "product.barcode":
        _logger.info(
            "pos_menu_cleanup: Product Barcode action is not on product.barcode "
            "- skipping"
        )
        return

    imd = env["ir.model.data"].sudo()
    for model, name, res_id in (
        ("ir.actions.act_window", "import_barcode", action_id),
        ("ir.ui.menu", "bi_product_barocde", menu.id),
    ):
        if imd.search_count([("module", "=", module), ("name", "=", name)]):
            _logger.info(
                "pos_menu_cleanup: %s.%s already exists - skipping re-link",
                module,
                name,
            )
            continue
        imd.create(
            {
                "module": module,
                "name": name,
                "model": model,
                "res_id": res_id,
                "noupdate": False,
            }
        )
        data.setdefault("relinked", []).append([model, module, name])
        _logger.info("pos_menu_cleanup: re-linked %s.%s -> %s", module, name, res_id)


def _fix_invoicing_root(env, orphans):
    """Lift Invoicing back out of the hand-made 'invoicing' wrapper.

    A root menu with no action and no XML ID had been created above
    account.menu_finance, so every accounting path read
    'invoicing / Invoicing / ...'. Odoo's own definition of account.menu_finance
    has no parent, so putting it back is also what the next upgrade of account
    would do.
    """
    candidates = orphans.get("invoicing", [])
    if len(candidates) != 1:
        _logger.info(
            "pos_menu_cleanup: expected exactly one orphan 'invoicing' root, "
            "found %s - skipping",
            len(candidates),
        )
        return

    wrapper = _menus(env).browse(candidates[0])
    finance = env.ref("account.menu_finance", raise_if_not_found=False)
    if not finance or finance.parent_id != wrapper:
        _logger.info(
            "pos_menu_cleanup: account.menu_finance is not under the wrapper "
            "- skipping"
        )
        return

    finance.with_context(active_test=False).write({"parent_id": False})

    remaining = _menus(env).search_count([("parent_id", "=", wrapper.id)])
    if remaining:
        _logger.warning(
            "pos_menu_cleanup: 'invoicing' still has %s children, leaving it "
            "active so nothing is hidden",
            remaining,
        )
        return
    wrapper.write({"active": False})
    _logger.info("pos_menu_cleanup: Invoicing restored as a root menu")


def _fix_query_deluxe_menus(env, orphans):
    """Re-home two hand-made menus labelled with raw model names.

    'barcode.nomenclature' and 'barcode.rule' sit under Query Deluxe, which has
    nothing to do with barcodes, and both are labelled with the model name
    rather than anything a user would recognise.

    They are not treated the same way, because only one of them is a duplicate:

    * 'barcode.nomenclature' opens the same list as
      Inventory > Configuration > Products > Barcode Nomenclatures, so it is
      switched off - but only once that menu has been confirmed to exist and
      be active, so the screen never becomes unreachable.
    * 'barcode.rule' is the ONLY menu anywhere that opens the barcode rule
      list. Switching it off would take a working screen away, so it is
      renamed and moved next to Barcode Nomenclatures instead.
    """
    # --- the duplicate ---
    candidates = orphans.get("barcode.nomenclature", [])
    if len(candidates) != 1:
        _logger.info(
            "pos_menu_cleanup: expected exactly one orphan 'barcode.nomenclature', "
            "found %s - skipping",
            len(candidates),
        )
    else:
        stock_menu = env.ref(
            "stock.menu_wms_barcode_nomenclature_all", raise_if_not_found=False
        )
        if stock_menu and stock_menu.active:
            _menus(env).browse(candidates[0]).write({"active": False})
            _logger.info(
                "pos_menu_cleanup: switched off orphan 'barcode.nomenclature'; "
                "the screen stays reachable from Inventory > Configuration > "
                "Products > Barcode Nomenclatures"
            )
        else:
            _logger.warning(
                "pos_menu_cleanup: stock.menu_wms_barcode_nomenclature_all is "
                "missing or inactive, leaving the orphan alone so the barcode "
                "nomenclature list stays reachable"
            )

    # --- the one that is not a duplicate ---
    candidates = orphans.get("barcode.rule", [])
    if len(candidates) != 1:
        _logger.info(
            "pos_menu_cleanup: expected exactly one orphan 'barcode.rule', "
            "found %s - skipping",
            len(candidates),
        )
        return

    parent = env.ref("stock.menu_product_in_config_stock", raise_if_not_found=False)
    if not parent:
        _logger.warning(
            "pos_menu_cleanup: Inventory > Configuration > Products not found, "
            "leaving 'barcode.rule' where it is"
        )
        return

    _menus(env).browse(candidates[0]).write(
        {
            "name": "Barcode Rules",
            "parent_id": parent.id,
            # Barcode Nomenclatures sits at 50; this belongs directly after it.
            "sequence": 55,
        }
    )
    _logger.info(
        "pos_menu_cleanup: renamed 'barcode.rule' to 'Barcode Rules' and moved "
        "it under Inventory > Configuration > Products"
    )
