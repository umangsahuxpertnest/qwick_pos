import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { _t } from "@web/core/l10n/translation";

patch(ProductScreen.prototype, {
    setup() {
        super.setup(...arguments);
        var self = this;
        this.pos = usePos();

        document.addEventListener("keydown", function (event) {
            var key_code = event.keyCode
            var config = self.pos.config
            var shortcut_screens = []

            var order = self.pos.get_order();
            if (!order) {
                return;
            }
            var orderlines = order.get_orderlines();
            if(config.enable_keyboard_shortcut){
                if(config.shortcut_screen_ids.length > 0){
                     self.pos.pos_shortcut_screen.forEach(function(pos) {
                        if (config.raw.shortcut_screen_ids.includes(pos.id)){
                            shortcut_screens.push(pos)
                        } 
                    })
                    shortcut_screens.forEach(function(screen) {
                        if(screen.key_string == event.key || screen.key_string.toLowerCase() == event.key){
                            if(screen.shortcut_screen_type = "product_screen"){
                                var element = document.querySelector('.product-screen');
                                if(element && window.getComputedStyle(element).display !== 'none'){
                                    if(screen.shortcut_screen_value_id.name == "Go To Payment Screen" && key_code == 80){
                                        if (document.activeElement !== document.querySelector(':focus')) {
                                            self.pos.pay();
                                        }
                                    }else if(screen.shortcut_screen_value_id.name == "Search Product" && key_code == 70){
                                        if (document.activeElement !== document.querySelector(':focus')) {
                                            setTimeout(function() {
                                                var inputElement = document.querySelector('.input-container input');
                                                inputElement.focus();
                                                inputElement.value = "";
                                            }, 5);
                                        }
                                    }else if(screen.shortcut_screen_value_id.name == "Select Up OrderLine" && key_code == 38){

                                        var selectedItem = document.querySelector('div.product-screen div.leftpane div.order-container li.selected');
                                        var prevItem = selectedItem ? selectedItem.previousElementSibling : null;
                                        if (prevItem && prevItem.classList.contains('orderline')) {
                                            prevItem.click();
                                        }

                                    }else if(screen.shortcut_screen_value_id.name == "Select Down OrderLine" && key_code == 40){
                                        
                                        var selectedItem = document.querySelector('div.product-screen div.leftpane div.order-container li.selected');
                                        var nextItem = selectedItem ? selectedItem.nextElementSibling : null;
                                        if (nextItem && nextItem.classList.contains('orderline')) {
                                            nextItem.click();
                                        }

                                    }                                           
                                }
                            }
                            if(screen.shortcut_screen_type = "order_screen"){
                                if(screen.shortcut_screen_value_id.name == "Go to Order Screen" && key_code == 71){
                                    if (document.activeElement !== document.querySelector(':focus')) {
                                        var productScreen = document.querySelector('.product-screen');
                                        if (productScreen && window.getComputedStyle(productScreen).display !== 'none') {
                                            event.preventDefault();
                                            event.stopPropagation();   
                                            var navbarButton = document.querySelector('button.dropdown-toggle');
                                            if (navbarButton) {
                                                navbarButton.click();
                                            }

                                            var ticketButton = document.querySelector('span.rounded-pill');
                                            if (ticketButton) {
                                                ticketButton.click();
                                            }
                                        }
                                    }
                                }
                            }
                            if(screen.shortcut_screen_type = "all"){                                        
                                if(screen.shortcut_screen_value_id.name == "Go to Previous Screen" && key_code == 27){
                                    var partnerButton = document.querySelector('.o_technical_modal .modal-dialog-centered');
                                    if (partnerButton){
                                        var footer = document.querySelector("footer.modal-footer div.flex-wrap button.o-default-button");
                                        if (footer){
                                            footer.click()
                                        }
                                    }else{
                                        self.pos.showScreen('ProductScreen')
                                    }
                                }
                                else if(screen.shortcut_screen_value_id.name == "Go To Customer Screen" && key_code == 67){
                                    if (document.activeElement !== document.querySelector(':focus')) {
                                        event.preventDefault();
                                        event.stopPropagation();
                                        var productScreen = document.querySelector(".payment-screen");
                                        var partnerButton = document.querySelector("button.partner-button");
                                        var model = document.querySelector('.o_technical_modal .modal-dialog-centered');
                                        if (!model){
                                            if (productScreen) {
                                                partnerButton.click();
                                            }
                                        }
                                    }
                                }                                            
                            }
                        }
                    })                          
                }
            }
        })
    },
});
