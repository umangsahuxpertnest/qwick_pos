# POS Menu Cleanup

Removes the menus that appeared twice, and groups the eleven entries that had
piled up under **Point of Sale → Reporting** into one folder.

Nothing is deleted and no vendor module is edited.

## What it changes

### 1. Point of Sale → Reporting

Eleven entries from five modules, including two folders that both meant
"POS reports", become four:

```
Point of Sale → Reporting
├─ Orders                         (stock Odoo, untouched)
├─ Sales Details                  (stock Odoo, untouched)
├─ Session Report                 (stock Odoo, untouched)
└─ POS Reports
    ├─ Sales
    │   ├─ Daily Sales                    advanced_pos_reports
    │   ├─ Daily Sales (Detailed)         pos_report_generator
    │   ├─ Hourly Sales                   pos_report_generator
    │   ├─ Monthly & Weekly Movement      pos_report_generator
    │   ├─ Top Selling                    advanced_pos_reports
    │   └─ Sale Profit                    pos_report_generator
    ├─ Sessions
    │   ├─ Ongoing Sessions               advanced_pos_reports
    │   ├─ Posted Sessions                bi_pos_closed_session_reports
    │   ├─ Daily Activity                 pos_report_generator
    │   └─ Session Report by Email        bi_pos_closed_session_reports
    ├─ Voids
    │   ├─ Void Items                     cr_pos_packging_price
    │   └─ Void Sales                     cr_pos_packging_price
    └─ Finance & Stock
        ├─ Journal Report                 pos_report_generator
        ├─ Monthly Tax                    pos_report_generator
        ├─ Vendor Purchase                pos_report_generator
        └─ Inventory                      pos_report_generator
```

Two modules ship a daily sales screen. **Daily Sales** is the
`advanced_pos_reports` wizard - two date fields and a Print button, which is
the one a cashier can use without training, so it keeps the plain name. The
`pos_report_generator` screen has six filters and six grouping modes; it is
kept and renamed **Daily Sales (Detailed)** rather than hidden, so nothing is
taken away from whoever uses it.

`pos_report_generator` declares its whole menu block twice in
`views/pos_report_menus.xml` (lines 73-101 repeat lines 4-43). That is where
the two folders came from, and it is also why a menu named "PoS Report" was
never created: the id `pos_report_sub_menu` is declared twice, and the second
declaration, "Journel Report", overwrote the first. That menu is renamed
**Journal Report** here.

### 2. Menus switched off as exact duplicates

| Menu | Why | Still reachable at |
|---|---|---|
| `l4l_top_report.l4l_top_report_analysis_sales_menu` | Same name, parent, sequence and action as stock Odoo's, with no group on either | Sales → Reporting → Sales |
| `pos_report_generator.pos_report_menu` | The second "PoS Report" folder, now empty | n/a - it never had an action |

### 3. Menus with no XML ID

Four menus had no `ir_model_data` row, so no module could manage them.

| Menu | Action taken |
|---|---|
| `Point of Sale → Product Barcode` | XML IDs restored to `bi_multi_barcode_for_product`. The module is installed and still declares this menu, so the next upgrade of it would otherwise have created a **second** Product Barcode menu. Nothing visible changes today. |
| root `invoicing` | A hand-made wrapper above Odoo's real Invoicing app, making every path read `invoicing / Invoicing / ...`. `account.menu_finance` is put back as a root menu and the wrapper is switched off. |
| `Query Deluxe → barcode.nomenclature` | Switched off - it opens the same list as Inventory → Configuration → Products → Barcode Nomenclatures. Only after confirming that menu exists and is active. |
| `Query Deluxe → barcode.rule` | **Not** switched off: it is the only menu anywhere that opens the barcode rule list. Renamed **Barcode Rules** and moved next to Barcode Nomenclatures. |

## What it does not change

No action, report, view, model or access rule is touched. Only `name`,
`parent_id`, `sequence` and `active` on existing menu records.

Verified on a copy of the live database by walking every active menu and
collecting the models and client-action tags they reach:

```
reachable screens before : 281
reachable screens after  : 281
screens lost             : none
```

The one action that stops being reachable is the hand-made
`barcode.nomenclature` list; the model behind it is still reachable from
Inventory, which is why the count is unchanged.

## Installing

```bash
docker exec docker_pos_new_live-web-1 odoo -d aveliquor \
    -i pos_menu_cleanup --stop-after-init --no-http \
    --db_host=db --db_port=5432 --db_user=odoo --db_password=odoo
docker compose restart web
```

The restart matters: a long-running Odoo process does not reliably pick up a
module added after it started. Users then need a hard refresh, because the
menu tree is cached per browser session.

This module deliberately does **not** inherit `ir.ui.menu`. A module that does
leaves the running server with two versions of `load_menus` in its ormcache
keys, and every user gets an empty menu until the service is restarted.

## Reverting

Uninstalling restores every menu to how it was. `pre_init_hook` snapshots the
name, parent, sequence and active flag of all 18 vendor menus it rewrites,
plus `account.menu_finance` and every orphan, into the system parameter
`pos_menu_cleanup.snapshot`. `uninstall_hook` writes them back, removes the
two `ir_model_data` rows it forged, and empties its own folders first -
`ir.ui.menu.parent_id` is `ondelete="restrict"`, so leaving menus under them
would make the uninstall fail on a foreign key.

Tested on a copy of the live database: install then uninstall returns all 586
menu rows byte-identical to the original.

## Vendor upgrades

Odoo treats an existing menu's name, parent, sequence and active flag as
customisation and does not rewrite them when the declaring module is upgraded.
Tested with `-u advanced_pos_reports` and `-u pos_report_generator`: the
cleanup stayed fully in place.

If that ever changes, `-u pos_menu_cleanup` re-applies everything in one step.
That is the reason this is a module rather than a set of edits spread across
five vendor addons.

## Left alone deliberately

* **Point of Sale → Orders → Sessions** exists twice, from
  `point_of_sale.menu_pos_session_all` (POS Manager) and
  `pos_normal_user.menu_pos_session_normal_user` (Normal User). They are gated
  to different groups and no active user holds both, so nobody sees it
  doubled. This is the ordinary way to re-expose a manager menu to another
  role.
* **Settings → odooAi → Scheduled Actions / System Parameters** duplicate the
  Technical menu, deliberately, and only administrators see either path.
* **Top Report** appears under both Purchase → Reporting and Sales → Reporting
  from one action - one report linked from two apps on purpose.
* Roughly 26 stock Odoo repeats (Attributes ×5, Product Categories ×5,
  Payment Providers ×3, Units of Measure ×3 and so on) are cross-app links
  Odoo ships that way.

## Testing against a copy first

```bash
PGPASSWORD=odoo createdb -h 127.0.0.1 -p 5442 -U odoo -T aveliquor aveliquor_menutest
docker exec docker_pos_new_live-web-1 odoo -d aveliquor_menutest \
    -i pos_menu_cleanup --stop-after-init --no-http \
    --db_host=db --db_port=5432 --db_user=odoo --db_password=odoo
```

Drop the copy as soon as you are done. This container has no `db_name` or
`dbfilter` set, so it runs scheduled actions against **every** database it can
see, including a leftover test copy:

```bash
PGPASSWORD=odoo psql -h 127.0.0.1 -p 5442 -U odoo -d postgres \
    -c "DROP DATABASE aveliquor_menutest;"
```
