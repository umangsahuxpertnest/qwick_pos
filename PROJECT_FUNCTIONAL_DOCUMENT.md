# Liquor Store POS — Functional & Feature Document

**System:** Odoo 18.0 Point of Sale, customized for retail liquor (wine, beer & spirits)
**Database:** `aveliquor`
**Deployment:** Docker (`odoo:18.0` web + `postgres:16`), web on host port `8070` → container `8071`
**Custom add-ons path:** `/mnt/extra-addons` (mapped from `./addons`)

---

## 1. Purpose & Business Context

This is a customized Point-of-Sale platform built on Odoo 18 Community for a liquor
retail business. Beyond standard retail checkout, the system is tailored to the
specific compliance, payment, and inventory needs of an alcohol retailer:

- **Age / ID compliance** at the point of sale for age-restricted products.
- **Card payment terminal integration** (Valor Paytech, PAX) with credit/debit/EBT/gift support.
- **Case & pack pricing** for liquor sold both by the unit and by the case.
- **Manager authorization** (PIN/barcode) gating sensitive cashier actions.
- **Customer credit / on-account & reservation** workflows for wholesale and regular buyers.
- **Cash drawer & receipt printing** through hardware-light agents (Omni Print / printer pulse).
- **Rich reporting & dashboards** for sales, sessions, inventory movement, and cash control.

The platform is assembled from ~90 add-on modules: a mix of standard Odoo POS,
third-party commercial apps, and store-specific custom modules (notably the `cr_*`,
`pos_*`, `xp_*`, and `sdpl_*` families).

---

## 2. Functional Areas Overview

| # | Functional Area | Primary Modules |
|---|-----------------|-----------------|
| 1 | Checkout & Order Processing | core POS, `cr_pos_in_house_order`, `pos_delete_orderline`, `cr_pos_search_product_custom` |
| 2 | Age / Compliance Verification | `sdpl_customer_age_calculate`, `partner_birthdate_age`, `pos_hr_manager_validation_mac5` |
| 3 | Card Payments & Terminals | `pos_valor_paytech`, `pos_pax`, `bi_pos_bank_charges`, `card_taxes` |
| 4 | Cash Management | `pos_cash_in_out_odoo`, `em_pos_open_cash_drawer`, `omni_print_pos` |
| 5 | Pricing — Case/Pack & Pricelists | `cr_pos_packging_price`, `cr_pos_product_package`, `rrm_custom_product_pricelist`, `product_discount_limit` |
| 6 | Bundles & Combos | `product_bundle_all`, `bi_all_in_one_advance_product_bundle` |
| 7 | Credit / Reservation / On-Account | `pos_on_account`, `xp_pos_order_reservation`, `product_reserve_unreserve_pos`, `cr_pos_ewallet_custom` |
| 8 | Order & Session Management | `cr_pos_order_management`, `pos_session_customization`, `cr_pos_reprint_receipt` |
| 9 | Barcode & Product Search | `bi_multi_barcode_for_pos`, `bi_multi_barcode_for_product`, `cr_product_barcode_scanner`, `cr_restock_barcode` |
| 10 | Receipts & Printing | `custom_receipts_for_pos`, `pos_receipt_custom_jg`, `omni_print`, `cst_pos_hide_odoo_branding` |
| 11 | Reporting & Analytics | `advanced_pos_reports`, `pos_report_generator`, `pos_analysis_report`, `bi_pos_closed_session_reports`, `pos_base_kanak`, `sh_fsn_report`, `l4l_top_report`, `izi_dashboard`, `llm_reports` |
| 12 | Purchasing & Costing | `cr_last_purchase_price`, `stock_last_purchase_price`, `pw_purchase_price_history`, `pw_sale_price_update_history`, `cr_po_quick_copy`, `purchase_no_rfq`, `pw_vendor_product_list` |
| 13 | Inventory Control | `setu_inventory_count_management`, `product_stock_details`, `sh_pos_categories_merge` |
| 14 | Administration, Backup & Audit | `auto_database_backup`, `xpertnest_db_backup_s3`, `user_audit`, `login_user_detail`, `app_odoo_customize` |
| 15 | UX / Performance / Branding | `pos_fast_loading`, `bi_pos_theme`, `pos_numpad_show_hide`, `bi_pos_keyboard_shortcut_access`, `web_favicon`, `bm_pwa_icon` |

---

## 3. Feature Detail by Area

