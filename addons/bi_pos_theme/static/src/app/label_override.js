import { patch } from "@web/core/utils/patch";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { rpc } from "@web/core/network/rpc";

// ---------------------------------------------------------------------------
// Tile colours
//
// A configured colour used to be painted straight onto the tile as a solid
// fill with white text. The screen design asks for the opposite weighting: a
// near-white card tinted with the colour, the colour itself carrying the icon
// and the label, and a hairline border in the same hue. Everything below
// derives those three values from the one configured colour so the palette
// stays whatever the config says it is.
//
// The colour is parsed by handing it to the browser (getComputedStyle), so
// hex, rgb() and CSS colour names all work, not just #rrggbb.
// Memoised: a dozen tiles share a handful of colours, and each miss costs a
// style resolution.
const colorCache = new Map();
const parseColor = (value) => {
    if (colorCache.has(value)) return colorCache.get(value);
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

// WCAG relative luminance, and the contrast ratio built from it.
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

const mix = (rgb, weight) =>
    rgb.map((c) => Math.round(c * weight + 255 * (1 - weight)));

const css = (rgb) => `rgb(${rgb.join(", ")})`;

// Half the Bootstrap palette these tiles are configured with (blue, teal,
// green, red) sits around 3.5:1 on its own wash - fine as a fill, not as
// 12.5px text. Darken the accent step by step until it actually clears the
// ratio asked for, rather than guessing from brightness: 4.5:1 for the label,
// 3:1 for the icon, which is a 20px glyph held to the non-text threshold.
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
    if (!rgb) return;

    const wash = mix(rgb, 0.09);
    const label = darkenToContrast(rgb, wash, 4.5);
    const icon = darkenToContrast(rgb, wash, 3);

    btn.style.setProperty("--qp-tile-accent", css(icon));
    btn.style.setProperty("background-color", css(wash), "important");
    btn.style.setProperty("color", css(label), "important");
    btn.style.setProperty("background-image", "none", "important");
    btn.style.setProperty("border", `1px solid ${css(mix(rgb, 0.26))}`, "important");
};

patch(ProductScreen.prototype, {
    async setup() {
        super.setup();

        const pos = usePos();
        const configId = pos.config?.id;
        if (!configId) return;

        try {
            const labelMap = await rpc('/pos/label_map', { config_id: configId });
            const buttons = [...document.querySelectorAll('.control-buttons button')];

            buttons.forEach(btn => {
                const originalLabel = btn.innerText.trim();
                const mapEntry = labelMap[originalLabel];

                if (!mapEntry) return;

                const newLabel = typeof mapEntry === 'object' ? mapEntry.label : (mapEntry === '__hide__' ? '__hide__' : mapEntry);
                const newColor = typeof mapEntry === 'object' ? mapEntry.color : null;
                const newLogo = typeof mapEntry === 'object' ? mapEntry.logo : null;

                // Remember the configured order so we can reorder below.
                // Read it before we rewrite innerText (which would break the lookup).
                if (typeof mapEntry === 'object' && mapEntry.sequence != null) {
                    btn.dataset.posSequence = mapEntry.sequence;
                }

                // Hide button if needed
                if (newLabel === '__hide__') {
                    btn.style.display = 'none';
                    return;
                }

                btn.style.display = '';

                // Update background color
                if (newColor) {
                    applyTileColor(btn, newColor);
                }

                // Decide which label to use
                const finalLabel = newLabel || originalLabel;

                // Update with logo and label
                if (newLogo) {
                    btn.innerHTML = `
                        <div style="display: flex; flex-direction: column; align-items: center; justify-content: center;">
                            <img src="${newLogo}" style="height: 45px; width: 50px; margin-top: 0px; margin-bottom: 0px; margin-right: 0px; margin-left: 0px;">
                            <span>${finalLabel}</span>
                        </div>
                    `;
                } else {
                    btn.innerText = finalLabel;
                }
            });

            // Reorder buttons to match the configured sequence.
            // Group by parent container, then stable-sort each group so that
            // buttons without a sequence keep their relative position at the end.
            const groups = new Map();
            buttons.forEach(btn => {
                const parent = btn.parentElement;
                if (!parent) return;
                if (!groups.has(parent)) groups.set(parent, []);
                groups.get(parent).push(btn);
            });

            groups.forEach((groupButtons, parent) => {
                const seq = btn => {
                    const v = btn.dataset.posSequence;
                    return v == null || v === '' ? Number.MAX_SAFE_INTEGER : Number(v);
                };
                const ordered = groupButtons
                    .map((btn, i) => ({ btn, i }))
                    .sort((a, b) => seq(a.btn) - seq(b.btn) || a.i - b.i)
                    .map(o => o.btn);
                ordered.forEach(btn => parent.appendChild(btn));
            });

        } catch (error) {
            console.error("❌ Failed to load label map:", error);
        }
    }
});
