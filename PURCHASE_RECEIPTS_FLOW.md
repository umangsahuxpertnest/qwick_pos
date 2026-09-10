# Purchase Receipts — Flow Design (no code yet)

**Status:** built and verified on `david_1`. Not on `aveliquor` (live) yet.
**Author:** POS dev team · **Designed & built:** 2026-09-10

---

## 1. What was asked

> On the home page, under **Catalog & Inventory**, add a **Purchase Order Receipts**
> option, so the user understands the system flow. Inside it, give the option to
> receive *against* a purchase order, or to receive again / receive without one.
> Add as few fields as possible, keep the process simple, and do not disturb any
> existing process flow.

---

## 2. The problem today

Receiving stock works, but there is no single door into it. A store user has to
already know one of these two paths:

| What they want | Where it is today |
|---|---|
| Goods arrived for a PO I raised | Purchase → Purchase Orders → open the PO → *Receive Products* smart button |
| Goods arrived with no PO | Inventory → Operations → Receipts → New |
| The rest of a part-delivered PO arrived | Inventory → Operations → Receipts → find the backorder by number |

Three different doors, none of them named "receiving". The third one is the one
the store gets wrong most often — the remainder of a part-delivered order is a
**backorder** with a different reference (`WH/IN/00042-001`), so people create a
second manual receipt instead, which silently breaks the PO's received quantity
and the vendor bill match.

---

## 3. The proposed flow

### 3.1 Entry point — one new app card

