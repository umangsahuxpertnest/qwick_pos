import { patch } from "@web/core/utils/patch";
import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { Component, useEffect, useRef, onMounted } from "@odoo/owl";
import { usePos } from "@point_of_sale/app/store/pos_hook";

patch(TicketScreen.prototype, {
    async setup() {
        super.setup(...arguments);
        this.pos = usePos();
        var self = this;
        var screen_string = "TicketScreen";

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
                        if(screen.key_string == event.key || screen.key_string.toLowerCase() == event.key){
                            if(screen.shortcut_screen_type = "order_screen"){

                                var ticketScreen = document.querySelector(".ticket-screen");

                                if (ticketScreen && ticketScreen.offsetParent !== null) {

                                    if(screen.shortcut_screen_value_id.name == "Search Order" && key_code == 70){
                                        if (document.activeElement !== document.querySelector(':focus')) {
                                            event.preventDefault();
                                            event.stopPropagation();
                                            var SearchElement = document.querySelector('.search input');
                                            SearchElement.focus();
                                        }
                                    }else if(screen.shortcut_screen_value_id.name == "Destory Current Order" && key_code == 46){
                                        var order = self.pos.selectedOrder
                                        if(order){
                                            self.delete_order(order)
                                        }
                                    }
                                }
                            }
                            if(screen.shortcut_screen_type = "all"){
                                if(screen_string == "TicketScreen"){
                                    if(screen.shortcut_screen_value_id.name == "Go to Previous Screen" && key_code == 27){
                                        self.pos.showScreen('ProductScreen')
                                    }                                           
                                }
                            }
                        }
                    })                       
                }
            }
        })
    },

    async delete_order(order) {
        const screen = order.get_screen_data();
        
        const orderIsDeleted = await this.pos.deleteOrders([order]);
        if (orderIsDeleted) {
            order.uiState.displayed = false;
            this.pos.afterOrderDeletion();
        }
    },
});
