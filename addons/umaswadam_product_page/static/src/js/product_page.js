/*
 * UmaPrasad product page: the pincode delivery check, full screen photos, the mobile add to cart bar,
 * links that open a tab, and the "You may also like" arrows. Plain script, no dependencies.
 * Runs only where the theme has set .o_uma_swadam on #wrapwrap. Add to cart and the photo carousel are core's.
 */
(function () {
    "use strict";

    var PINCODE = /^[1-9][0-9]{5}$/;
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // Delivery card: check a pincode with the server, show the charge and the expected date, and mark the zone.
    function initPincode() {
        var form = document.querySelector("[data-uma-pincode]");
        if (!form) {
            return;
        }
        var input = form.querySelector("input[name=pincode]");
        var button = form.querySelector("button[type=submit]");
        var message = form.querySelector(".uma-pincode__message");
        var card = form.closest(".uma-delivery-card");
        var productId = parseInt(form.getAttribute("data-uma-product-id"), 10);

        function report(text, tone) {
            message.textContent = text;
            message.className = "uma-pincode__message" + (tone ? " uma-pincode__message--" + tone : "");
        }

        function markZone(zone) {
            if (!card) {
                return;
            }
            card.querySelectorAll("tr[data-zone]").forEach(function (row) {
                row.classList.toggle("uma-zone--match", !!zone && row.getAttribute("data-zone") === zone);
            });
        }

        form.addEventListener("submit", function (event) {
            event.preventDefault();
            var pincode = input.value.trim();
            if (!PINCODE.test(pincode)) {
                input.setAttribute("aria-invalid", "true");
                report("Enter a 6-digit pincode.", "error");
                input.focus();
                return;
            }
            input.removeAttribute("aria-invalid");
            button.disabled = true;
            report("Checking the pincode…", "");

            fetch("/uma/delivery/check", {
                method: "POST",
                credentials: "same-origin",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    jsonrpc: "2.0",
                    method: "call",
                    params: { product_id: productId, pincode: pincode },
                    id: Date.now(),
                }),
            })
                .then(function (response) {
                    return response.json();
                })
                .then(function (body) {
                    if (body.error || !body.result) {
                        throw new Error("delivery check");
                    }
                    var result = body.result;
                    var ok = result.status === "ok";
                    report(result.message, ok ? "ok" : "error");
                    markZone(ok ? result.zone : null);
                })
                .catch(function () {
                    report("We could not check this pincode just now. Please try again.", "error");
                    markZone(null);
                })
                .then(function () {
                    button.disabled = false;
                });
        });
    }

    // Full screen photos: the carousel's photos one after another, with arrows, a counter, and the keyboard.
    function initLightbox() {
        var trigger = document.querySelector("[data-uma-fullscreen]");
        var carousel = document.getElementById("o-carousel-product");
        if (!trigger || !carousel) {
            return;
        }
        var photos = Array.prototype.slice.call(carousel.querySelectorAll(".carousel-item img"));
        if (!photos.length) {
            trigger.hidden = true;
            return;
        }

        var overlay = null;
        var image = null;
        var count = null;
        var index = 0;
        var lastFocus = null;

        function source(img) {
            return img.getAttribute("data-zoom-image") || img.getAttribute("src");
        }

        function show(next) {
            index = (next + photos.length) % photos.length;
            image.src = source(photos[index]);
            image.alt = photos[index].getAttribute("alt") || "";
            count.textContent = (index + 1) + " / " + photos.length;
        }

        function close() {
            if (!overlay || overlay.hidden) {
                return;
            }
            overlay.hidden = true;
            document.body.style.overflow = "";
            if (lastFocus && lastFocus.focus) {
                lastFocus.focus();
            }
        }

        function open() {
            var active = carousel.querySelector(".carousel-item.active img");
            lastFocus = document.activeElement;
            show(Math.max(0, photos.indexOf(active)));
            overlay.hidden = false;
            document.body.style.overflow = "hidden";
            overlay.querySelector(".uma-lightbox__close").focus();
        }

        function build() {
            overlay = document.createElement("div");
            overlay.className = "uma-lightbox";
            overlay.setAttribute("role", "dialog");
            overlay.setAttribute("aria-modal", "true");
            overlay.setAttribute("aria-label", "Product photos");
            overlay.hidden = true;
            overlay.innerHTML =
                '<span class="uma-lightbox__count" aria-live="polite"></span>' +
                '<button type="button" class="uma-lightbox__close" aria-label="Close photos">&times;</button>' +
                '<button type="button" class="uma-lightbox__prev" aria-label="Previous photo">' +
                '<i class="fa fa-chevron-left" aria-hidden="true"></i></button>' +
                '<img alt="" draggable="false"/>' +
                '<button type="button" class="uma-lightbox__next" aria-label="Next photo">' +
                '<i class="fa fa-chevron-right" aria-hidden="true"></i></button>';
            document.body.appendChild(overlay);
            image = overlay.querySelector("img");
            count = overlay.querySelector(".uma-lightbox__count");
            if (photos.length < 2) {
                overlay.querySelector(".uma-lightbox__prev").hidden = true;
                overlay.querySelector(".uma-lightbox__next").hidden = true;
            }
            overlay.addEventListener("click", function (event) {
                if (event.target === overlay) {
                    close();
                } else if (event.target.closest(".uma-lightbox__close")) {
                    close();
                } else if (event.target.closest(".uma-lightbox__prev")) {
                    show(index - 1);
                } else if (event.target.closest(".uma-lightbox__next")) {
                    show(index + 1);
                }
            });
        }

        build();
        trigger.addEventListener("click", open);

        document.addEventListener("keydown", function (event) {
            if (!overlay || overlay.hidden) {
                return;
            }
            if (event.key === "Escape") {
                close();
            } else if (event.key === "ArrowLeft") {
                show(index - 1);
            } else if (event.key === "ArrowRight") {
                show(index + 1);
            } else if (event.key === "Tab") {
                // Keep the focus inside the dialog while it is open.
                var buttons = overlay.querySelectorAll("button:not([hidden])");
                var first = buttons[0];
                var last = buttons[buttons.length - 1];
                if (event.shiftKey && document.activeElement === first) {
                    event.preventDefault();
                    last.focus();
                } else if (!event.shiftKey && document.activeElement === last) {
                    event.preventDefault();
                    first.focus();
                }
            }
        });
    }

    // Mobile bar: shown while the form's own Add to cart is off screen. It presses that button, so the
    // quantity and the chosen pack are the ones the form uses.
    function initStickyCta() {
        var bar = document.getElementById("uma_sticky_cta");
        var main = document.getElementById("add_to_cart");
        if (!bar || !main) {
            return;
        }
        var priceOut = bar.querySelector("[data-uma-sticky-price]");
        var priceSource = document.querySelector("#product_details .oe_price");

        function syncPrice() {
            if (priceSource && priceOut) {
                priceOut.textContent = priceSource.textContent.trim();
            }
        }

        bar.querySelector("[data-uma-sticky-add]").addEventListener("click", function () {
            main.click();
        });

        if (!("IntersectionObserver" in window)) {
            return;
        }
        var observer = new IntersectionObserver(function (entries) {
            var entry = entries[entries.length - 1];
            var available = main.offsetParent !== null;
            bar.hidden = entry.isIntersecting || !available;
            if (!bar.hidden) {
                syncPrice();
            }
        });
        observer.observe(main);

        if (priceSource && "MutationObserver" in window) {
            new MutationObserver(syncPrice).observe(priceSource, { childList: true, characterData: true, subtree: true });
        }
    }

    // Tabs: a link such as "Video reviews" under the price opens its tab and scrolls to the tabs.
    function openPane(paneId) {
        var button = document.querySelector('[data-bs-target="#' + paneId + '"]');
        if (!button) {
            return false;
        }
        button.click();
        return true;
    }

    function initTabLinks() {
        document.addEventListener("click", function (event) {
            var link = event.target.closest("[data-uma-open-tab]");
            if (!link) {
                return;
            }
            event.preventDefault();
            if (openPane(link.getAttribute("data-uma-open-tab"))) {
                var tabs = document.getElementById("product_full_description");
                if (tabs) {
                    tabs.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
                }
            }
        });
        if (/^#uma-pane-/.test(window.location.hash)) {
            openPane(window.location.hash.slice(1));
        }
    }

    // You may also like: the arrows scroll the rail by most of its width.
    function initRail() {
        document.addEventListener("click", function (event) {
            var step = event.target.closest("[data-uma-rail-step]");
            if (!step) {
                return;
            }
            var section = step.closest("#uma_related_products");
            var rail = section && section.querySelector("[data-uma-rail]");
            if (!rail) {
                return;
            }
            var direction = parseInt(step.getAttribute("data-uma-rail-step"), 10) || 1;
            rail.scrollBy({ left: direction * rail.clientWidth * 0.8, behavior: reduceMotion ? "auto" : "smooth" });
        });
    }

    function init() {
        var wrap = document.getElementById("wrapwrap");
        if (!wrap || !wrap.classList.contains("o_uma_swadam") || !document.querySelector(".o_wsale_product_page")) {
            return;
        }
        initPincode();
        initLightbox();
        initStickyCta();
        initTabLinks();
        initRail();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
