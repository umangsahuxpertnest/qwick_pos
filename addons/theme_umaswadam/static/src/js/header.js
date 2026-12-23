/*
 * UmaSwadam theme: compact the sticky header once the page has scrolled.
 * Runs only where the theme has set .o_uma_swadam on #wrapwrap.
 */
(function () {
    "use strict";

    var COMPACT_AFTER_PX = 80;

    function init() {
        var wrap = document.getElementById("wrapwrap");
        if (!wrap || !wrap.classList.contains("o_uma_swadam")) {
            return;
        }
        var header = wrap.querySelector("#top");
        if (!header) {
            return;
        }
        function update() {
            header.classList.toggle("uma-compact", window.scrollY > COMPACT_AFTER_PX);
        }
        window.addEventListener("scroll", update, { passive: true });
        update();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
