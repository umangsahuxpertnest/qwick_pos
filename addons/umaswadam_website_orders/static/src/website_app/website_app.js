// umaswadam only.
//
// main_menu (the home screen) keeps the Website and Invoicing apps off the grid for every
// database: its HIDDEN_APPS list matches the app names "Website" and "Invoicing", and that
// list is shared code. This module's assets are loaded only where it is installed, so this
// puts those two cards back on umaswadam's home screen and nowhere else.
//
// Patches setup() and not listApps(): the live main_menu (1.1.0) builds its app list inline
// in setup() and has no listApps() method, so a super.listApps() call would throw there.
//
// The module is also installed on ave (another project), and its assets go into that bundle
// too, so the cards are limited to the umaswadam databases by name.
import "@main_menu/components/main_menu/main_menu";
import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";

const UMASWADAM_DB = /^umaswadam/;

// The apps put back, by menu xmlid, with the section, glyph and line the home screen shows.
// "app" as the glyph keeps Odoo's own app icon.
const EXTRA_APPS = [
    {
        xmlid: "website.menu_website_configuration",
        section: "sell",
        glyph: "app",
        blurb: "Website pages, the shop and the store's content",
    },
    {
        xmlid: "account.menu_finance",
        section: "sell",
        glyph: "app",
        blurb: "Customer invoices, vendor bills and payments",
    },
];

// get(key, null): the module is only a patch target, so a missing action is not an error.
const MenuAction = registry.category("actions").get("main_menu.action_open_main_menu", null);

if (MenuAction) {
    patch(MenuAction.prototype, {
        setup() {
            super.setup();
            // odoo.info is set when the web client starts, which is before this runs.
            if (!UMASWADAM_DB.test((odoo.info && odoo.info.db) || "")) {
                return;
            }
            // getApps() only returns menus this user can open, so a user without Website or
            // Invoicing access still gets no card for it.
            const installed = this.menuService.getApps();
            const cards = [];
            for (const extra of EXTRA_APPS) {
                const app = installed.find((candidate) => candidate.xmlid === extra.xmlid);
                if (!app || this.apps.some((shown) => shown.xmlid === extra.xmlid)) {
                    continue;
                }
                cards.push({ ...app, section: extra.section, glyph: extra.glyph, blurb: extra.blurb });
            }
            if (cards.length) {
                this.apps = [...this.apps, ...cards].sort((a, b) => a.name.localeCompare(b.name));
            }
        },
    });
}
