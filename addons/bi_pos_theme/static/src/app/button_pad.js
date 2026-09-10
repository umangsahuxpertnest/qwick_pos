/** @odoo-module */

// ---------------------------------------------------------------------------
// The control-button pad.
//
// What the pad does, in one sentence: it reads pos.button.mapping, keyed on the
// stable ids button_stamp.js put on the template, and turns that into a short
// main pad plus a grouped More sheet holding everything else.
//
// Three rules the implementation sticks to, each of them a bug that used to be
// here:
//
//   1. Identity never comes from the screen. A tile is matched on its
//      `data-qp-button-id` attribute, which button_stamp.js derived from the
//      template's `t-on-click` expression before anything rendered. Renaming
//      Refund to "Return Item" is a config change, and config cannot change what
//      a button IS. The old pad keyed on the caption and then rewrote it, so its
//      second pass looked up a name it had itself invented.
//
//   2. Nodes are never moved. Order is expressed with the CSS `order` property
//      and visibility with a class, so an OWL re-render can never undo the
//      arrangement. The old pad called appendChild() on nodes OWL owns.
//
//   3. Nothing is awaited before reading the DOM. The mapping ships with the POS
//      session (see pos_config.py) and the work happens in a useEffect with no
//      dependency array, i.e. after every render. The old pad ran an RPC from
//      inside setup(), which is before mount, and only appeared to work because
//      the round-trip outlasted the first paint.
//
// Hiding is a MOVE, not a delete. This theme xpath-removes core's overflow
// button, so a hidden tile with nowhere to go would simply be unreachable --
// which is what "hidden" used to mean here. Hidden now means "lives in More".
// ---------------------------------------------------------------------------

import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { useState, useRef, useEffect } from "@odoo/owl";
import {
    QP_GROUPS,
    QP_GROUP_INDEX,
    QP_LEGACY_NAMES,
    qpMetaFor,
} from "./button_catalog";

// Sheet layout arithmetic. Each group owns a band of `order` values; a group's
// heading sits at the bottom of its band and its tiles above it, offset so that
// a negative configured sequence still lands inside the band.
const BAND = 100000;
const OFFSET = 1000;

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

// Half the Bootstrap palette these tiles get configured with sits around 3.5:1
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

// --- caption ----------------------------------------------------------------
// Every text node under the button, however deeply nested. Captions are not
// consistently direct children: some modules emit `<i/>Refund`, others wrap the
// caption in a span or a div. Looking only at direct children finds nothing in
// the second case, which is how "Reserve Order" once became "Reserve Order
// Order" -- the old caption stayed put and a new one was appended beside it.
const captionNodes = (btn) => {
    const walker = document.createTreeWalker(btn, NodeFilter.SHOW_TEXT);
    const nodes = [];
    let n;
    while ((n = walker.nextNode())) {
        if (n.textContent.trim()) {
            nodes.push(n);
        }
    }
    return nodes;
};

const readCaption = (btn) =>
    captionNodes(btn)
        .map((n) => n.textContent)
        .join(" ")
        .replace(/\s+/g, " ")
        .trim();

// Replace only the caption, leaving any <i>/<img> alone.
const setCaption = (btn, label) => {
    const nodes = captionNodes(btn);
    if (nodes.length) {
        nodes[0].textContent = label;
        nodes.slice(1).forEach((n) => (n.textContent = ""));
        return;
    }
    let span = btn.querySelector(".qp-tile-label");
    if (!span) {
        span = document.createElement("span");
        span.className = "qp-tile-label";
        btn.appendChild(span);
    }
    span.textContent = label;
};

// textContent / setAttribute, never innerHTML -- a label is data, not markup.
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

