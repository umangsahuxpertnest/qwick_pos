/** @odoo-module */

// ---------------------------------------------------------------------------
// The control-button catalog.
//
// Every tile on the POS pad has a STABLE id that is decided from the template
// source -- the `t-on-click` expression a module wrote -- and never from the
// caption the cashier sees. That distinction is the whole point: the caption is
// configuration (a register may call Refund "Return Item"), so anything keyed on
// it stops matching the moment someone edits it. The handler expression is code,
// it is fixed at build time, and it is what actually identifies the button.
//
// Three things live here:
//
//   SIGNATURES  handler expression  -> stable id.   Extend this when a module
//               adds a button; nothing else needs to change.
//   CATALOG     stable id -> presentation defaults (label, icon, colour, group,
//               fallback order, and whether it belongs on the main pad).
//   GROUPS      the sections the More sheet is organised into, in order.
//
// The CATALOG is only the FALLBACK. pos.button.mapping overrides any of it per
// register; a button with no row at all still renders, in a sensible place,
// with a sensible colour -- which is what makes a fresh database usable before
// anyone has opened UI Button Settings.
// ---------------------------------------------------------------------------

import { _t } from "@web/core/l10n/translation";

// The More sheet is grouped so twenty-odd secondary actions stay findable.
// Order here is the order the sections appear in.
export const QP_GROUPS = [
    { key: "order", label: _t("Order") },
    { key: "products", label: _t("Products") },
    { key: "pricing", label: _t("Pricing & Tax") },
    { key: "payment", label: _t("Payment") },
    { key: "loyalty", label: _t("Loyalty") },
    { key: "cash", label: _t("Cash") },
    { key: "reports", label: _t("Receipts & Reports") },
    { key: "compliance", label: _t("Compliance") },
    { key: "system", label: _t("System") },
    { key: "other", label: _t("Other") },
];

export const QP_GROUP_INDEX = Object.fromEntries(QP_GROUPS.map((g, i) => [g.key, i]));

// --- handler expression -> stable id ----------------------------------------
//
// Keys are the `t-on-click` value with runs of whitespace collapsed, exactly as
// the module wrote it. Two entries that look interchangeable are not: core
// restaurant's Split is `() => pos.showScreen('SplitBillScreen')` while
// cr_pos_packging_price's EBT tile is `() => this.pos.showScreen(...)`. They are
// different buttons and the `this.` is the only thing telling them apart, so
// the table matches the raw text rather than trying to be clever.
export const QP_BUTTON_SIGNATURES = {
    // point_of_sale
    "() => this.clickPricelist()": "pricelist",
    "() => this.clickRefund()": "refund",
    "() => this.clickFiscalPosition()": "tax",
    "() => this.pos.onDeleteOrder(this.pos.get_order())": "void-sales",
    "() => this.pos.clickSaveOrder()": "save-order",
    // pos_discount
    "() => this.clickDiscount()": "discount",
    // pos_sale
    "() => this.onClickQuotation()": "quotation-order",
    // pos_loyalty
    onClickWallet: "ewallet",
    "() => this.clickPromoCode()": "enter-code",
    "() => this.clickRewards()": "reward",
    "() => this.pos.resetPrograms()": "reset-programs",
    // pos_restaurant
    "() => pos.showScreen('SplitBillScreen')": "split-bill",
    "() => this.clickTransferOrder()": "transfer-order",
    "() => this.editFloatingOrderName(this.pos.get_order())": "edit-order-name",
    clickPrintBill: "print-bill",
    clickTableGuests: "table-guests",
    clickTakeAway: "takeaway",
    // cr_pos_packging_price
    crRemoveOrderLine: "void-item",
    "() => this.pos.showScreen('SplitBillScreen')": "split-new",
    // cr_pos_reprint_receipt
    "() => this.clickReprintReceipt()": "reprint-receipt",
    // pos_valor_paytech
    "() => this.clickValorTerminal()": "valor-terminal",
    // pos_daily_sales_report_button
    "() => this.clickDailySalesReport()": "daily-sales-report",
    // bi_pos_closed_session_reports
    "() => this.clickPostedSessionReport()": "shift-report",
    "() => this.pos.cashMove()": "cash-in-out",
    // sdpl_customer_age_calculate
    display_at_case: "at-case",
    display_cal_age: "check-age",
    // product_reserve_unreserve_pos
    onclick_product_reserve_button: "reserve-product",
    onclick_product_unreserved_button: "unreserve-product",
    // xp_pos_order_reservation
    reserveOrder: "reserve-order",
    reloadthepage: "refresh",
    // bi_pos_theme
    "() => this.onClickProductList()": "product-list",
    "() => this.onClickQwikProductList()": "qwik-item",
    // cr_pos_in_house_order
    "() => this.onClickPopupSingleField()": "in-house",
    // pos_delete_orderline
    "() => this.onClearLines()": "clear-all",
    // bi_pos_keyboard_shortcut_access
    ShowShortCutButton: "short-key",
    // pos_cash_in_out_odoo
    openCashInPopUp: "cash-in",
    "()=>this.openCashOutPopUp()": "cash-out",
    "()=>this.openPrintStatementPopup()": "cash-statement",
    // pos_on_account
    "() => this.onAccountClick()": "on-account",
    // advanced_pos_reports
    onClickOrderSummary: "order-summary",
};

