import { Component, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { WidgetAnnouncement } from "@main_menu/components/widget_announcement/widget_announcement";
import { user } from "@web/core/user";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

// Apps that only exist in the database because some other module pulled them in
// as a dependency, and that no store user has any business opening. This list
// has always been matched on the app's display name; it lived inline in the
// template before, which made it impossible to change without editing markup.
const HIDDEN_APPS = new Set([
    "Data Cleaning",
    "Discuss",
    "Email Marketing",
    "Fleet",
    "Invoicing",
    "Link Tracker",
    "Project",
    "SMS Marketing",
    "To-do",
    "Website",
]);

// Rendering order of the groups on the page. Every app lands in exactly one.
const SECTIONS = [
    { id: "sell", label: "Sell", caption: "Registers, orders and customers" },
    { id: "catalog", label: "Catalog & Inventory", caption: "What you stock and what it costs" },
    { id: "insights", label: "Insights", caption: "How the store is performing" },
    { id: "team", label: "Team", caption: "People and schedules" },
    { id: "admin", label: "Administration", caption: "Setup and configuration" },
    { id: "more", label: "More", caption: "Everything else installed" },
];

// First match wins, so the order here matters: "Inventory Count" has to be
// tested before plain inventory, and Point of Sale before anything that merely
// mentions a product. Matched against "<xmlid> <name>", lowercased, so a rule
// can key off either the technical id or what the user sees.
const APP_RULES = [
    { test: /point_of_sale|point of sale/, section: "sell", glyph: "register", blurb: "Open a register and ring up sales" },
    // Receiving is tested before the generic order rule below: the app is
    // called "Purchase Receipts", and the word "order" in a name of its own
    // would otherwise drop it into Sell.
    { test: /receipt|receiv/, section: "catalog", glyph: "inbox", blurb: "Receive goods against a purchase order" },
    { test: /order|sale/, section: "sell", glyph: "receipt", blurb: "Past orders, refunds and receipts" },
    { test: /contact|customer|partner/, section: "sell", glyph: "user", blurb: "Customer accounts and loyalty" },
    { test: /report|dashboard|analytic/, section: "insights", glyph: "chart", blurb: "Sales, growth and product performance" },
    { test: /inventory_count|inventory count/, section: "catalog", glyph: "clipboard", blurb: "Cycle counts and stock adjustments" },
    { test: /product/, section: "catalog", glyph: "tag", blurb: "Products, pricing and packaging" },
    { test: /purchase/, section: "catalog", glyph: "truck", blurb: "Vendors, purchase orders and costs" },
    { test: /stock|inventory/, section: "catalog", glyph: "box", blurb: "Stock on hand, transfers and receipts" },
    { test: /employee|\bhr\b|hr\./, section: "team", glyph: "users", blurb: "Staff records, roles and access" },
    { test: /shift|schedule|attendance|timesheet/, section: "team", glyph: "clock", blurb: "Rosters, shifts and hours" },
    { test: /menu_management|^apps | apps$/, section: "admin", glyph: "grid", blurb: "Install and manage modules" },
    { test: /setting|administration/, section: "admin", glyph: "gear", blurb: "Company, users and configuration" },
];

const FALLBACK_RULE = { section: "more", glyph: "app", blurb: "" };

/**
 * Classify one app into a section, a glyph and a one-line description.
 * Falls back to the "More" section with the app's own Odoo icon.
 */
function describeApp(app) {
    const key = `${app.xmlid || ""} ${app.name || ""}`.toLowerCase();
    return APP_RULES.find((rule) => rule.test.test(key)) || FALLBACK_RULE;
}

class MenuAction extends Component {
    static components = { WidgetAnnouncement };
    static props = { ...standardActionServiceProps };
    static template = "main_menu.MainMenu";

    setup() {
        this.orm = useService("orm");
        this.menuService = useService("menu");

        const companyService = useService("company");
        this.currentCompanyId = companyService.currentCompany.id;
        this.companyName = companyService.currentCompany.name;
        this.userName = user.name;

        this.searchRef = useRef("search");
        this.state = useState({
            query: "",
            announcement: "",
            showWidgets: false,
            userIsAdmin: false,
            time: "",
            date: "",
            greeting: "",
        });

        this.apps = this.menuService
            .getApps()
            .filter((app) => app.xmlid !== "main_menu.main_menu_root")
            .filter((app) => !HIDDEN_APPS.has(app.name))
            .map((app) => ({ ...app, ...describeApp(app) }))
            .sort((a, b) => a.name.localeCompare(b.name));

        // The register is the reason the rest of this screen exists, so it gets
        // pulled out of the grid and shown as the one primary action.
        this.heroApp = this.apps.find((app) => app.glyph === "register");

        this.tick();
        this.clock = setInterval(() => this.tick(), 1000);
        onWillUnmount(() => clearInterval(this.clock));

        onWillStart(async () => {
            try {
                this.state.userIsAdmin = await user.hasGroup("base.group_system");
                const [company] = await this.orm.searchRead(
                    "res.company",
                    [["id", "=", this.currentCompanyId]],
                    ["announcement", "show_widgets"]
                );
                this.state.announcement = company.announcement || "";
                this.state.showWidgets = company.show_widgets;
            } catch (error) {
                console.error("Error loading data:", error);
            }
        });
    }

    tick() {
        const now = new Date();
        const lang = (user.context.lang || "en_US").replace("_", "-");
        this.state.time = now.toLocaleTimeString(undefined, {
            hour: "2-digit",
            minute: "2-digit",
        });
        try {
            this.state.date = now.toLocaleDateString(lang, {
                weekday: "long",
                month: "long",
                day: "numeric",
            });
        } catch {
            this.state.date = now.toLocaleDateString();
        }
        this.state.greeting =
            now.getHours() < 12 ? "Good morning" : now.getHours() < 18 ? "Good afternoon" : "Good evening";
    }

    /** Apps matching the search box, hero excluded unless the user is searching. */
    get visibleApps() {
        const query = this.state.query.trim().toLowerCase();
        if (query) {
            return this.apps.filter((app) => app.name.toLowerCase().includes(query));
        }
        return this.apps.filter((app) => app !== this.heroApp);
    }

    /** Non-empty sections, in SECTIONS order, each carrying its own apps. */
    get sections() {
        const apps = this.visibleApps;
        return SECTIONS.map((section) => ({
            ...section,
            apps: apps.filter((app) => app.section === section.id),
        })).filter((section) => section.apps.length);
    }

    get isSearching() {
        return Boolean(this.state.query.trim());
    }

    get showAnnouncement() {
        return this.state.showWidgets && (this.state.userIsAdmin || Boolean(this.state.announcement));
    }

    onSearchInput(ev) {
        this.state.query = ev.target.value;
    }

    clearSearch() {
        this.state.query = "";
        this.searchRef.el?.focus();
    }

    onClickModule(menu) {
        menu && this.menuService.selectMenu(menu);
    }

    onChangeAnnouncement(value) {
        this.state.announcement = value;
    }

    async onSaveAnnouncement() {
        try {
            await this.orm.write("res.company", [this.currentCompanyId], {
                announcement: this.state.announcement,
            });
        } catch (error) {
            console.error("Error saving data:", error);
        }
    }
}

registry.category("actions").add("main_menu.action_open_main_menu", MenuAction);
