/** @odoo-module **/
import { Component, useState, xml ,onMounted } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { Dialog } from "@web/core/dialog/dialog";
import { SelectionPopup } from "@point_of_sale/app/utils/input_popups/selection_popup";
import { OrderlineNoteButton } from "@point_of_sale/app/screens/product_screen/control_buttons/customer_note_button/customer_note_button";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { SearchBar } from "@web/search/search_bar/search_bar";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { makeAwaitable } from "@point_of_sale/app/store/make_awaitable_dialog";
import { SelectPartnerButton } from "@point_of_sale/app/screens/product_screen/control_buttons/select_partner_button/select_partner_button";
import { patch } from "@web/core/utils/patch";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";


patch(PosStore.prototype, {
    async processServerData() {
        const pushed = await super.processServerData();
        this.SalesOrder = this.models["sale.order"].getAll();
        this.addOrders(this.SalesOrder);
        return pushed;
    },
    addOrders(sale_orders) {
        const orders = {};
        for (const order of sale_orders) {
            orders[order.id] = order;
        }
        this.sale_orders = orders;
        this.order = [...sale_orders];
    }
    });

patch(ControlButtons.prototype, {
    defaultProps: {
        showRemainingButtons: false,
    },
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        this.ui = useState(useService("ui"));
        this.dialog = useService("dialog");
        this.notification = useService("notification");
    },
    onAccountClick() {
        if (this.pos.get_order().get_orderlines().length === 0) {
            this.pos.showScreen('OnAccountOrdersWidget');
        } else {
            this.env.services.dialog.add(ConfirmationDialog, {
                title: _t('Process Only one operation at a time'),
                body: _t('Process the current order first'),
            });
        }
    },
    getControlButtons() {
        const buttons = this._super();
        buttons.push({
            name: "onAccount",
            label: "On Account",
            className: "btn btn-secondary btn-lg py-5",
            onClick: this.onAccountClick.bind(this),
        });
        return buttons;
    },
});


export class OnAccountOrdersWidget extends Component {
    static template = "OnAccountOrdersWidget";
    static props = {};
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialogService = useService("dialog");
        this.orm = useService("orm");
        this._onFilterSelected;
        this._onSearch;
        this._onAccountButton;
        this.ui = useState(useService("ui"));
        this._state = this.pos.ticketScreenState;
        const defaultUIState = this.props.reuseSavedUIState
            ? this._state.ui
            : {
                  selectedSyncedOrderId: null,
                  searchDetails: {},
                  filter: null,
                  selectedOrderlineIds: {},
              };
        this._state.ui = this._state.ui || {};
        Object.assign(this._state.ui, defaultUIState, this.props.ui || {});