The home page builds its cards from **root menus** (`menuService.getApps()` in
[main_menu.js](addons/main_menu/static/src/components/main_menu/main_menu.js#L86-L92)).
So the card is a new root menu — exactly how **Product Master** and **Reports**
were added.

```
Home  →  CATALOG & INVENTORY
         ┌───────────┐ ┌────────────────┐ ┌──────────┐ ┌──────────────────────┐
         │ Inventory │ │ Inventory Count│ │ Purchase │ │ ★ Purchase Receipts  │
         └───────────┘ └────────────────┘ └──────────┘ └──────────────────────┘
                                                        Receive goods against a
                                                        purchase order
```

Two mechanical details that decide whether the card lands in the right place:

1. The classifier in `APP_RULES` is **first match wins**, and rule #2 is
   `/order|sale/ → Sell`. An app whose name contains "Order" would land under
   **Sell**, not Catalog. A `/receipt|receiv/ → catalog` rule must be inserted
   **above** it. (Checked: no existing app on any of the three DBs matches that
   regex, so nothing is reclassified.)
2. Card name: **"Purchase Receipts"**, glyph `truck`, blurb *"Receive goods
   against a purchase order"*. Say the word if you want the full
   "Purchase Order Receipts" on the card — it only changes one string.

### 3.2 Screen 1 — Receiving landing

```
┌──────────────────────────────────────────────────────────────────────┐
│  Purchase Receipts                                                   │
│                                                                      │
│  How receiving works                                                 │
│   ① Purchase order confirmed  →  ② Goods arrive, you receive them    │
│   →  ③ Stock on hand and cost price update automatically             │
│                                                                      │
│  ┌────────────────────────────┐  ┌────────────────────────────────┐  │
│  │  Receive against a         │  │  Receive without a             │  │
│  │  Purchase Order            │  │  Purchase Order                │  │
│  │  Vendor delivered an order │  │  Walk-in / sample / correction │  │
│  │  you raised           [ 7 ]│  │                                │  │
│  └────────────────────────────┘  └────────────────────────────────┘  │
│                                                                      │
│  Open receipts                                            [ search ] │
│  WH/IN/00051   Southern Glazer's   Ready       12 lines   today      │
│  WH/IN/00042-001 Breakthru (backorder of 42)  Ready  3 lines  late   │
└──────────────────────────────────────────────────────────────────────┘
```

The three-step strip is the "understand the flow" part of the ask. It is static
text, dismissible, and remembered per browser.

### 3.3 Screen 2a — Receive against a Purchase Order

Clicking the left button opens a **PO picker**: confirmed purchase orders that
still have something to receive.

```
Purchase orders to receive                              [ ] Show fully received

P00073  Southern Glazer's   14 Sep   $4,210   Not Received        [ Receive ]
P00068  Breakthru Beverage  11 Sep   $1,980   Partially Received  [ Receive remaining ]
P00061  Empire Merchants    02 Sep   $   840   Not Received  ⚠ no open receipt
```

* **Not Received** → `[ Receive ]` opens the incoming transfer Odoo already
  created when the PO was confirmed.
* **Partially Received** → `[ Receive remaining ]` opens the **backorder**. This
  is the "receive again" case, and it needs no new concept: the PO simply stays
  in this list until it is fully received.
* **Fully received** POs are hidden behind the checkbox; opening one shows the
  completed receipt read-only.
* **⚠ no open receipt** (every transfer was cancelled) shows a link to the PO and
  **no Receive button** — see the safety rule in §5.

If a PO has exactly one open transfer, the button opens it directly. If it has
more than one (multi-warehouse, split delivery) the row expands into a short
list and the user picks.

### 3.4 Screen 2b — Receive without a Purchase Order

Opens a **new blank incoming transfer** with
`restricted_picking_type_code: 'incoming'` in the context — precisely what
*Inventory → Operations → Receipts → New* does today. Same screen, same rules.

### 3.5 Screen 3 — The receipt itself

**Nothing new is built here.** The user lands on the receipt screen that already
exists:

* on a DB with `receipt_master` installed → the Receipt Master page (scan-to-
  receive, *Receive all*, duplicate-line warning);
* otherwise → the standard `stock.picking` form.

Validate → if quantities are short, Odoo's own backorder dialog appears → the
remainder becomes a backorder → the PO reappears in the picker as *Partially
Received*. The loop closes on its own.

### 3.6 The whole flow in one picture

```
                        ┌─────────────────┐
     Home card  ───────►│   Receiving     │
                        │    landing      │
                        └────┬───────┬────┘
                             │       │
        against a PO ────────┘       └──────── no PO
             │                                   │
             ▼                                   ▼
     ┌───────────────┐                  ┌──────────────────┐
     │   PO picker   │                  │ New incoming     │
     │ pending/partial│                 │ transfer (blank) │
     └───────┬───────┘                  └────────┬─────────┘
             │ opens the transfer Odoo made      │
             ▼                                   ▼
     ┌──────────────────────────────────────────────────────┐
     │  Receipt screen (existing) — enter qty, Validate      │
     └───────────────┬──────────────────────┬───────────────┘
                     │ full                 │ short
                     ▼                      ▼
                 Done ✔               Backorder created
             stock + cost updated     PO shows "Partially
                                      Received" → receive again
```

---

## 4. Fields — none

**Zero new fields, zero new stored models.** Everything on the screens above
already exists in this database (verified on `aveliquor`):

| Screen element | Existing field / method |
|---|---|
| PO picker rows | `purchase.order.name`, `partner_id`, `date_order`, `amount_total` |
| Not / Partially / Fully received | `purchase.order.receipt_status` (already present, values `pending` / `partial` / `full`) |
| Which transfer to open | `purchase.order.picking_ids` + `stock.picking.state` |
| "receive again" marker | `stock.picking.backorder_id` |
| Open-receipts list | `stock.picking` where `picking_type_code = incoming` |
| Counter on the button | `search_count`, computed on demand |

Server side adds **read-only methods only** (a PO-picker query and a small
config dict). They store nothing, run no cron and write nothing — same shape as
`get_receipt_master_board()` and the Reports dashboard aggregates. They will be
scoped to `self.env.companies.ids` and guarded on `_is_internal()`.

---

## 5. The rule that protects every other flow

> **The new page never creates a transfer for a purchase order. It only opens
> the transfer Odoo already created.**

This single rule is what keeps everything downstream intact. A hand-made
`stock.picking` for a PO has no `purchase_line_id` on its moves, so it would:

* not count towards `qty_received` on the PO line,
* leave `receipt_status` stuck on *Not Received* forever,
* break the vendor-bill 3-way match (`invoice_status`),
* and skip the cost update in `cr_last_purchase_price`.

So for a PO the page is strictly a *router*. Creating a transfer is offered only
on the "no PO" path, where there is nothing to link to.

---

## 6. Impact check — what this touches, and what it cannot break

| Area | Effect |
|---|---|
| Purchase → Purchase Orders (incl. `purchase_master`) | **None.** Untouched; the PO picker only reads. |
| Inventory → Operations → Receipts | **None.** Stays exactly as today; the new app is an *additional* door, not a replacement. |
| `receipt_master` page and its `stock.picking.type._get_action` override | **None.** The new page calls actions directly and does not go through `_get_action`. |
| Backorder mechanism (`stock.backorder.confirmation`) | **None.** Untouched — it *is* the "receive again" mechanism. |
| `cr_last_purchase_price` cost push on `button_validate` | **None.** Validate is still the stock method, called the same way. |
| `purchase_no_rfq` (renamed draft/sent states) | **None.** The picker filters on `state in ('purchase','done')`, which that module does not alter. |
| Point of Sale | **None.** No POS asset, no `_assets_pos` entry → POS open time (`pos_fast_open`) unchanged. |
| `main_menu` home | One rule added to `APP_RULES`, above the `/order|sale/` rule. Additive; inert on any DB where the new module is not installed. |
| `pos_normal_user` role | **Action required:** the new root menu's xmlid must be added to `ALLOWED_ROOT_XMLIDS` in [ir_ui_menu.py](addons/pos_normal_user/models/ir_ui_menu.py#L4-L20), or store staff — the very people who receive stock — will not see the card. `main_menu.main_menu_root` stays in that list. |
| Navbar app list | One extra app appears for admins. Expected. |

---

## 7. Edge cases and how they behave

| Case | Behaviour |
|---|---|
| PO confirmed, receipt still *Waiting* | Listed; opening it works (Odoo allows receiving a waiting incoming transfer). |
| Vendor delivers more than ordered | Handled by the receipt screen exactly as today (over-receipt allowed, PO shows Fully Received). |
| Every transfer of a PO cancelled | Row shows ⚠ *no open receipt* and a link to the PO. No Receive button, no auto-creation. |
| PO fully received, goods come back | Not this page's job — return is done from the receipt (`stock.act_stock_return_picking`), unchanged. |
| Two warehouses on one PO | Row expands to a short list of the open transfers; user picks. |
| User has no Purchase access | Left button and the picker are hidden; the "no PO" path still works. |

---

## 8. Deliberately not included

Called out so nobody expects them:

* No approval or "receiving supervisor" step.
* No invoice / bill entry on this page (billing stays in Purchase).
* No price-change or shelf-tag step (that idea lives in
  `qwikpos_purchase_receive_redesign.html` and is a separate decision).
* No new report.
* No change to how POs are created.

---

## 9. Decisions taken

1. **Card wording** - "Purchase Receipts".
2. **Both paths kept.** Receiving against a PO is the primary action and carries
   the pending-order count; receiving without one is the secondary action next
   to it. Most receiving is PO-based, but goods do arrive without an order.
3. **Target database** - built on `david_1` for review first; `aveliquor` (live)
   is a separate, later step.

---

## 10. What was built

New module **`addons/purchase_receipts`** - root menu + one client action
(`purchase_receipts.receiving`) holding both screens. Read-only server methods
only (`get_receiving_config`, `get_receiving_overview`, `get_purchase_orders`)
on an `AbstractModel`; **no field added to any model**.

Three small edits outside it:

| File | Change | Why |
|---|---|---|
| [main_menu.js](addons/main_menu/static/src/components/main_menu/main_menu.js#L41-L44) | one `APP_RULES` entry, above the `/order\|sale/` rule | otherwise an app with "Order" in its name lands under **Sell** |
| [main_menu.xml](addons/main_menu/static/src/components/main_menu/main_menu.xml) | one new `inbox` glyph | truck / box / clipboard are already taken by neighbouring cards |
| [ir_ui_menu.py](addons/pos_normal_user/models/ir_ui_menu.py#L12-L17) | new root xmlid whitelisted | the role would not see the card otherwise |
| [receipt_master.js](addons/receipt_master/static/src/receipt_master/receipt_master.js) | reads a `receipt_master_new` context flag | so "Receive without a PO" opens a blank receipt directly instead of the board |

Verified in a real browser on `david_1`, zero console errors:

* the card appears under **Catalog & Inventory** with the right blurb;
* the landing screen, both buttons and the in-progress list render;
* **Receive** opens the transfer Odoo created for that order;
* a part-delivered order shows **Partially Received** and **Receive remaining**
  opens the *backorder*, not the finished transfer;
* **Receive without a Purchase Order** opens a blank incoming transfer;
* an order whose transfers were **all cancelled** shows *No open receipt* and
  **no Receive button**, only a link to the order;
* an order **split across two open transfers** shows a "2 transfers" tag and
  expands into a *Which transfer arrived?* chooser that opens the one picked;
* *Inventory > Operations > Receipts* still opens the receipt board - unchanged.

Test data left on `david_1` for the review: order **P00013** from
*PRX Test Vendor* for *PRX Test Bottle*, 10 ordered / 4 received, so the
"Partially Received -> Receive remaining" path has something to show. Say the
word and it goes.

---

## 11. Still to do for live

* Review on `david_1`.
* Then install on `aveliquor` and upgrade `main_menu` / `pos_normal_user` there.
  Note that `receipt_master` and `purchase_master` are **not** installed on
  `aveliquor`, so screen 3 there is the standard Odoo receipt form until that
  is decided separately.
