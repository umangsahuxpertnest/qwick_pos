/** @odoo-module */

// ---------------------------------------------------------------------------
// Stable ids, stamped onto the template instead of onto the screen.
//
// The pad has to be able to say "this tile is Refund" after the config has
// renamed Refund to "Return Item" and recoloured it. The previous pad read the
// caption, remembered it, and matched on that -- which worked exactly once,
// because the second pass looked up a caption the first pass had already
// rewritten.
//
// This runs earlier than any of that. `registerTemplateProcessor` hands us every
// template fragment as parsed XML, BEFORE inheritance is applied and long before
// anything renders, so we can walk the ControlButtons templates and write
// `data-qp-button-id` onto each <button> from its `t-on-click` expression. By
// the time OWL produces DOM, the identity is already an attribute on it.
//
// Doing it per FRAGMENT rather than on the merged template is what makes it
// order-independent: a dozen modules xpath their buttons into this component and
// their load order is not ours to control, but each one's markup passes through
// here on its way in, whenever that happens.
// ---------------------------------------------------------------------------

import { registerTemplateProcessor } from "@web/core/templates";
import { qpButtonIdFor } from "./button_catalog";

const TARGET = "point_of_sale.ControlButtons";

registerTemplateProcessor((doc) => {
    const root = doc.documentElement || doc.firstChild;
    if (!root || root.nodeType !== 1) {
        return;
    }
    // Both the base template and every `t-inherit` extension of it. Anything
    // else in the app is none of our business.
    if (root.getAttribute("t-name") !== TARGET && root.getAttribute("t-inherit") !== TARGET) {
        return;
    }
    // XML parsing is case-sensitive, so this matches <button> and skips
    // component tags such as <OrderlineNoteButton/> -- which is what we want:
    // a component owns its own root element and we cannot put an attribute on
    // it from out here.
    for (const el of root.querySelectorAll("button")) {
        if (!el.getAttribute("data-qp-button-id")) {
            el.setAttribute("data-qp-button-id", qpButtonIdFor(el));
        }
    }
});
