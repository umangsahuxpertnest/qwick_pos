/** @odoo-module */

// The Orderline patch that used to live here (removeSelectedLine /
// clear_button_fun) has moved to pos_delete_orderline: the remove icon is now
// rendered from OrderSummary, which knows which line was clicked, so a single
// click removes that exact line. See screen_button.xml for the details.
