import { patch } from "@web/core/utils/patch";
import { ReceiptScreen } from "@point_of_sale/app/screens/receipt_screen/receipt_screen";
import { Component, useEffect, useRef, onMounted } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";

patch(ReceiptScreen.prototype, {
    setup() {
        super.setup(...arguments);
        this.pos = usePos();
        var self = this;

        document.addEventListener("keydown", function (event) {
            var key_code = event.keyCode
            var config = self.pos.config
            var shortcut_screens = []

            if(config.enable_keyboard_shortcut){
                if(config.shortcut_screen_ids.length > 0){
                    self.pos.pos_shortcut_screen.forEach(function(pos) {
                        if (config.raw.shortcut_screen_ids.includes(pos.id)){
                            shortcut_screens.push(pos)
                        } 
                    })
                    shortcut_screens.forEach(function(screen) {
                        if(screen.shortcut_screen_type = "receipt_screen"){
                            if(screen.key_string == event.key || screen.key_string.toLowerCase() == event.key){
                                if(screen.shortcut_screen_value_id.name == "Next Order" && key_code == 78){
                                    if (document.activeElement !== document.querySelector(':focus')) {
                                        event.preventDefault();
                                        event.stopPropagation();
                                        if (document.querySelector(".receipt-screen") && document.querySelector(".receipt-screen").offsetParent !== null) {
                                            if (document.querySelector(".next") && document.querySelector(".next").classList.contains("highlight")) {
                                                const nextElement = document.querySelector(".next.validation.highlight");
                                                if (nextElement) {
                                                    nextElement.click();
                                                }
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
