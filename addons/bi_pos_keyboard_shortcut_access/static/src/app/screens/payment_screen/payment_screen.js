import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";
import { usePos } from "@point_of_sale/app/store/pos_hook";

patch(PaymentScreen.prototype, {
	setup() {
		super.setup(...arguments);
		this.pos = usePos();
		var self = this;
		var screen_string = "PaymentScreen";
		// document.addEventListener("DOMContentLoaded", function () {
			var selectedPaymentIndex = 0;
			function highlightSelectedPayment() {
				const demo = document.getElementsByClassName("paymentline");
				const paymentLines = document.querySelectorAll('.paymentline');
				paymentLines.forEach(function(paymentLine) {
					paymentLine.classList.remove('selected', 'bg-200', 'bg-view');
				});
				if (selectedPaymentIndex >= 0 && selectedPaymentIndex < paymentLines.length) {
					paymentLines[selectedPaymentIndex].classList.add('selected', 'bg-200', 'bg-view');
				}
			}

			document.addEventListener("keydown", function (event) {
				var key_code = event.keyCode
				var config = self.pos.config
				var shortcut_screens = []
				var shortcut_screens_payment = []

				if(config.enable_keyboard_shortcut){
					if(config.raw.shortcut_screen_ids.length > 0 && screen_string == "PaymentScreen"){
						if (config.raw.payment_shortcut_screen_ids.length > 0){
							self.pos.pos_payment_method_shortcut_screen.forEach(function(pos) {
								if (config.raw.payment_shortcut_screen_ids.includes(pos.raw.id)){
									shortcut_screens_payment.push(pos.raw)
								}
							})
							shortcut_screens_payment.forEach(function(screen,s1) {
								if(screen.key_string == event.key || screen.key_string.toLowerCase() == event.key){
									if(screen.payment_shortcut_screen_type = "payment_screen"){
										if (self.pos.mainScreen.component.name == "PaymentScreen"){
											if(key_code == 17 || key_code == 66 || key_code == 65){
												setTimeout(function() {
													if (document.activeElement !== document.querySelector(':focus')) {
														var payment_method = self.pos.models['pos.payment.method'].getBy('id', screen.payment_method_id);
                                                        if (payment_method && !self.currentOrder.finalized) {
                                                            self.addNewPaymentLine(payment_method);
}

													}
												}, 5);
											}
										}
									}
								}
							})
						}

						self.pos.pos_shortcut_screen.forEach(function(pos) {
							if (config.raw.shortcut_screen_ids.includes(pos.id)){
								shortcut_screens.push(pos)
							}
						})

						shortcut_screens.forEach(function(screen) {
							if(screen.key_string == event.key || screen.key_string.toLowerCase() == event.key){
								if(screen.shortcut_screen_type = "payment_screen"){
									if(screen.shortcut_screen_value_id.name == "Validate Order" && key_code == 86){
										if (document.activeElement !== document.querySelector(':focus')) {
											if (document.querySelector(".payment-screen") && window.getComputedStyle(document.querySelector(".payment-screen")).display !== "none") {
												var nextButton = document.querySelector(".next.highlight");
												if (nextButton) {
													var highlightedButton = document.querySelector(".next.validation.highlight");
													if (highlightedButton) {
														highlightedButton.click();
													}
												}
											}

										}
									}else if(screen.shortcut_screen_value_id.name == "Delete paymentline" && key_code == 46){

										setTimeout(function () {

											var selected = document.querySelector('.paymentline.selected');

											if (selected) {
												var paymentLinesContainer = document.querySelector('.paymentlines');

												var nextPaymentLine = selected.nextElementSibling;
												var previousPaymentLine = selected.previousElementSibling;

											}

										}, 200);

									}else if(screen.shortcut_screen_value_id.name == "Select up paymentline" && key_code == 38){
										selectedPaymentIndex = Math.max(0, selectedPaymentIndex - 1);
										highlightSelectedPayment();

									}else if(screen.shortcut_screen_value_id.name == "Select down paymentline" && key_code == 40){
										var paymentLines = document.querySelectorAll('.paymentline');
										selectedPaymentIndex = Math.min(paymentLines.length - 1, selectedPaymentIndex + 1);
										highlightSelectedPayment();

									}else if(screen.shortcut_screen_value_id.name == "+10" && key_code == 121){
										document.querySelectorAll('.test1').forEach(function(mode) {
											if (mode.getAttribute('data-id') === '+10') {
												mode.click();
											}
										});

									}else if(screen.shortcut_screen_value_id.name == "+20" && key_code == 113){
										document.querySelectorAll('.test1').forEach(function(mode) {
											if (mode.getAttribute('data-id') === '+20') {
												mode.click();
											}
										});

									}else if(screen.shortcut_screen_value_id.name == "+50" && key_code == 114){
										document.querySelectorAll('.test1').forEach(function(mode) {
											if (mode.getAttribute('data-id') === '+50') {
												mode.click();
											}
										});
									}
								}
								if(screen.shortcut_screen_type = "all"){
									if(screen.shortcut_screen_value_id.name == "Go to Previous Screen" && key_code == 27){
										var partnerButton = document.querySelector('.o_technical_modal .modal-dialog-centered');
										if (partnerButton){
											var footer = document.querySelector("footer.modal-footer div.flex-wrap button.o-default-button");
											footer.click()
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
								if(screen.shortcut_screen_type = "order_screen"){
									if(screen.shortcut_screen_value_id.name == "Go to Order Screen" && key_code == 71){
										if (document.activeElement !== document.querySelector(':focus')) {
											var paymentScreen = document.querySelector(".payment-screen");
										    if (paymentScreen && paymentScreen.offsetParent !== null) {
										        var navbarButton = document.querySelector("div.navbar-button");
										        var ticketButton = document.querySelector("li.ticket-button");

										        if (navbarButton) {
										            navbarButton.click();
										        }

										        if (ticketButton) {
										            ticketButton.click();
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
			highlightSelectedPayment();
		// })
	}
});
