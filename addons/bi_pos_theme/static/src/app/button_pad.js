/** @odoo-module */

// ---------------------------------------------------------------------------
// The control-button pad.
//
// Replaces label_override.js, which had three defects that between them meant
// only two of the four levers on pos.button.mapping actually worked:
//
//   1. It ran inside an `async setup()` and queried the DOM only after awaiting
//      an RPC. setup() runs during construction, BEFORE the component mounts,
//      so it worked purely because the network round-trip outlasted the render.
//      The map now ships with the POS session (see pos_config.py), so there is
//      nothing to await and nothing to race.
//
//   2. It identified buttons by their VISIBLE TEXT, then rewrote that text. Any
//      second pass therefore looked up the *new* label, found nothing, and did
//      nothing -- which is why renames survived but reordering did not. Buttons
//      are now stamped with a stable data-qp-id on first sight and matched on
//      that forever after.
//
//   3. It reordered by appendChild(), moving nodes OWL owns. We set the CSS
//      `order` property instead, so the DOM tree is never touched and a
//      re-render cannot undo the arrangement.
//
// Hidden buttons are not removed -- bi_pos_theme deletes core's overflow
// button, so a hidden tile would otherwise be unreachable. They move behind
// the More tile instead.
// ---------------------------------------------------------------------------

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { useState, useRef, useEffect } from "@odoo/owl";

// --- tile colour ------------------------------------------------------------
// A configured colour becomes a near-white card tinted with that hue, the hue
// itself carrying the icon and label, and a hairline border in the same family.
// Everything derives from the one configured value, so the palette stays
// whatever the config says it is.
const colorCache = new Map();

const parseColor = (value) => {
    if (colorCache.has(value)) {
        return colorCache.get(value);
    }
    const probe = document.createElement("span");
    probe.style.display = "none";
    probe.style.color = value;
    document.body.appendChild(probe);
    const computed = getComputedStyle(probe).color;
    probe.remove();
    const m = computed.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
    const rgb = m ? [+m[1], +m[2], +m[3]] : null;
    colorCache.set(value, rgb);
    return rgb;
};

