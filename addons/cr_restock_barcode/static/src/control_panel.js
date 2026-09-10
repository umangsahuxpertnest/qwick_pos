/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";;
import { ControlPanel } from "@web/search/control_panel/control_panel";
import { isIosApp } from "@web/core/browser/feature_detection";
import { useService } from "@web/core/utils/hooks";
import { scanBarcode } from "@web/core/barcode/barcode_dialog";

const style = `
    .product-quantity-ch {
        width: 80px;
        text-align: center;
    }

    .popup-overlay {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-color: rgba(0, 0, 0, 0.5);
        z-index: 9999;
        display: flex;
        justify-content: center;
        align-items: center;
    }

    .popup-modal {
        background: white;
        border-radius: 8px;
        padding: 30px;
        width: 400px;
        max-height: 80vh;
        overflow-y: auto;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.2);
        text-align: center;
    }

    .product-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin: 10px 0;
        padding: 10px;
        border-bottom: 1px solid #ccc;
    }

    .popup-header h3 {
        margin-bottom: 20px;
    }

    .popup-footer {
        position: sticky;
        bottom: 0;
        background: white;
        padding: 10px;
        border-top: 1px solid #ccc;
        margin-top: 10px;
    }

    .popup-footer button {
        background-color: #28a745;
        color: white;
        border: none;
        padding: 10px 20px;
        cursor: pointer;
    }

    .popup-footer button:hover {
        background-color: #218838;
    }
`;

const styleSheet = document.createElement("style");
styleSheet.type = "text/css";
styleSheet.innerText = style;
document.head.appendChild(styleSheet);
let scannedBarcode = null;