### 3.1 Checkout & Order Processing

- **Standard retail checkout** — scan/select products, adjust quantity, apply discount,
  take payment across one or more tender types, print receipt.
- **In-House Orders** (`cr_pos_in_house_order`): an "In House" control button captures a
  free-text comment, **zeroes all line prices**, and saves the order into a dedicated
  `in_house` state (draft → paid → in_house). Used for on-premise / complimentary
  holds. Includes a resync recovery path via `sessionStorage` if the order fails to push.
- **Order line removal** (`pos_delete_orderline`): remove an individual line with an `X`
  button, or clear the whole cart in one click.
- **Custom product search** (`cr_pos_search_product_custom`) and **category filter**
  (`pos_product_catgory_filter`) for faster product location at the till.
- **Numpad show/hide** (`pos_numpad_show_hide`) and **keyboard shortcuts**
  (`bi_pos_keyboard_shortcut_access`, `odoo_pos_keyboard_shortcut`) for fast operation.

### 3.2 Age / Compliance Verification

- **Customer date-of-birth & age** (`partner_birthdate_age`, `sdpl_customer_age_calculate`):
  `dob` and driver-license fields are captured on the customer; age is computed
  automatically.
- **Age-restricted products**: products carry an age-restriction flag and a minimum
  customer age. At checkout, the system checks every line; if any product requires an
  age the selected customer does not meet, payment is blocked.
- **Manager override**: an age violation triggers a **manager PIN/barcode prompt**
  (via `pos_hr_manager_validation_mac5`), allowing an authorized manager to approve the
  sale. This provides the ID-check enforcement and override audit trail expected of a
  liquor retailer.

### 3.3 Card Payments & Terminals

- **Valor Paytech integration** (`pos_valor_paytech`): native integration with Valor
  Connect terminals supporting **credit, debit, EBT (food/cash), and gift card** tenders.
  - Auto-maps transaction mode/code by payment method and direction (sale vs. refund).
  - Polls the terminal (~2s) for transaction status; handles approved / declined /
    partial / timeout / error states with operator dialogs.
  - Auto-reverses partial approvals or offers split-tender per configuration.
  - Captures approval code, RRN, masked card number, and cardholder name on the
    payment record for reconciliation; supports tip and signature capture; supports
    void/refund.
  - **Note:** device status is queried via a GET to a separate host with header auth;
    publish/status/cancel are POSTs to the Valor secure-link endpoint.
- **PAX terminal integration** (`pos_pax`): alternative payment terminal driver.
- **Bank / card processing charges** (`bi_pos_bank_charges`): a payment method can carry
  a percentage charge; when used, a charge product line is added and totals
  (`get_total_due`, `get_change`, `get_total_without_tax`) are adjusted to surface the fee.
- **Card-specific taxes/surcharges** (`card_taxes`): apply card-brand-specific tax or
  surcharge rules at payment.

### 3.4 Cash Management

- **Cash In / Cash Out** (`pos_cash_in_out_odoo`): record cash added to or removed from
  the drawer mid-session. Creates `pos.cash.in.out` records and matching bank-statement
  lines tied to session and cashier. Supports a **cash threshold** that prompts a
  cash-out (drop) when the drawer exceeds a limit, plus a configurable withdrawal amount.
- **Open cash drawer** (`em_pos_open_cash_drawer`): a product-screen button opens the
  drawer. The drawer is pulsed by printing a minimal "no-sale" slip through the receipt
  printer (no separate hardware proxy required).
  - **Operational note:** the real drawer/print path in this deployment routes to the
    QwikPOS / Omni Print desktop agent on `localhost:8080` (paperless open), not the
    legacy `:32276` port.
- **Session reconciliation reports** with per-cashier or all-cashier breakdown and
  optional statement PDF printing.

### 3.5 Pricing — Case/Pack & Pricelists

- **Case & pack pricing** (`cr_pos_packging_price`, `cr_pos_product_package`,
  `card_taxes`): order lines carry a packaging reference and a **packing type
  (Case / Pack)**. Packaging records hold their own price, so a cashier can switch a
  line between unit price and case price — essential for selling beer/wine/spirits both
  singly and by the case.
- **Custom pricelist engine** (`rrm_custom_product_pricelist`): per-product price
  calculation by **fixed price, percentage discount, or formula** (base on
  list/cost/another pricelist, plus extra fee, surcharge, and min/max margin
  constraints with rounding). A dedicated window in the product form shows resulting
  prices per pricelist.
