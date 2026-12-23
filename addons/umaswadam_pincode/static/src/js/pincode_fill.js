/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";

/*
 * Pincode fill: when a pincode is typed in an address form (checkout, or the customer's address page), the
 * city and state are filled in from the postal lookup on /uma/pincode/place. The customer can still change
 * them. For other countries the server answers "not_india" and nothing changes.
 */
publicWidget.registry.umaPincodeFill = publicWidget.Widget.extend({
    selector: "form",
    events: {
        "change input[name='zip']": "_onChangeZip",
    },

    /**
     * Pincode typed or changed: look it up and fill the city and state fields.
     * A late answer for an older pincode is dropped, so only the current value is shown.
     *
     * @private
     * @param {Event} ev
     */
    async _onChangeZip(ev) {
        const zipInput = ev.target;
        const pincode = zipInput.value.trim();
        this._showNote(zipInput, "", "");
        if (!pincode) {
            return;
        }
        const form = this.el;
        const countryId = parseInt(form.country_id?.value) || 0;
        let result;
        try {
            result = await rpc("/uma/pincode/place", { pincode, country_id: countryId });
        } catch {
            return;
        }
        if (zipInput.value.trim() !== pincode) {
            return;
        }

        switch (result.status) {
            case "ok":
                if (form.country_id && result.country_id && String(form.country_id.value) !== String(result.country_id)) {
                    // A new address starts with no country: the pincode is in India, so India is chosen.
                    form.country_id.value = String(result.country_id);
                    form.country_id.dispatchEvent(new Event("change", { bubbles: true }));
                }
                if (form.city) {
                    form.city.value = result.city;
                }
                if (result.state_id && form.state_id) {
                    await this._fillState(form.state_id, result.state_id);
                }
                this._showNote(
                    zipInput,
                    _t("Filled from the pincode: %s, %s. Check the city before you save.", result.city, result.state_name),
                    "text-muted"
                );
                break;
            case "invalid":
                this._showNote(zipInput, result.message || _t("Enter a 6-digit pincode."), "text-danger");
                break;
            case "not_found":
                this._showNote(zipInput, _t("We could not find this pincode. Please check the number."), "text-danger");
                break;
            case "unavailable":
                this._showNote(zipInput, _t("The pincode lookup is not available right now. Please type the city and state."), "text-muted");
                break;
        }
    },

    /**
     * Choose the state once its option exists. Changing the country reloads the state list a moment later
     * (the checkout's own country widget), so the option may not be there yet. Gives up after about 4 seconds.
     *
     * @private
     */
    async _fillState(select, stateId) {
        const value = String(stateId);
        for (let attempt = 0; attempt < 40; attempt++) {
            if ([...select.options].some((option) => option.value === value)) {
                select.value = value;
                return;
            }
            await new Promise((resolve) => setTimeout(resolve, 100));
        }
    },

    /**
     * One note under the pincode field. An empty text removes it.
     *
     * @private
     */
    _showNote(zipInput, text, tone) {
        if (!this.note) {
            this.note = document.createElement("p");
            this.note.className = "uma-pincode-note small mt-1 mb-0";
            this.note.setAttribute("role", "status");
        }
        this.note.className = "uma-pincode-note small mt-1 mb-0" + (tone ? " " + tone : "");
        this.note.textContent = text;
        if (!text) {
            this.note.remove();
        } else if (!this.note.isConnected) {
            zipInput.insertAdjacentElement("afterend", this.note);
        }
    },
});

export default publicWidget.registry.umaPincodeFill;