// Several modules ship a caption with no icon at all, which reads as a hole in a
// grid where every other tile has one. Give those the catalog's icon; tiles that
// already brought their own are left alone.
const ensureIcon = (btn, iconClass) => {
    if (!iconClass || btn.querySelector("i, img")) {
        return;
    }
    const i = document.createElement("i");
    i.className = `${iconClass} qp-tile-icon`;
    i.setAttribute("role", "img");
    i.setAttribute("aria-hidden", "true");
    btn.insertBefore(i, btn.firstChild);
};

// A tile the template processor could not reach -- a component root, which owns
// its own element. Keyed on the classes its source gave it plus its rank among
// identical siblings, so it is at least stable for a given rendered set.
const domFallbackId = (btn, seen) => {
    const cls = [...btn.classList].filter((c) => !c.startsWith("qp-")).sort().join(".") || "anon";
    const n = (seen.get(cls) || 0) + 1;
    seen.set(cls, n);
    let h = 5381;
    for (let i = 0; i < cls.length; i++) {
        h = ((h << 5) + h + cls.charCodeAt(i)) | 0;
    }
    return `auto-dom${(h >>> 0).toString(16)}-${n}`;
};

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.qpPadRef = useRef("qpPad");
        this.qpState = useState({ moreOpen: false, moreCount: 0, groups: [] });
        // Plain instance fields, deliberately outside the reactive state: they
        // exist to stop qpApplyPad writing a value identical to the one already
        // there, which would re-render, re-run the effect, and loop.
        this.qpGroupSig = "";
        this.qpBoundPad = null;

        // No dependency array -> runs after every render, so a re-render can
        // never leave the pad half-styled.
        useEffect(() => this.qpApplyPad());

        // Escape closes the sheet, but only while it is open.
        useEffect(
            (open) => {
                if (!open) {
                    return;
                }
                const onKey = (ev) => {
                    if (ev.key === "Escape") {
                        this.qpState.moreOpen = false;
                    }
                };
                window.addEventListener("keydown", onKey, true);
                return () => window.removeEventListener("keydown", onKey, true);
            },
            () => [this.qpState.moreOpen]
        );
    },

    // ---- configuration -----------------------------------------------------

    /**
     * stable id -> pos.button.mapping row for this register.
     *
     * Rows written before button_id existed are keyed on the caption the button
     * shipped with; those are resolved through the legacy table first so an
     * upgraded register keeps its colours and order, then any row carrying a
     * real button_id is laid over the top and wins.
     */
    get qpConfig() {
        const byId = new Map();
        const model = this.pos.models["pos.button.mapping"];
        if (!model) {
            return byId;
        }
        const rows = [...model.getAll()].sort(
            (a, b) => (a.sequence ?? 0) - (b.sequence ?? 0) || a.id - b.id
        );
        for (const rec of rows) {
            const legacy = QP_LEGACY_NAMES[(rec.original_name || "").trim()];
            if (legacy && !byId.has(legacy)) {
                byId.set(legacy, rec);
            }
        }
        for (const rec of rows) {
            const id = (rec.button_id || "").trim();
            if (id) {
                byId.set(id, rec);
            }
        }
        return byId;
    },

    // ---- More sheet --------------------------------------------------------

    qpToggleMore() {
        this.qpState.moreOpen = !this.qpState.moreOpen;
    },

    qpCloseMore() {
        this.qpState.moreOpen = false;
    },

    // ---- the pad itself ----------------------------------------------------

    qpApplyPad() {
        const pad = this.qpPadRef.el;
        if (!pad) {
            return;
        }
        this.qpBindPad(pad);

        const config = this.qpConfig;
        const open = this.qpState.moreOpen;
        const seen = new Map();
        const tiles = [...pad.children].filter(
            (el) => el.tagName === "BUTTON" && !el.classList.contains("qp-more-tile")
        );

        const groupsPresent = new Set();
        let moreCount = 0;

        tiles.forEach((btn, index) => {
            const id = btn.dataset.qpButtonId || domFallbackId(btn, seen);
            if (!btn.dataset.qpButtonId) {
                btn.dataset.qpButtonId = id;
            }

            const meta = qpMetaFor(id);
            const rec = config.get(id);

            // ---- placement. With no row at all the catalog decides, which is
            // what lets a database nobody has configured still open onto six
            // sensible tiles instead of twenty-five in template order.
            const inMore = rec ? Boolean(rec.hide_button) : !meta.primary;
            const sequence = rec
                ? rec.sequence ?? 0
                : meta.sequence ?? 10000 + index;
            const group = meta.group && QP_GROUP_INDEX[meta.group] !== undefined ? meta.group : "other";

            if (inMore) {
                moreCount += 1;
                groupsPresent.add(group);
            }

            // ---- order. In the sheet each group owns a band of order values,
            // so the section headings interleave with their own tiles.
            btn.style.order = open
                ? String(QP_GROUP_INDEX[group] * BAND + Math.max(0, Math.min(BAND - 2, sequence + OFFSET)))
                : String(sequence);

            // ---- visibility. Exactly one of the two sets is on screen.
            btn.classList.toggle("qp-tile-more", inMore);
            btn.classList.toggle("qp-tile-off", open ? !inMore : inMore);

            // ---- label
            const label = rec && rec.updated_name && rec.updated_name.trim()
                ? rec.updated_name.trim()
                : meta.label
                ? meta.label.toString()
                : "";
            if (label && readCaption(btn) !== label) {
                setCaption(btn, label);
            }
            const title = label || readCaption(btn);
            if (title && btn.getAttribute("title") !== title) {
                btn.setAttribute("title", title);
                btn.setAttribute("aria-label", title);
            }

            // ---- artwork
            if (rec && rec.has_logo) {
                setLogo(btn, `/web/image/pos.button.mapping/${rec.id}/logo`);
            } else {
                ensureIcon(btn, meta.icon);
            }

            // ---- colour
            const color = (rec && rec.color_name) || meta.color;
            if (color) {
                applyTileColor(btn, color);
            } else {
                clearTileColor(btn);
            }

            btn.classList.add("qp-tile");
        });

        // ---- sheet chrome. Only assign when the value actually changed: these
        // feed the template, and writing an equal-but-new array would re-render
        // and re-enter this effect forever.
        const groups = QP_GROUPS.filter((g) => groupsPresent.has(g.key)).map((g) => ({
            key: g.key,
            label: g.label,
            order: QP_GROUP_INDEX[g.key] * BAND,
        }));
        const sig = groups.map((g) => g.key).join(",");
        if (this.qpGroupSig !== sig) {
            this.qpGroupSig = sig;
            this.qpState.groups = groups;
        }
        if (this.qpState.moreCount !== moreCount) {
            this.qpState.moreCount = moreCount;
        }
        // Nothing left in More: close the sheet rather than leave it empty.
        if (!moreCount && this.qpState.moreOpen) {
            this.qpState.moreOpen = false;
        }

        pad.classList.toggle("qp-sheet-open", this.qpState.moreOpen);
        // The scroll wrapper is the sheet's positioning context; it stops
        // scrolling while the sheet is over it so the two do not fight.
        pad.parentElement?.classList.toggle("qp-sheet-host", this.qpState.moreOpen);
    },

    /**
     * Picking an action from the sheet dismisses it. Delegated from the
     * container so it costs one listener rather than one per tile, and so tiles
     * that appear later are covered without re-binding.
     */
    qpBindPad(pad) {
        if (this.qpBoundPad === pad) {
            return;
        }
        this.qpBoundPad = pad;
        pad.addEventListener("click", (ev) => {
            if (!this.qpState.moreOpen) {
                return;
            }
            const btn = ev.target.closest("button");
            if (!btn || btn.classList.contains("qp-more-tile") || btn.closest(".qp-chrome")) {
                return;
            }
            this.qpState.moreOpen = false;
        });
    },
});