// --- stable id -> presentation defaults -------------------------------------
//
// `primary: true` is the shortlist that renders on the main pad out of the box.
// Six actions, chosen for a counter that scans barcodes all day: prove the
// customer's age, add something that will not scan, find something by name,
// reprint the last receipt, drop a line, drop the sale. Everything else is one
// tap away in More, and any of it can be promoted per register from
// UI Button Settings.
export const QP_BUTTON_CATALOG = {
    // ---- the main pad -------------------------------------------------
    "check-age": { label: _t("Check Age"), icon: "fa fa-id-card", color: "#B26A00", group: "compliance", sequence: 10, primary: true },
    "qwik-item": { label: _t("Qwik Item"), icon: "fa fa-bolt", color: "#0B69C7", group: "products", sequence: 20, primary: true },
    "product-list": { label: _t("Product List"), icon: "fa fa-list", color: "#4A5259", group: "products", sequence: 30, primary: true },
    "reprint-receipt": { label: _t("Reprint Receipt"), icon: "fa fa-print", color: "#4A5259", group: "reports", sequence: 40, primary: true },
    "void-item": { label: _t("Void Item"), icon: "fa fa-eraser", color: "#C42B3A", group: "order", sequence: 50, primary: true },
    "void-sales": { label: _t("Void Sales"), icon: "fa fa-trash", color: "#C42B3A", group: "order", sequence: 60, primary: true },

    // ---- More: order --------------------------------------------------
    discount: { label: _t("Discount"), icon: "fa fa-tag", color: "#0F7C8C", group: "order", sequence: 200 },
    refund: { label: _t("Refund"), icon: "fa fa-undo", color: "#C42B3A", group: "order", sequence: 210 },
    "clear-all": { label: _t("Clear All"), icon: "fa fa-eraser", color: "#C42B3A", group: "order", sequence: 220 },
    "reserve-order": { label: _t("Reserve Order"), icon: "fa fa-bookmark", color: "#0B69C7", group: "order", sequence: 230 },
    "quotation-order": { label: _t("Quotation/Order"), icon: "fa fa-link", color: "#0B69C7", group: "order", sequence: 240 },
    "in-house": { label: _t("In House"), icon: "fa fa-pencil-square", color: "#0F7C8C", group: "order", sequence: 250 },
    "split-bill": { label: _t("Split"), icon: "fa fa-files-o", color: "#4A5259", group: "order", sequence: 260 },
    "transfer-order": { label: _t("Transfer / Merge"), icon: "oi oi-arrow-right", color: "#4A5259", group: "order", sequence: 261 },
    "edit-order-name": { label: _t("Edit Order Name"), icon: "fa fa-pencil-square-o", color: "#4A5259", group: "order", sequence: 262 },
    "print-bill": { label: _t("Bill"), icon: "fa fa-print", color: "#4A5259", group: "order", sequence: 263 },
    "table-guests": { label: _t("Guests"), icon: "fa fa-users", color: "#4A5259", group: "order", sequence: 264 },
    takeaway: { label: _t("Takeaway"), icon: "fa fa-car", color: "#4A5259", group: "order", sequence: 265 },
    "order-summary": { label: _t("Order Summary"), icon: "fa fa-shopping-cart", color: "#4A5259", group: "order", sequence: 266 },

    // ---- More: products -----------------------------------------------
    "at-case": { label: _t("At Case"), icon: "fa fa-money", color: "#0F7C8C", group: "products", sequence: 300 },
    "reserve-product": { label: _t("Reserve Product"), icon: "fa fa-bookmark-o", color: "#0B69C7", group: "products", sequence: 310 },
    "unreserve-product": { label: _t("Unreserve Product"), icon: "fa fa-window-close", color: "#C2610C", group: "products", sequence: 320 },

    // ---- More: pricing ------------------------------------------------
    pricelist: { label: _t("Pricelist"), icon: "fa fa-th-list", color: "#5B34B3", group: "pricing", sequence: 400 },
    tax: { label: _t("Tax"), icon: "fa fa-book", color: "#0F7C8C", group: "pricing", sequence: 410 },

    // ---- More: payment ------------------------------------------------
    "valor-terminal": { label: _t("Valor Terminal"), icon: "fa fa-credit-card", color: "#2B3238", group: "payment", sequence: 500 },
    "split-new": { label: _t("EBT"), icon: "fa fa-columns", color: "#0B69C7", group: "payment", sequence: 510 },
    "on-account": { label: _t("On Account"), icon: "fa fa-bars", color: "#4A5259", group: "payment", sequence: 520 },

    // ---- More: loyalty ------------------------------------------------
    ewallet: { label: _t("eWallet"), icon: "fa fa-credit-card", color: "#5B34B3", group: "loyalty", sequence: 600 },
    "enter-code": { label: _t("Enter Code"), icon: "fa fa-barcode", color: "#0F7C8C", group: "loyalty", sequence: 610 },
    reward: { label: _t("Reward"), icon: "fa fa-star", color: "#B26A00", group: "loyalty", sequence: 620 },
    "reset-programs": { label: _t("Reset Programs"), icon: "fa fa-refresh", color: "#4A5259", group: "loyalty", sequence: 630 },

    // ---- More: cash ---------------------------------------------------
    "cash-in-out": { label: _t("Cash In/Out"), icon: "fa fa-exchange", color: "#B26A00", group: "cash", sequence: 700 },
    "cash-in": { label: _t("Put Money In"), icon: "fa fa-arrow-circle-down", color: "#1E7E34", group: "cash", sequence: 710 },
    "cash-out": { label: _t("Take Money Out"), icon: "fa fa-arrow-circle-up", color: "#C2610C", group: "cash", sequence: 720 },
    "cash-statement": { label: _t("Cash Statement"), icon: "fa fa-file-text-o", color: "#4A5259", group: "cash", sequence: 730 },

    // ---- More: reports ------------------------------------------------
    "shift-report": { label: _t("Shift Report"), icon: "fa fa-print", color: "#2B3238", group: "reports", sequence: 800 },
    "daily-sales-report": { label: _t("Daily Sales Report"), icon: "fa fa-print", color: "#4A5259", group: "reports", sequence: 810 },

    // ---- More: system -------------------------------------------------
    refresh: { label: _t("Refresh"), icon: "fa fa-refresh", color: "#08805F", group: "system", sequence: 900 },
    "short-key": { label: _t("Short Key"), icon: "fa fa-keyboard-o", color: "#4A5259", group: "system", sequence: 910 },
    "save-order": { label: _t("Save Order"), icon: "fa fa-upload", color: "#4A5259", group: "system", sequence: 920 },
};