const relLuminance = (rgb) => {
    const [r, g, b] = rgb.map((c) => {
        const v = c / 255;
        return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};

const contrast = (a, b) => {
    const [hi, lo] = [relLuminance(a), relLuminance(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
};

const mix = (rgb, weight) => rgb.map((c) => Math.round(c * weight + 255 * (1 - weight)));
const css = (rgb) => `rgb(${rgb.join(", ")})`;

// Half the Bootstrap palette these tiles are configured with sits around 3.5:1
// on its own wash -- fine as a fill, not as 12.5px text. Darken step by step
// until the ratio is actually met rather than guessing from brightness.
const darkenToContrast = (rgb, bg, ratio) => {
    let out = rgb;
    let guard = 0;
    while (contrast(out, bg) < ratio && guard++ < 20) {
        out = out.map((c) => Math.round(c * 0.9));
    }
    return out;
};

const applyTileColor = (btn, value) => {
    const rgb = parseColor(value);
    if (!rgb) {
        return;
    }
    const wash = mix(rgb, 0.09);
    btn.style.setProperty("--qp-tile-accent", css(darkenToContrast(rgb, wash, 3)));
    btn.style.setProperty("background-color", css(wash), "important");
    btn.style.setProperty("color", css(darkenToContrast(rgb, wash, 4.5)), "important");
    btn.style.setProperty("background-image", "none", "important");
    btn.style.setProperty("border", `1px solid ${css(mix(rgb, 0.26))}`, "important");
};

const clearTileColor = (btn) => {
    for (const p of ["--qp-tile-accent", "background-color", "color", "background-image", "border"]) {
        btn.style.removeProperty(p);
    }
};

// --- identity ---------------------------------------------------------------
// The mapping table is keyed on the label a button shipped with, so that stays
// the identity. What changes is that we read it once and remember it, instead
// of re-deriving it from text we ourselves rewrote.
const slug = (s) =>
    (s || "")
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-|-$/g, "");

const readOriginalLabel = (btn) => {
    // Text nodes only: an icon's aria-label or title must not become the key.
    let text = "";
    for (const node of btn.childNodes) {
        if (node.nodeType === Node.TEXT_NODE) {
            text += node.textContent;
        }
    }
    // Buttons that wrap their caption in a span (label_override's old logo
    // markup did) have no direct text node -- fall back to the full text.
    return (text.trim() || btn.innerText || "").replace(/\s+/g, " ").trim();
};

// Replace only the caption, leaving any <i>/<img> child alone.
const setLabel = (btn, label) => {
    const textNodes = [...btn.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE);
    const meaningful = textNodes.filter((n) => n.textContent.trim());
    if (meaningful.length) {
        meaningful[0].textContent = label;
        meaningful.slice(1).forEach((n) => (n.textContent = ""));
        return;
    }
    const span = btn.querySelector(".qp-tile-label");
    if (span) {
        span.textContent = label;
        return;
    }
    btn.appendChild(Object.assign(document.createElement("span"), {
        className: "qp-tile-label",
        textContent: label,
    }));
};

// textContent, never innerHTML -- a label is data, not markup.
const setLogo = (btn, url) => {
    let img = btn.querySelector("img.qp-tile-logo");
    if (!img) {
        img = document.createElement("img");
        img.className = "qp-tile-logo";
        img.alt = "";
        btn.insertBefore(img, btn.firstChild);
    }
    if (img.getAttribute("src") !== url) {
        img.setAttribute("src", url);
    }
};

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.qpPadRef = useRef("qpPad");
        this.qpState = useState({ moreOpen: false, hiddenCount: 0 });

        // No dependency array -> runs after every render, so a re-render can
        // never leave the pad half-styled.
        useEffect(() => this.qpApplyPad());
    },

    get qpMapping() {
        const model = this.pos.models["pos.button.mapping"];
        if (!model) {
            return new Map();
        }
        const byKey = new Map();
        // _order is (sequence, id); last write wins, matching how the map was
        // always built. Duplicate keys are cleaned up in the data, but stay
        // deterministic here regardless.
        for (const rec of model.getAll()) {
            byKey.set((rec.original_name || "").trim(), rec);
        }
        return byKey;
    },

    qpToggleMore() {
        this.qpState.moreOpen = !this.qpState.moreOpen;
    },

    qpApplyPad() {
        const pad = this.qpPadRef.el;
        if (!pad) {
            return;
        }
        const mapping = this.qpMapping;
        const buttons = [...pad.children].filter(
            (el) => el.matches("button") && !el.classList.contains("qp-more-tile")
        );

        let hidden = 0;
        buttons.forEach((btn, index) => {
            // Stamp identity once. After this the caption can change freely.
            if (!btn.dataset.qpLabel) {
                const original = readOriginalLabel(btn);
                btn.dataset.qpLabel = original;
                btn.dataset.qpId = slug(original) || `btn-${index}`;
            }

            const rec = mapping.get(btn.dataset.qpLabel);

            // ---- order. Unmapped buttons keep their document order but sort
            // after everything configured, so the table describes the pad.
            btn.style.order = rec ? String(rec.sequence ?? 0) : String(10000 + index);

            // ---- visibility. Hidden tiles are not dropped: they move behind
            // More, because this theme removes core's overflow button and the
            // navbar offers no other route to them.
            const isHidden = Boolean(rec && rec.hide_button);
            if (isHidden) {
                hidden += 1;
            }
            btn.classList.toggle("qp-tile-hidden", isHidden);
            btn.classList.toggle("qp-tile-off", this.qpState.moreOpen ? !isHidden : isHidden);

            // ---- label
            const label = rec && rec.updated_name ? rec.updated_name.trim() : btn.dataset.qpLabel;
            if (label && readOriginalLabel(btn) !== label) {
                setLabel(btn, label);
            }

            // ---- logo
            if (rec && rec.has_logo) {
                setLogo(btn, `/web/image/pos.button.mapping/${rec.id}/logo`);
            }

            // ---- colour
            if (rec && rec.color_name) {
                applyTileColor(btn, rec.color_name);
            } else {
                clearTileColor(btn);
            }

            btn.classList.add("qp-tile");
        });

        if (this.qpState.hiddenCount !== hidden) {
            this.qpState.hiddenCount = hidden;
        }
        pad.classList.toggle("qp-more-open", this.qpState.moreOpen);
    },
});
