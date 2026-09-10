/** @odoo-module */

import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { _t } from "@web/core/l10n/translation";

// Paperless "Open Cash Drawer" via the local cash-drawer agent (drawer-agent.ps1)
// running on each counter PC. The agent listens on http://localhost:8090 and
// opens the drawer with a raw ESC/POS kick to the receipt printer. It returns
// proper CORS headers, so a simple GET from the cloud POS works cleanly and we
// can read the real success/failure.
//
// (We use 8090, not 8080 -- 8080 is the old QwikPOS agent, which couldn't drive
// the printer and had broken CORS. This replaces it for the drawer.)
const AGENT_OPEN_URLS = [
    "http://localhost:8090/open",
    "http://127.0.0.1:8090/open",
];

async function pulseCashDrawer(urls) {
    let lastErr = "NETWORK_ERROR";
    for (const url of urls) {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 4000);
        try {
            // Simple GET -> no preflight; the agent's CORS lets us read the body.
            const res = await fetch(url, { method: "GET", signal: controller.signal });
            clearTimeout(timer);
            let data = {};
            try {
                data = await res.json();
            } catch {
                data = {};
            }
            if (res.ok && data.success !== false) {
                return true;
            }
            lastErr = (data && data.message) || "HTTP_" + res.status;
        } catch (err) {
            clearTimeout(timer);
            lastErr = err && err.name === "AbortError" ? "TIMEOUT" : "NETWORK_ERROR";
        }
    }
    throw new Error(lastErr);
}

patch(PosStore.prototype, {
    /**
     * Open the cash drawer with one click. Never throws to the cashier: if the
     * agent isn't running it shows a non-blocking notice with a setup link.
     */
    async openCashbox() {
        const notification = this.env.services.notification;
        // Optional override must target localhost/127.0.0.1 (e.g. a custom port);
        // any other value is ignored in favour of the localhost agent.
        const override = (this.config.cash_drawer_agent_url || "").trim();
        const isLocal = /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?(\/|$)/i.test(override);
        const urls = isLocal ? [override] : AGENT_OPEN_URLS;
        try {
            await pulseCashDrawer(urls);
            notification.add(_t("Cash drawer opened."), { type: "success" });
            return true;
        } catch (error) {
            console.error("Open Cash Drawer failed:", error);
            notification.add(
                _t(
                    "Cash drawer agent not running on this PC. Set it up once to " +
                        "enable the drawer (downloads & auto-starts)."
                ),
                {
                    type: "warning",
                    sticky: true,
                    buttons: [
                        {
                            name: _t("Set up cash drawer"),
                            primary: true,
                            onClick: () =>
                                window.open("/cash_drawer/agent/installer.bat", "_blank"),
                        },
                    ],
                }
            );
            return false;
        }
    },
});