// Legacy bridge. Rows created before button_id existed are keyed on the caption
// the button shipped with; this maps those captions onto the stable id so an
// existing register keeps its colours and order through the upgrade without
// anyone having to re-enter them. Trailing-space duplicates are deliberate --
// they exist in the live data (see the original_name collision note in the
// project memory) and both spellings must resolve.
export const QP_LEGACY_NAMES = {
    "Check Age": "check-age",
    "Qwik Item": "qwik-item",
    "Product List": "product-list",
    "Reprint Receipt": "reprint-receipt",
    "Void Item": "void-item",
    "Void Sales": "void-sales",
    Discount: "discount",
    Refund: "refund",
    "Clear All": "clear-all",
    "Reserve Order": "reserve-order",
    "Quotation/Order": "quotation-order",
    "In House": "in-house",
    "At Case": "at-case",
    "Reserve Product": "reserve-product",
    "Unreserved Product": "unreserve-product",
    "Unreserve Product": "unreserve-product",
    Pricelist: "pricelist",
    "General (USD)": "pricelist",
    "Default (USD)": "pricelist",
    Tax: "tax",
    "Valor Terminal": "valor-terminal",
    "Split new": "split-new",
    eWallet: "ewallet",
    "Enter Code": "enter-code",
    Reward: "reward",
    "Cash In/Out": "cash-in-out",
    "Put Money In": "cash-in",
    "Take Money Out": "cash-out",
    "Shift Report": "shift-report",
    "Daily Sales Report": "daily-sales-report",
    Refresh: "refresh",
};

const norm = (s) => (s || "").replace(/\s+/g, " ").trim();

// A deterministic id for a button the SIGNATURES table has never seen. Derived
// from the same source text, so it is stable across reloads and across renames
// -- an unmapped button is still configurable, it just gets an ugly key until
// someone adds it to the table above.
function autoId(handler) {
    const cleaned = handler.replace(/^\(\s*\)\s*=>\s*/, "").replace(/^this\./, "").replace(/^pos\./, "");
    const token = (cleaned.match(/[A-Za-z_$][\w$.]*/) || [""])[0].split(".").pop();
    const slug = token
        .replace(/([a-z0-9])([A-Z])/g, "$1-$2")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-|-$/g, "");
    return slug ? `auto-${slug}` : "";
}

// Last resort for a button with no handler at all: hash its own markup. Still
// derived from the template rather than from anything on screen.
function hashId(text) {
    let h = 5381;
    for (let i = 0; i < text.length; i++) {
        h = ((h << 5) + h + text.charCodeAt(i)) | 0;
    }
    return `auto-h${(h >>> 0).toString(16)}`;
}

/**
 * The stable id for one <button> node of a ControlButtons template, decided
 * from its source and nothing else.
 *
 * @param {Element} el a <button> in a parsed (not yet rendered) template
 * @returns {string}
 */
export function qpButtonIdFor(el) {
    const declared = el.getAttribute("data-qp-button-id");
    if (declared) {
        return declared;
    }
    const handler = norm(el.getAttribute("t-on-click") || el.getAttribute("t-on-click.stop"));
    if (handler) {
        return QP_BUTTON_SIGNATURES[handler] || autoId(handler) || hashId(handler);
    }
    return hashId(el.outerHTML || el.textContent || "");
}

export function qpMetaFor(id) {
    return QP_BUTTON_CATALOG[id] || {};
}
