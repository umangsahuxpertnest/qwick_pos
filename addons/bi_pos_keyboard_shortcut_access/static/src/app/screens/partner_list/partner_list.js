import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";
import { PartnerList } from "@point_of_sale/app/screens/partner_list/partner_list";

patch(PartnerList.prototype, {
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
                        if(screen.shortcut_screen_type = "client_screen"){
                            if(screen.key_string == event.key || screen.key_string.toLowerCase() == event.key){
                                if(screen.shortcut_screen_value_id.name == "Search Customer" && key_code == 70){
                                    setTimeout(function() {
                                        var activate = document.querySelector('.o_inactive_modal');
                                        var divInput = document.querySelector('.o_technical_modal .modal-dialog-centered .modal-content header.modal-header');
                                        if (!activate && divInput){
                                            var searchinput = divInput.querySelector('.input-container input')
                                            if (searchinput){
                                                searchinput.focus();
                                                searchinput.value = "";
                                            }
                                        }
                                    }, 5);
                                }else if(screen.shortcut_screen_value_id.name == "Create Customer" && key_code == 107){
                                    if (document.activeElement !== document.querySelector(':focus')) {
                                        setTimeout(function() {
                                            var createbutton = document.querySelector('.o_technical_modal .modal-dialog-centered .modal-content header.modal-header button.btn-primary');
                                            createbutton.click()
                                        }, 5);
                                    }
                                }else if(screen.shortcut_screen_value_id.name == "Save Customer" && key_code == 83){
                                    if (document.activeElement !== document.querySelector(':focus')) {
                                        setTimeout(function() {
                                            var savebutton = document.querySelectorAll('.o-overlay-item');
                                                if (savebutton.length > 1) {
                                                    var secondOverlayItem = savebutton[1];
                                                    var popoverDiv = secondOverlayItem.querySelector('.modal-content footer.modal-footer div.o_form_buttons_edit button.o_form_button_save');
                                                    // self.pos.showScreen('PaymentScreen')
                                                    popoverDiv.click();
                                                }
                                        }, 5);
                                    }
                                }else if(screen.shortcut_screen_value_id.name == "Edit Customer" && key_code == 69){
                                    if (document.activeElement !== document.querySelector(':focus')) {
                                        var editButton = document.querySelector("div.modal-dialog table.table-hover tr.partner-info td.edit-partner-button-cell button.unselect-tag");
                                        if (editButton) {
                                            var partnerNameInput = document.querySelector("div.modal-dialog table.table-hover tr.partner-info td.edit-partner-button-cell button.dropdown-toggle");
                                            if (partnerNameInput) {
                                                partnerNameInput.click();
                                                setTimeout(function() {
                                                    var edit_partner = document.querySelector(".o-overlay-container");
                                                    var overlayItems = document.querySelectorAll('.o-overlay-item');
                                                    if (overlayItems.length > 1) {
                                                        var secondOverlayItem = overlayItems[1];
                                                        var popoverDiv = secondOverlayItem.querySelector('.o_popover span.o-dropdown-item');
                                                        if (popoverDiv) {
                                                            popoverDiv.click();
                                                        }
                                                    }
                                                },2);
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