- **Discount limits** (`product_discount_limit`): a maximum discount % can be set on a
  product or product category and is enforced so cashiers cannot exceed it.

### 3.6 Bundles & Combos

- **Product bundles / packs** (`product_bundle_all`, `bi_all_in_one_advance_product_bundle`):
  sell several products as one packaged item across Sales / POS / Website / Purchase.
  - Bundle availability is computed as the minimum of component availability divided by
    per-component quantity (or an explicit bundle quantity), so stock reflects what can
    actually be assembled.
  - On confirmation bundles expand to component stock moves/procurement; on invoicing
    they can break out to component lines.

### 3.7 Credit / Reservation / On-Account

- **On-Account orders** (`pos_on_account`): from the payment screen, create a
  `sale.order` for a customer buying on credit (no immediate cash). Validations block
  empty carts, non-positive totals, and missing customer. One draft SO per customer is
  maintained, giving wholesale/credit customers a full sales-order trail.
- **Order reservation / layaway** (`xp_pos_order_reservation`,
  `product_reserve_unreserve_pos`): mark an order reserved without finalizing payment;
  stock moves reserve inventory (stock → virtual location) and reservation detail
  records track it. Reservations are released on payment or cancellation. A "Reserve
  Order" button is added to the product screen.
- **eWallet redemption** (`cr_pos_ewallet_custom`): allows loyalty/eWallet discount
  rewards to be applied on **zero-total orders** for eWallet-type programs (so a purchase
  can be fully funded by loyalty balance), while keeping the zero-total rule restricted
  to that program type.

### 3.8 Order & Session Management

- **Active/Inactive orders** (`cr_pos_order_management`): an "Inactive Order" toggle
  archives orders out of the default list for non-admin users without deleting them, and
  warns when a non-cash payment is present. Each order also gets a unique
  `ORDER-XXXXXXXX` number.
- **Session customization** (`pos_session_customization`): supports **reusable draft
  orders** that are restored into a new session, and reuses existing incomplete pickings
  instead of creating duplicates. Allows changing session status (ongoing ↔ on-hold,
  close → draft).
- **Reprint receipt** (`cr_pos_reprint_receipt`): a dedicated button reprints a duplicate
  of any prior receipt without re-ringing the order.

### 3.9 Barcode & Product Search

- **Multiple barcodes per product** (`bi_multi_barcode_for_product`,
  `bi_multi_barcode_for_pos`): a product can have many barcodes; any of them resolves the
  product at the POS and in the backend, with duplicate-barcode warnings.
- **Barcode scanner / restock** utilities (`cr_product_barcode_scanner`,
  `cr_restock_barcode`) for scanning workflows and restocking.

### 3.10 Receipts & Printing

- **Custom receipt design** (`custom_receipts_for_pos`, `pos_receipt_custom_jg`): select a
  customized receipt template per POS for store-branded layouts.
- **Omni Print** (`omni_print`, `omni_print_pos`): direct, one-click printing of receipts
  and invoices through the Omni Print agent (cloud/desktop print routing), with optional
  cash-drawer command. Auto-disabled when a PosBox/other device is configured. The base
  controller tags report downloads with `X-Report-Name`/`-Title`/`-Docnames` headers for
  routing.
- **White-label** (`cst_pos_hide_odoo_branding`): removes "Powered by Odoo" and other
  Odoo branding from the POS screen and receipts.

### 3.11 Reporting & Analytics

- **Advanced POS reports** (`advanced_pos_reports`): top products / categories /
  customers, and ongoing-session reports under the Reporting menu.
- **All-in-one report generator** (`pos_report_generator`): dynamic reports by orders,
  order details, products, categories, salespersons, and payments.
- **Session reports** (`pos_analysis_report`, `bi_pos_closed_session_reports`,
  `pos_base_kanak`): per-session and Z-report style closed-session reporting (item sales,
  hourly sales, void report, receipt info).
- **Daily Sales button** (`pos_daily_sales_report_button`): reuses the native Sale
  Details report as a one-click button on the product screen.
  - **Operational note:** the Daily-Sale "Connection Lost" issue is resolved by setting
    the report URL to the internal container port `8071`.
- **Inventory movement** (`sh_fsn_report`): Fast / Slow / Non-moving inventory
  classification.