patch(ControlPanel.prototype, {
    _isMobileDevice() {
        const isMobile = /Mobi|Android|iPhone|iPad|iPod|Windows Phone/i.test(navigator.userAgent);
        const isSmallScreen = window.innerWidth <= 1024;
        return isMobile || isSmallScreen || isIosApp();
    },
    setup() {
        super.setup();
        this.modelName = this.env.config ? this.env.config.actionName : "";
        this.viewType = this.env.config ? this.env.config.viewType : "";
        this.isProductKanban = this.modelName === "Products" && this.viewType === "kanban";
        this.isMobile = this._isMobileDevice();
        this.showProduct=this.isMobile && this.isProductKanban;

        this.isRestockTree = this.modelName === "Product Restock" && this.viewType === "list";
        this.showRestock=this.isMobile && this.isRestockTree;

        this.actionService = useService('action');
    },

    async onClickCustomButton() {

        try {
            scannedBarcode = await scanBarcode(this.env);
            this.sendBarcodeToController(scannedBarcode);
        } catch (err) {
            alert("Barcode scan failed: " + err.message);
        }
    },
    async sendBarcodeToController(barcode) {
    try {

        const url = '/restock/process_barcode';
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ barcode: barcode }),
        });
        const result = await response.json();

        const Res = result.result;
        const productIds = Res.product_ids;

        const action = {
                type: 'ir.actions.act_window',
                name: ' ',
                res_model: 'product.template',
                view_mode: 'kanban',
                views: [[false, 'kanban'],[false, 'list'],[false, 'activity'],[false, 'form']],  // Use False for default view ID
                domain: [['id', 'in', productIds]],
                target: 'current',
                context: {
                    default_view_mode: 'kanban'
                }
            };
        await this.actionService.doAction(action);

    } catch (error) {
        console.error(" Error applying custom filter:", error);
    }
},
        async onclickBarcode() {

        try {
            scannedBarcode = await scanBarcode(this.env);
            this.onBarcodeScanned(scannedBarcode);
        } catch (err) {
            alert("Barcode scan failed: " + err.message);
        }

    },
    async onBarcodeScanned(barcode) {
        const data = await this.getProductsFromBarcode(barcode);
        const products = data.products;
        if (products != 'undefind' && products.length === 1) {
            this.showQuantityPopup(products[0]);
        } else if (products != 'undefind' && products.length > 1) {
            this.showProductPopup(products);
        } else {
            alert("No products found for the scanned barcode.");
        }
        this.doNextScan();
    },
    showProductPopup(products) {
        const overlay = document.createElement('div');
        overlay.classList.add('popup-overlay');

        const modal = document.createElement('div');
        modal.classList.add('popup-modal');

        const popupContent = products.map(product => {
            return `
                <div class="product-item" id="product-${product.id}">
                    <span>${product.name}</span>
                    <input type="number" class="product-quantity" placeholder="Quantity" min="1" style="width: 70px; margin-left: 10px;">
                    <input type="checkbox" class="product-checkbox-ch" data-id="${product.id}" data-name="${product.name}">
                </div>
            `;
        }).join('');

        modal.innerHTML = `
            <div class="popup-header">
                <h3>Select Products and Enter Quantity</h3>
            </div>
            <div class="popup-body">
                ${popupContent}
            </div>
            <div class="popup-footer">
                <button id="add-selected-products">Add Selected</button>
                <button onclick="closePopup()">Close</button>
            </div>
        `;

        overlay.appendChild(modal);
        document.body.appendChild(overlay);

        window.closePopup = () => {
            document.body.removeChild(overlay);
        };

        document.getElementById('add-selected-products').onclick = async () => {
            this.selectedProducts = Array.from(modal.querySelectorAll('.product-checkbox-ch:checked')).map(checkbox => {
            const quantityInput = checkbox.closest('.product-item').querySelector('.product-quantity');
            const quantity = parseInt(quantityInput.value, 10);

            if (isNaN(quantity) || quantity <= 0) {
                throw new Error("Please provide a valid quantity for all selected products.");
            }

            return {
                id: checkbox.dataset.id,
                name: checkbox.dataset.name,
                quantity: quantity,
            };
        });

            try {
                await this.processProduct(this.selectedProducts);
                closePopup();
            } catch (err) {
                alert(err.message);
            }
        };
    },
    showQuantityPopup(product) {
        const overlay = document.createElement('div');
        overlay.classList.add('popup-overlay');

        const modal = document.createElement('div');
        modal.classList.add('popup-modal');

        modal.innerHTML = `
            <div class="popup-header">
                <h3>Enter Quantity</h3>
            </div>
            <div class="popup-body">
                <p>${product.name}</p>
                <input type="number" id="product-quantity" placeholder="Enter quantity"  style="width: 100%; padding: 10px; margin-top: 10px;">
            </div>
            <div class="popup-footer">
                <button id="confirm-quantity">Confirm</button>
                <button onclick="closePopup()">Cancel</button>
            </div>
        `;

        overlay.appendChild(modal);
        document.body.appendChild(overlay);

        window.closePopup = () => {
            document.body.removeChild(overlay);
        };

        document.getElementById('confirm-quantity').onclick = async () => {
            const quantity = parseInt(document.getElementById('product-quantity').value, 10);
            if (isNaN(quantity) || quantity <= 0) {
                alert("Please enter a valid quantity.");
                return;
            }
            this.selectedProducts= [{ id: product.id, name: product.name, quantity: quantity}]
            await this.processProduct(this.selectedProducts);
            closePopup();
        };
    },
    async getProductsFromBarcode(barcode) {
        try {
            const url = '/restock/product_barcode';
            const response = await fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ barcode: barcode }),
            });

            const data = await response.json();
            return data;
        } catch (err) {
            return [];
        }
    },
    async processProduct(selectedProductData) {

        try {
            const url = '/restock/process_product';
            const response = await fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(
                { selectedProductData:selectedProductData,barcode:scannedBarcode,record_id: this.recordId }),
            });
            const result = await response.json();
            if (result.status === 'success') {
                alert(`Success: ${result.message}`);
            } else {
                alert(`Error: ${result.message}`);
            }
        } catch (err) {
            alert("Failed to process the product. Please try again.");
        }
    },
    async doNextScan() {
        let error = null;
        let barcode = null;
        try {
            barcode = await scanBarcode(this.env);
        } catch (err) {
            error = err.message;
        }

        if (barcode) {
            await this.onBarcodeScanned(barcode);
            if ("vibrate" in window.navigator) {
                window.navigator.vibrate(100);
            }
        } else {
            alert(error || _t("Please, Scan again!"));
        }
    }
});