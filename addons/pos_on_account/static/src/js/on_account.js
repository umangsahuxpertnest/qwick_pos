/** @odoo-module **/

import { registry } from '@web/core/registry';
import { OpeningControlPopup } from "@point_of_sale/app/store/opening_control_popup/opening_control_popup";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { _t } from '@web/core/l10n/translation';
import { patch } from "@web/core/utils/patch";
import { usePos } from '@point_of_sale/app/store/pos_hook';
import { useService } from "@web/core/utils/hooks";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { rpc } from "@web/core/network/rpc";
import { Component, useState, xml ,onMounted } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";


patch(PaymentScreen.prototype, {
    setup() {
        super.setup();
        this.pos = usePos();
        this.dialogService = useService("dialog");
        this.ui = useService("ui");
        this.orm = useService("orm");
        this.rpc = rpc;

    },
    addOrderOnAccount() {
        const self = this;
        const sale_order = {};
        const order = this.pos.get_order();
        const order_lines = order.get_orderlines();
        let flag_negative = false;
        for (const line of order_lines) {
            if (line.qty < 0) {
                flag_negative = true;
                break;
            }
        }

        if (flag_negative) {
            self.popup.alert({
                title: _t('Alert: Invalid Order'),
                body: _t('Negative Quantity is Not Allowed'),
            });
        } else if (order_lines.length === 0 || order.get_total_with_tax() <= 0) {
            this.dialogService.add(ConfirmationDialog, {
                title: _t('Please Add Some Order Lines'),
                body: _t('You need to add Order Lines before you can create an order.'),
                confirm: () => {
                    this.pos.showScreen('ProductScreen');
                },
            })
        }else if (!order.get_partner()) {
            this.dialogService.add(ConfirmationDialog, {
                title: _t('Please select the Customer'),
                body: _t('You need to select the customer before you can create an order on account.'),
                confirm: () => {
                this.pos.selectPartner();
                },
                cancel: () => { this.pos.showScreen('PaymentScreen')},
            })
        } else {
            sale_order.order_line = [];
            for (const line of order_lines) {
                if (line.qty > 0) {
                    sale_order.order_line.push([0, false, {
                        product_id: line.product_id.id,
                        product_uom_qty: line.qty
                    }]);
                }
            }
            sale_order.partner_id = order.get_partner().id;
            sale_order.create_from_pos = true;
            this.orm.call('sale.order', 'create_order_from_ui', [sale_order])
                .then((order_ref) => {
                    order_ref[1].forEach((item) => {
                        const found = order_lines.some(orderLine => {
                                if (orderLine.product_id._raw.id === item[2]['product_id']) {
                                    item[2]['product_name'] = orderLine.product_id._raw.display_name
                                }
                            });
                    });
                    self.pos.SalesOrder = self.pos.SalesOrder || [];
                    self.pos.SalesOrder.push({
                        order_ref: order_ref[0], // Sale Order Reference
                        order_lines: order_ref[1] // Order Lines
                    });
                    this.dialogService.add(SaleRefPopupWidget, {
                        body: _t('Sale Order Ref: ') + order_ref[0],
                        lineData: order_ref[1]
                    });
                })
                .catch((error) => {
                    console.error('Error creating order:', error);
                });
        }
    }
});
export class SaleRefPopupWidget extends Component {
    static template = 'SaleRefPopupWidget';
    static components = { Dialog };

    static props = {
        confirmText: { type: String, optional: true },
        cancelText: { type: String, optional: true },
        title: { type: String, optional: true },
        body: { type: String, optional: true },
        lineData: { type: Array, optional: true },
        close: { type: Function, optional: true },
    };

    setup() {
        super.setup();
        this.pos = usePos();
        this.pos_reference = this.props.ref || "";
    }

    _confirm() {
        this.pos.showScreen("ProductScreen");
        location.reload();
    }
}
registry.category('pos_screens').add('SaleRefPopupWidget', SaleRefPopupWidget);