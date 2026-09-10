/** @odoo-module **/

import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class ProductDialog extends ConfirmationDialog {
    setup() {
        super.setup();
        this.orm = useService("orm");
        this.state = useState({
            productSearchQuery: "", // Initialize search query state
            selectedProduct: this.props.productList[0]?.id || null, // Default to first product ID
            reservedQty: 0,
            filteredProductList: this.props.productList || [], // Ensure it's an array
            selectedCustomer: this.props.customerList[0]?.id || null, // Default to first customer ID
            filteredCustomerList: this.props.customerList || [], // Ensure it's an array
        });
    }

  onSearchProduct(event) {
    const query = event.target.value.toLowerCase();
    this.state.productSearchQuery = query; // Update the search query in state
    const filteredProducts = this.props.productList.filter((product) =>
        product.display_name.toLowerCase().includes(query)
    );

    this.state.filteredProductList = filteredProducts; // Update the filtered product list

    // Set the default selected product to the first product in the filtered list
    if (filteredProducts.length > 0) {
        this.state.selectedProduct = filteredProducts[0].id;
        this.onProductChange(event)
    } else {
        this.state.selectedProduct = null; // Or any default value if no products match
    }
}

onSearchCustomer(event) {
    const query = event.target.value.toLowerCase();
    this.state.customerSearchQuery = query; // Update the search query in state
    const filteredCustomers = this.props.customerList.filter((customer) =>
        customer.name.toLowerCase().includes(query)
    );

    this.state.filteredCustomerList = filteredCustomers; // Update the filtered customer list

    // Set the default selected customer to the first customer in the filtered list
    if (filteredCustomers.length > 0) {
        this.state.selectedCustomer = filteredCustomers[0].id;
    } else {
        this.state.selectedCustomer = null; // Or any default value if no customers match
    }
}


    async onProductChange(event) {
    this.state.lastReservedRecord = false;
        this.state.selectedProduct = parseInt(event.target.value, 10);
        try {
            const [lastReservedRecord] = await this.orm.call(
                'pos.reserver.product.details', // The model name
                'search_read', // Method to fetch data
                [
                    [['product_id', '=', this.state.selectedProduct]], // Domain to filter by product
                    ['id', 'product_id', 'partner_id', 'reserver_qty', 'create_date'], // Fields to retrieve
                    0, 1, 'create_date desc', // Offset, limit, and order by clause
                ]
            );

            if (lastReservedRecord) {
//                console.log("Last Reserved Record:", lastReservedRecord);
                this.state.lastReservedRecord = lastReservedRecord;
                // Handle the fetched data (e.g., show it in the UI or perform further logic)
            } else {
//                console.log("No reserved record found for the selected product.");
                this.state.lastReservedRecord = false;
            }
        } catch (error) {
            console.error("Error fetching reserved record:", error);
            this.state.lastReservedRecord = false;
        }
    }

    filterCustomers(productId) {
        // Apply filtering logic for customers based on productId
        const filteredCustomers = this.props.customerList.filter((customer) => {
            // Replace this condition with your actual logic (e.g., checking related product or rules)
            return customer.related_products.includes(productId); // Example condition
        });

        this.state.filteredCustomerList = filteredCustomers;

        // Update selected customer to the first in the filtered list, or null if none match
        this.state.selectedCustomer = filteredCustomers.length > 0 ? filteredCustomers[0].id : null;
    }
    onCustomerChange(event) {
        this.state.selectedCustomer = parseInt(event.target.value, 10);
        // Do not reset selected product here, let it persist
    }
    

    onQtyChange(event) {
        const inputQty = parseFloat(event.target.value) || 0;

        if (inputQty < 0) {
            this.state.reservedQty = 0;
            alert("Quantity cannot be less than 0.");
        } else {
            this.state.reservedQty = inputQty;
        }
    }

    async confirmAction() {
        const product_id = parseInt(this.state.selectedProduct);
        const customer_id = parseInt(this.state.selectedCustomer);
        const quantity = this.state.reservedQty;
        const location_id = this.props.location_id;

        try {
            await this.orm.call("stock.quant", "update_available_quantity_public", [
                product_id,
                location_id,
                quantity,
                customer_id,
            ]);

            this.props.confirm({
                productId: product_id,
                customerId: customer_id,
                reservedQty: quantity,
            });

            this.closeDialog();
        } catch (error) {
            console.error("Error updating reserved quantity:", error);
            alert("An error occurred while updating the reserved quantity.");
        }
    }

    closeDialog() {
        if (this.props.close) {
            this.props.close();
        }
    }
}

ProductDialog.template = "product_reserve_unreserve_pos.CustomDialog";

ProductDialog.props = {
    title: { type: String, optional: true },
    body: { type: String, optional: true },
    location_id: { type: Number, optional: true },
    productList: { type: Array, element: Object, optional: false },
    customerList: { type: Array, element: Object, optional: false },
    confirm: { type: Function, optional: true },
    close: { type: Function, optional: true },
};