- **Top sale/purchase** (`l4l_top_report`): top products, customers, suppliers by qty/value.
- **Dashboards & natural-language queries** (`izi_dashboard`, `izi_data`, `llm_reports`):
  AI-assisted analytic dashboards and multilingual natural-language reporting.

### 3.12 Purchasing & Costing

- **Last Purchase Price costing** (`cr_last_purchase_price`, `stock_last_purchase_price`):
  a costing method where product cost follows the most recent purchase order.
- **Price history** (`pw_purchase_price_history`, `pw_sale_price_update_history`): track
  product cost history and sale-price change history.
- **Purchasing helpers** (`cr_po_quick_copy` duplicate PO button, `purchase_no_rfq` skip
  the RFQ step, `pw_vendor_product_list` vendor-wise product list).

### 3.13 Inventory Control

- **Multi-user stock count** (`setu_inventory_count_management`): physical inventory
  counts/stock-takes with sessions, barcode scanning, approvals, and discrepancy/
  adjustment reporting.
- **Product stock details** (`product_stock_details`): list/print available, forecasted,
  incoming, and outgoing quantity by location.
- **Category management** (`sh_pos_categories_merge`): map/sync internal product
  categories to POS categories.

### 3.14 Administration, Backup & Audit

- **Automated backups** (`auto_database_backup`, `xpertnest_db_backup_s3`): scheduled DB
  backups to local/remote/cloud targets (Google Drive, Dropbox, OneDrive, Nextcloud,
  Amazon S3).
- **Audit & login tracking** (`user_audit`, `login_user_detail`): record create/write/read
  activity and capture login username, date, and IP.
- **OEM / customization** (`app_odoo_customize`, `app_common`): white-label branding and
  a suite of Odoo tweaks.
- **Direct POS login** (`pos_login_odoo`): send a user straight to the POS screen after
  login, bypassing the backend.

### 3.15 Manager Authorization (cross-cutting)

`pos_hr_manager_validation_mac5` gates sensitive operations behind a **manager PIN or
barcode** (SHA1-hashed). Configurable per action, it can require approval for:

- Closing the POS session
- Taking payment (and the age-restriction override described in §3.2)
- Cash in / cash out and opening the cash drawer
- Price changes, discount application, and quantity decreases
- Order deletion and order-line/void deletion
- Refunds, and pricelist / fiscal-position changes

Employees listed as managers on the POS config bypass validation for their own actions.

---

## 4. Technical / Deployment Notes

- **Stack:** Odoo 18.0 (web) + PostgreSQL 16, orchestrated by `docker-compose.yml`.
  Extra Python deps installed at container start: `pandas`, `easygui`, `sqlparse`,
  `docker`.
- **Networking:** host `8070` → container `8071` (xmlrpc/web). Internal report/print
  callbacks must target the internal port `8071`.
- **Config:** `config/odoo.conf` sets the addons path, admin password, and DB credentials.
- **Module operations:** install/upgrade modules against DB `aveliquor`; the deployment
  uses a tar-pipe workaround because `docker exec` can be unreliable here.
- **Payment terminal hosts:** Valor device-status is a GET on a separate host with header
  auth; publish/status/cancel are POSTs to the Valor secure-link endpoint (`:4430`).
- **Printing/drawer agent:** receipts and the cash-drawer open route to the QwikPOS /
  Omni Print desktop agent at `localhost:8080`.

---

## 5. Summary of Liquor-Retail-Specific Capabilities

1. **Compliance:** automatic age/ID gating on age-restricted products with manager override.
2. **Payments:** Valor Paytech & PAX terminals with credit/debit/EBT/gift, tips, void,
   refund, and card-processing-fee handling.
3. **Pricing:** unit vs. case/pack pricing, formula-based pricelists, and enforced
   discount ceilings.
4. **Customer credit:** on-account sale orders, reservations/layaway with stock holds,
   and eWallet-funded zero-total checkouts.
5. **Cash control:** cash in/out with threshold-driven drops, drawer pulse via printer/
   agent, and full session reconciliation reporting.
6. **Operational control:** manager-authorized sensitive actions, active/inactive order
   archiving, reusable sessions, and receipt reprinting.
7. **Insight:** layered reporting (sessions, Z-reports, FSN, top sellers) plus AI
   dashboards and natural-language queries.
8. **Resilience:** automated multi-target backups and full user-activity/login auditing.

---

*Document generated from add-on manifests and source-code inspection of the
`/addons` tree. Module names in parentheses are the directories under `addons/`.*
