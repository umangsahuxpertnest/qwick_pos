import { Numpad } from "@point_of_sale/app/generic_components/numpad/numpad";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { _t } from "@web/core/l10n/translation";

patch(Numpad.prototype, {
    setup() {
        super.setup(...arguments);
        var self = this;
        var screen_string = "NumpadWidget"
        this.pos = usePos();
        document.addEventListener("keydown", (ev) => {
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
                        if(screen.key_string == event.key || screen.key_string.toLowerCase() == event.key){
                            if(screen.shortcut_screen_type = "product_screen"){
                                if (document.activeElement !== document.querySelector(':focus')) {
                                    event.preventDefault();
                                    event.stopPropagation();
                                    if(screen.shortcut_screen_value_id.name == "Select Quantity Mode" && key_code == 81){
                                        self.pos.numpadMode = 'quantity';
                                    }else if(screen.shortcut_screen_value_id.name == "Select Discount Mode" && key_code == 68){
                                        self.pos.numpadMode = 'discount';
                                    }else if(screen.shortcut_screen_value_id.name == "Select Price Mode" && key_code == 82){
                                        self.pos.numpadMode = 'price';
                                    }
                                }
                            }
                            if(screen.shortcut_screen_type = "all"){
                                if(screen_string == "NumpadWidget"){
                                    if(screen.shortcut_screen_value_id.name == "Go To Customer Screen" && key_code == 67){
                                        if (document.activeElement !== document.querySelector(':focus')) {
                                            event.preventDefault();
                                            event.stopPropagation();
                                            setTimeout(function() {
                                                var productScreen = document.querySelector(".product-screen");
                                                var model = document.querySelector('.o_technical_modal .modal-dialog-centered');
                                                var partnerButton = document.querySelector("button.set-partner");
                                                if (! model){
                                                    if (productScreen) {
                                                        // if (productScreen.offsetWidth > 0 && productScreen.offsetHeight > 0) {
                                                        partnerButton.click();
                                                    // }
                                                    }
                                                }
                                            }, 5)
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
