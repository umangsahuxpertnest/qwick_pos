/*
 * UmaSwadam theme: sign-in and sign-up forms.
 *
 * The form is sent in the background, and then this page is replaced with the result. The sign-in or
 * sign-up page therefore does not stay in the browser's Back history: Back from the next page goes to the
 * page before sign-in (the cart), not to the sign-in form. A form that comes back with errors (no redirect)
 * is sent normally, so the server shows the errors.
 */
(function () {
    "use strict";

    function onSubmit(ev) {
        var form = ev.target;
        if (!form || !form.classList || !form.classList.contains("uma-auth__form")) {
            return;
        }
        ev.preventDefault();
        var button = form.querySelector('button[type="submit"]');
        if (button) {
            button.disabled = true;
        }
        fetch(form.action, {
            method: "POST",
            body: new FormData(form),
            credentials: "same-origin",
            redirect: "follow",
        }).then(function (response) {
            if (response.redirected) {
                window.location.replace(response.url);
                return;
            }
            // No redirect: the form has errors to show. Send it again the normal way so the page shows them.
            form.submit();
        }).catch(function () {
            form.submit();
        });
    }

    document.addEventListener("submit", onSubmit, true);
})();
