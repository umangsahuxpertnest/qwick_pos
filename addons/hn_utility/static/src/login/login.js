/**
 * Qwik POS login page - progressive enhancement only.
 *
 * Two behaviours, both purely client-side. The authentication flow itself
 * (database -> email -> password -> POST /web/login) is untouched: nothing here
 * adds, removes or renames a posted field, and the page is fully usable if this
 * script never runs.
 *
 *  1. show/hide password toggle
 *  2. "Remember me" - stores the *email* for this browser only, in localStorage,
 *     and pre-fills it next time. Passwords are never stored.
 */
(function () {
    "use strict";

    var STORAGE_KEY = "qwikpos.login.email";

    function setupPasswordToggles(root) {
        root.querySelectorAll("[data-qp-password-toggle]").forEach(function (btn) {
            var input = root.querySelector("#" + btn.dataset.qpPasswordToggle);
            if (!input) {
                return;
            }
            btn.addEventListener("click", function () {
                var hidden = input.type === "password";
                input.type = hidden ? "text" : "password";
                btn.setAttribute("aria-label", hidden ? "Hide password" : "Show password");
                var icon = btn.querySelector(".fa");
                if (icon) {
                    icon.classList.toggle("fa-eye", !hidden);
                    icon.classList.toggle("fa-eye-slash", hidden);
                }
                // keep the caret where the user left it
                input.focus();
            });
        });
    }

    function readStoredEmail() {
        try {
            return window.localStorage.getItem(STORAGE_KEY) || "";
        } catch (e) {
            return "";
        }
    }

    function writeStoredEmail(value) {
        try {
            if (value) {
                window.localStorage.setItem(STORAGE_KEY, value);
            } else {
                window.localStorage.removeItem(STORAGE_KEY);
            }
        } catch (e) {
            // private mode / storage disabled - remembering is best-effort
        }
    }

    function setupRememberMe(root) {
        var checkbox = root.querySelector("[data-qp-remember]");
        var email = root.querySelector("#login");
        var form = root.querySelector("form.oe_login_form");
        if (!checkbox || !email || !form) {
            return;
        }

        var stored = readStoredEmail();
        if (stored && !email.value) {
            email.value = stored;
            checkbox.checked = true;
            // the email is already known, so send the user straight to the password
            var password = root.querySelector("#password");
            if (password && !password.value) {
                password.focus();
            }
        }

        checkbox.addEventListener("change", function () {
            if (!checkbox.checked) {
                writeStoredEmail("");
            }
        });

        form.addEventListener("submit", function () {
            writeStoredEmail(checkbox.checked ? email.value.trim() : "");
        });
    }

    function init() {
        var root = document.querySelector(".qp-login");
        if (!root) {
            return;
        }
        setupPasswordToggles(root);
        setupRememberMe(root);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
