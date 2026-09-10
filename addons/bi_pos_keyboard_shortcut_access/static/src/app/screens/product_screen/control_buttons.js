/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { useService } from "@web/core/utils/hooks";

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialog = useService("dialog");
        this.notification = useService("notification");
        this.orm = useService("orm");

        this.ShowShortCutButton = this.ShowShortCutButton.bind(this);  // ✅ Bind method
    },

    // ✅ Move method outside of setup()
    async ShowShortCutButton() {
        try {
            const records = await this.orm.searchRead(
                "pos.shortcut.screen",
                [],
                ["shortcut_screen_type", "shortcut_screen_value_id", "key_string"]
            );

            if (records.length > 0) {
                const lines = records.map((rec, index) => {
                    const valueName = rec.shortcut_screen_value_id
                        ? rec.shortcut_screen_value_id[1]
                        : "N/A";
                    return `${index + 1}) Type: ${rec.shortcut_screen_type}, Value: ${valueName}, Key: ${rec.key_string}`;
                });

                const message = `Shortcut Entries:\n` + lines.join("\n");

                this.notification.add(message, {
                    type: "info",
                    sticky: false,
                });
            } else {
                this.notification.add(_t("No shortcut entries found."), {
                    type: "warning",
                });
            }
        } catch (error) {
            console.error("Error in ShowShortCutButton:", error);
            this.notification.add(_t("Error while fetching shortcut screen entries."), {
                type: "danger",
            });
        }
    },
});
