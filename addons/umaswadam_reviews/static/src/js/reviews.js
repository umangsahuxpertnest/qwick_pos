/*
 * Customer reviews page: the video carousel arrows, click-to-play YouTube players, the form's
 * review-type switch, and the scroll to the form after sign-in. Plain script. Runs only where the theme has set .o_uma_swadam on #wrapwrap.
 */
(function () {
    "use strict";

    var VIDEO_ID = /^[A-Za-z0-9_-]{11}$/;

    // A video starts only when the visitor presses play. The player is YouTube's privacy-enhanced embed.
    function playVideo(button) {
        var media = button.closest("[data-uma-youtube]");
        var id = media && media.getAttribute("data-uma-youtube");
        if (!id || !VIDEO_ID.test(id)) {
            return;
        }
        var frame = document.createElement("iframe");
        frame.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&rel=0";
        frame.title = "Customer video review";
        frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; picture-in-picture";
        frame.allowFullscreen = true;
        media.innerHTML = "";
        media.appendChild(frame);
    }

    // The form shows the YouTube field for a video review and the text field as required for a written one.
    function syncForm(form) {
        var checked = form.querySelector("input[name=review_type]:checked");
        var isVideo = !!checked && checked.value === "video";
        var videoField = form.querySelector("[data-uma-for=video]");
        var link = form.querySelector("input[name=youtube_url]");
        var text = form.querySelector("textarea[name=review_text]");
        if (videoField) {
            videoField.hidden = !isVideo;
        }
        if (link) {
            link.required = isVideo;
        }
        if (text) {
            text.required = !isVideo;
        }
    }

    function init() {
        var wrap = document.getElementById("wrapwrap");
        if (!wrap || !wrap.classList.contains("o_uma_swadam")) {
            return;
        }

        document.addEventListener("click", function (event) {
            var play = event.target.closest("[data-uma-play]");
            if (play) {
                playVideo(play);
                return;
            }
            var arrow = event.target.closest("[data-uma-scroll]");
            if (arrow) {
                var section = arrow.closest("[data-uma-carousel]");
                var track = section && section.querySelector(".uma-videos__track");
                if (track) {
                    var step = parseInt(arrow.getAttribute("data-uma-scroll"), 10) || 1;
                    track.scrollBy({ left: step * track.clientWidth * 0.8, behavior: "smooth" });
                }
            }
        });

        document.querySelectorAll(".uma-write__form").forEach(function (form) {
            form.addEventListener("change", function () {
                syncForm(form);
            });
            syncForm(form);
        });

        // Back from sign-in (?write=1): go to the review form.
        var writeSection = document.getElementById("write-review");
        if (writeSection && !window.location.hash && /[?&]write=1(&|$)/.test(window.location.search)) {
            writeSection.scrollIntoView();
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
