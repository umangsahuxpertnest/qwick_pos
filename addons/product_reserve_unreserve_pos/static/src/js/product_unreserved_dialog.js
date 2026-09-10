/** @odoo-module **/

import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class ProductUnreservedDialog extends ConfirmationDialog {
    setup() {
        super.setup();
        this.orm = useService("orm");

        // Initialize the state
        this.state = useState({
            searchQuery: "",
            selectedCustomer: null,
            filteredEntries: this.props.pos_product_reserved_details, // Start with all entries
        });
    }

    // Triggered when the customer dropdown changes
    onCustomerChange(event) {
    console.log(event,event.target.value)
        this.state.selectedCustomer = event.target.value ? parseInt(event.target.value) : null; // Parse the selected value
        this.filterEntries(); // Apply the filter
    }

    // Triggered when the search query changes
    onSearch(event) {
        this.state.searchQuery = event.target.value.toLowerCase(); // Update the search query
        this.filterEntries(); // Apply the filter
    }

    // Combines both filters (customer and search query)
    filterEntries() {

        // Apply filtering logic
        this.state.filteredEntries = this.props.pos_product_reserved_details.filter((entry) => {
        console.log(entry.partner_id[0],this.state.selectedCustomer)
            const matchesCustomer =
                !this.state.selectedCustomer || entry.partner_id[0] === this.state.selectedCustomer;
            const matchesQuery =
                (!this.state.searchQuery ||
                 (entry.partner_name && entry.partner_name.toLowerCase().includes(this.state.searchQuery)) ||
                 (entry.product_name && entry.product_name.toLowerCase().includes(this.state.searchQuery)));

            return matchesCustomer && matchesQuery;
        });


        this.render(); // Rerender the dialog to show filtered results
    }

    // Handle input change for quantity editing
    async onInputChange(entry, event) {
        const newQty = parseFloat(event.target.value);
        if (newQty > entry.reserver_qty) {
            entry.is_invalid = true; // Mark input as invalid
        } else {
            entry.is_invalid = false; // Clear invalid status
            entry.edit_qty = newQty; // Update the edit_qty
        }
        this.render();

        try {
            const [lastReservedRecord] = await this.orm.call(
                'pos.reserver.product.details',
                'search_read',
                [
                    [['product_id', '=', entry.product_id[0]]],
                    ['id', 'product_id', 'partner_id', 'reserver_qty', 'create_date'],
                    0,
                    1,
                    'write_date desc',
                ]
            );

            this.state.lastReservedRecord = lastReservedRecord || false;
        } catch (error) {
            console.error("Error fetching reserved record:", error);
            this.state.lastReservedRecord = false;
        }
    }

    // Apply changes to all entries
    async applyAll() {
        const invalidEntries = this.props.pos_product_reserved_details.filter(
            (entry) => entry.is_invalid
        );

        if (invalidEntries.length > 0) {
            alert("Some entries have invalid quantities. Please fix them before proceeding.");
            return;
        }

        const updatedEntries = this.props.pos_product_reserved_details
            .filter((entry) => entry.edit_qty !== undefined && entry.edit_qty !== null)
            .map((entry) => ({
                id: entry.id,
                new_qty: entry.edit_qty,
            }));

        await this.orm.call('pos.reserver.product.details', 'update_reserve_quantity', [updatedEntries]);

        this.closeDialog();
    }

    // Close the dialog
    closeDialog() {
        if (this.props.close) {
            this.props.close();
        }
    }
}

// Define the template and props
ProductUnreservedDialog.template = 'product_reserve_unreserve_pos.ProductUnreservedDialog';
ProductUnreservedDialog.props = {
    title: { type: String, optional: true },
    body: { type: String, optional: true },
    pos_product_reserved_details: { type: Array, element: Object, optional: false },
    customerList: { type: Array, element: Object, optional: false },
    confirm: { type: Function, optional: true },
    close: { type: Function, optional: true },
};
