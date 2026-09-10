/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { PosStore } from "@point_of_sale/app/store/pos_store";

// Disable the POS idle "saver" (screensaver) screen so the register never
// auto-switches to it while idle.
//
// NOTE: the previous version of this file carried ~40 dead imports copied from
// a newer Odoo build (paths like @point_of_sale/app/components/popups/* and
// @point_of_sale/lazy_getter that do not exist in this 18.0 build) and patched
// a non-existent `PosApp` using the removed `patch(obj, "name", {...})`
// signature, without even importing `patch`/`PosApp`. It threw at load
// ("error occurred while loading javascript modules") and broke the whole POS
// JS bundle (Qwik Item and other custom buttons stopped working). The idle
// timer reads `pos.idleTimeout` (PosStore), so we patch that instead.
patch(PosStore.prototype, {
    get idleTimeout() {
        return [];
    },
});
