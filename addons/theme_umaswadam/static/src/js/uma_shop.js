/*
 * UmaPrasad theme: the promotion slider, the quantity selector and Add to cart on the shop cards.
 * Plain script, no dependencies. Runs only where the theme has set .o_uma_swadam on #wrapwrap.
 * Add to cart uses Odoo's own /shop/cart/update_json route, so the cart is the stock cart.
 */
(function () {
    "use strict";

    var MAX_QTY = 99;
    var SLIDE_MS = 6000;
    var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    function clampQty(value) {
        var qty = parseInt(value, 10);
        if (isNaN(qty) || qty < 1) {
            return 1;
        }
        return Math.min(qty, MAX_QTY);
    }

    // Screen-reader announcements (cart changes), kept off-screen.
    function announce(text) {
        var region = document.getElementById("uma-live-region");
        if (!region) {
            region = document.createElement("div");
            region.id = "uma-live-region";
            region.className = "visually-hidden";
            region.setAttribute("aria-live", "polite");
            document.body.appendChild(region);
        }
        region.textContent = text;
    }

    function formatAmount(amount, symbolSource) {
        var symbol = ((symbolSource.textContent || "").match(/^\s*([^\d\s.,-]+)/) || [])[1] || "";
        var number = Number(amount || 0).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
        });
        return (symbol ? symbol + " " : "") + number;
    }

    // Header count and total, from the cart route's response.
    function updateHeader(result) {
        var quantity = result.cart_quantity || 0;
        document.querySelectorAll(".my_cart_quantity").forEach(function (el) {
            el.textContent = quantity;
            el.classList.toggle("d-none", !quantity);
        });
        document.querySelectorAll(".uma-cart-total").forEach(function (el) {
            el.textContent = formatAmount(result.amount, el);
        });
    }

    function addToCart(button) {
        if (button.disabled) {
            return;
        }
        var actions = button.closest(".uma-card__actions");
        var input = actions && actions.querySelector(".uma-qty__input");
        var qty = clampQty(input ? input.value : 1);
        var label = button.getAttribute("data-uma-label") || button.textContent.trim();
        button.setAttribute("data-uma-label", label);
        button.disabled = true;

        var payload = {
            jsonrpc: "2.0",
            method: "call",
            params: {
                product_id: parseInt(button.getAttribute("data-uma-product-id"), 10),
                add_qty: qty,
                display: false,
            },
            id: Date.now(),
        };

        fetch("/shop/cart/update_json", {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        })
            .then(function (response) {
                return response.json();
            })
            .then(function (body) {
                if (body.error || !body.result) {
                    throw new Error((body.error && body.error.data && body.error.data.message) || "cart");
                }
                // The stock can run out, or be less than asked for, after the page was opened. Odoo then
                // answers with a warning and the quantity it really kept in the cart.
                var warning = (body.result.notification_info || {}).warning;
                if (!(body.result.quantity > 0)) {
                    button.textContent = "Out of stock";
                    announce(warning || "This product is out of stock");
                    return;
                }
                updateHeader(body.result);
                if (warning) {
                    button.textContent = "Only " + body.result.quantity + " available";
                    announce(warning);
                } else {
                    button.textContent = "Added to cart ✓";
                    announce(qty + (qty === 1 ? " item" : " items") + " added to your cart");
                }
                if (input) {
                    input.value = 1;
                }
            })
            .catch(function () {
                button.textContent = "Please try again";
                announce("The item could not be added to the cart");
            })
            .then(function () {
                window.setTimeout(function () {
                    button.textContent = label;
                    button.disabled = false;
                }, 1600);
            });
    }

    function stepQty(button) {
        var actions = button.closest(".uma-qty");
        var input = actions && actions.querySelector(".uma-qty__input");
        if (!input) {
            return;
        }
        var step = parseInt(button.getAttribute("data-uma-step"), 10) || 0;
        input.value = clampQty(parseInt(input.value, 10) + step);
    }

    // Wishlist count in the header. The wishlist module updates its own count only where its
    // markup is, so after a heart click this asks the same route the module uses and updates the badge.
    function refreshWishCount() {
        fetch("/shop/wishlist?count=1", { credentials: "same-origin" })
            .then(function (response) {
                return response.text();
            })
            .then(function (text) {
                var count = JSON.parse(text).length;
                document.querySelectorAll(".my_wish_quantity").forEach(function (el) {
                    el.textContent = count;
                    el.classList.toggle("d-none", !count);
                });
            })
            .catch(function () {});
    }

    // Quantity buttons and Add to cart, delegated so cards added later still work.
    document.addEventListener("click", function (event) {
        var step = event.target.closest(".uma-qty__btn");
        if (step) {
            event.preventDefault();
            stepQty(step);
            return;
        }
        var add = event.target.closest(".uma-add[data-uma-product-id]");
        if (add) {
            event.preventDefault();
            addToCart(add);
            return;
        }
        if (event.target.closest(".o_add_wishlist")) {
            window.setTimeout(refreshWishCount, 1200);
        }
    });

    // Enter in a quantity box adds the item. It must not submit the grid's form.
    document.addEventListener("keydown", function (event) {
        if (event.key !== "Enter" || !event.target.classList.contains("uma-qty__input")) {
            return;
        }
        event.preventDefault();
        var add = event.target.closest(".uma-card__actions").querySelector(".uma-add[data-uma-product-id]");
        if (add) {
            addToCart(add);
        }
    });

    document.addEventListener("change", function (event) {
        if (event.target.classList.contains("uma-qty__input")) {
            event.target.value = clampQty(event.target.value);
        }
    });

    // Promotion slider: arrows, dots, and a timer that pauses on hover and focus.
    function initSlider(root) {
        var slides = root.querySelectorAll(".uma-slide");
        var dots = root.querySelectorAll(".uma-slider__dot");
        if (slides.length < 2) {
            return;
        }
        var current = 0;
        var timer = null;
        var hovered = false;

        function show(index) {
            current = (index + slides.length) % slides.length;
            slides.forEach(function (slide, i) {
                var active = i === current;
                slide.classList.toggle("uma-slide--active", active);
                slide.setAttribute("aria-hidden", active ? "false" : "true");
            });
            dots.forEach(function (dot, i) {
                var active = i === current;
                dot.classList.toggle("uma-slider__dot--active", active);
                dot.setAttribute("aria-selected", active ? "true" : "false");
            });
        }

        function restart() {
            window.clearInterval(timer);
            if (!reduceMotion && !hovered) {
                timer = window.setInterval(function () {
                    show(current + 1);
                }, SLIDE_MS);
            }
        }

        var prev = root.querySelector(".uma-slider__btn--prev");
        var next = root.querySelector(".uma-slider__btn--next");
        if (prev) {
            prev.addEventListener("click", function () {
                show(current - 1);
                restart();
            });
        }
        if (next) {
            next.addEventListener("click", function () {
                show(current + 1);
                restart();
            });
        }
        dots.forEach(function (dot, i) {
            dot.addEventListener("click", function () {
                show(i);
                restart();
            });
        });
        root.addEventListener("mouseenter", function () {
            hovered = true;
            restart();
        });
        root.addEventListener("mouseleave", function () {
            hovered = false;
            restart();
        });
        root.addEventListener("focusin", function () {
            hovered = true;
            restart();
        });
        root.addEventListener("focusout", function () {
            hovered = false;
            restart();
        });
        show(0);
        restart();
    }

    // Customer video reviews on the landing: the arrows show only when the row is wider than the
    // screen. Scrolling and click-to-play are handled by umaswadam_reviews' script.
    function initVideoRow(section) {
        var track = section.querySelector(".uma-videos__track");
        var arrows = section.querySelectorAll("[data-uma-scroll]");
        if (!track || !arrows.length) {
            return;
        }
        function sync() {
            var scrollable = track.scrollWidth > track.clientWidth + 4;
            arrows.forEach(function (arrow) {
                arrow.hidden = !scrollable;
            });
        }
        sync();
        window.addEventListener("resize", sync);
    }

    function init() {
        var wrap = document.getElementById("wrapwrap");
        if (!wrap || !wrap.classList.contains("o_uma_swadam")) {
            return;
        }
        document.querySelectorAll("[data-uma-slider]").forEach(initSlider);
        document.querySelectorAll(".uma-home-videos").forEach(initVideoRow);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