        onMounted(this.onMounted);
    }

    onMounted() {
        var self = this;
        var search_timeout = null;
    }

    back() {
        this.close();
    }
    close()
    {
        this.pos.showScreen('ProductScreen');
    }
    reload() {
        window.location.reload();
    }

    async _onAccountButton({ detail: clickedOrder }) {
        try {
        const result = await this.orm.call('sale.order', 'get_sale_order_lines', [clickedOrder.id]);
        this.popup.add(OrderAddOnAccountWidget, {
            ref: clickedOrder.id,
            lines: result[0],
        });
    } catch (error) {
        console.error('Error fetching order lines:', error);
    }
        return;
    }

    getOrdersList() {
        const loadedData = this.orm.call("pos.session", "load_pos_data", [
            [odoo.pos_session_id],
        ]).then((Data) => {
        this.orders = Data;
        return Data
        })
        return loadedData
    }
    async example() {
    const orders = await this.getOrdersList();
//    div = document.getElementById('order-row');
    orders.sale_order.forEach(function (item) {

      const th = `
        <div class="order-row">
            <!-- Order Name -->
            <div class="col">
                <span>${item.name}</span>
            </div>

            <!-- Partner Name -->
            <div class="col">
                <span>${item.partner_id[1]}</span>
            </div>

            <!-- Order Date -->
            <div class="col wide">
                <span>${item.date_order}</span>
            </div>

            <!-- Total Amount -->
            <div class="col">
                <span>${item.amount_total}</span>
            </div>
            <button class="order-button btn btn-primary"
                                                    t-on-click="() => this._onAccountButton({ detail: item })"
                                                    t-att-data-id='${item.id}'
                                            >
                                                On Account
                                            </button>
        `;
     document.getElementById('order-row').insertAdjacentHTML('beforeend',th);
    })
    document.querySelectorAll('.order-button').forEach(button => {
        button.addEventListener('click', async (event) => {
            const clickedOrderId = event.target.getAttribute('t-att-data-id');
            const clickedOrder = orders.sale_order.find(order => order.id === clickedOrderId);
            try {
                const result = await this.orm.call('sale.order', 'get_sale_order_lines', [clickedOrderId]);
                this.dialogService.add(OrderAddOnAccountWidget, {
                            body: 'Add On Account Product',
                            lineData: result[0],
                });
            } catch (error) {
                console.error('Error fetching order lines:', error);
            }
        });
    });
    this.pos.SalesOrder = orders.sale_order
    return orders.sale_order
    }

    async _onFilterSelected(event) {
        this._state.ui.filter = event.detail.filter;
        this.render();
    }

    _getOrderListItems() {
        return this.pos.SalesOrder;
    }

    _getSearchFields() {
        var fields = {
            ORDER: {
                repr: (order) => order.name,
                displayName: _t('Order Ref'),
                modelField: 'name',
            },
            CUSTOMER: {
                repr: (order) => order.partner_id[1],
                displayName: _t('Customer'),
                modelField: 'partner_id.display_name',
            },
        };
        return fields;
    }

    async _onSearch(event) {
        Object.assign(this._state.ui.searchDetails, event.detail);
        this.render();
    }

    getSearchBarConfig() {
        return {
            searchFields: new Map(
                Object.entries(this._getSearchFields()).map(([key, val]) => [key, val.displayName])
            ),
            filter: { show: false, options: [] },
        };
    }

    _getScreenToStatusMap() {
        return {
            ProductScreen: 'ONGOING',
            PaymentScreen: 'PAYMENT',
            ReceiptScreen: 'RECEIPT',
        };
    }
}

registry.category("pos_screens").add("OnAccountOrdersWidget", OnAccountOrdersWidget);

export class OrderAddOnAccountWidget extends Component {
    static template = 'OrderAddOnAccountWidget';
    static components = { Dialog };
    static defaultProps = {
        confirmText: 'Order',
        cancelText: 'Cancel',
        title: 'Warning',
        body: '',
    };

    setup() {
        super.setup();
        this.pos = usePos();
        this.pos_reference = this.props.ref || "";

    }

    click_confirm() {
        const myTable = document.getElementById('order-list').tBodies[0];
        if (!myTable) {
            console.error("Table with id 'order-list' not found.");
            return;
        }
        for (let r = 0, n = myTable.rows.length; r < n; r++) {
            const row = myTable.rows[r];
            const on_account_qty = row.cells[3].firstElementChild.value;
            const productId = row.cells[3].firstElementChild.getAttribute('data-id');
            const productTmpId = row.cells[3].firstElementChild.getAttribute('data-product-tmpl-id');
            if (on_account_qty > 0) {
                let product = this.pos.models["product.product"]?.getBy("id",productId);
                if (!product) continue;
                this.pos.addLineToCurrentOrder({'product_id':product});
                const sale_orders = this.pos.SalesOrder;
                let sale_order = null;

                for (let o = 0, len = Math.min(sale_orders.length, 1000); o < len; o++) {
                    if (sale_orders[o] ) {
                        sale_order = sale_orders[o];
                        break;
                    }
                }
                if (sale_order) {
                    const partner = (sale_order.partner_id[0]);
                    if (partner) {
                        this.pos.get_order().set_partner(partner);
                    } else {
                        console.error(`Partner with id ${sale_order.partner_id[0]} not found.`);
                    }
                } else {
                    console.error(`Sale order with reference ${this.pos_reference} not found.`);
                }
            }
        }
        this.env.dialogData.close()
        this.pos.showScreen("ProductScreen");
    }
    click_cancel() {
        this.pos.showScreen('OnAccountOrdersWidget');
    }
}
registry.category('pos_screens').add('OrderAddOnAccountWidget', OrderAddOnAccountWidget);