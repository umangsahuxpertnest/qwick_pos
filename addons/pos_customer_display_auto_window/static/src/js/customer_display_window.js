import { _t } from "@web/core/l10n/translation";

// Kept module-wide so repeated clicks re-use one window instead of stacking pop-ups.
let displayWindow = null;
// Geometry of the customer-facing monitor once we are allowed to see it.
let externalScreen = null;
let permissionHandler = null;
let placementWatch = null;
let lastApplied = null;

const WINDOW_NAME = "posCustomerDisplay";
// Only events that grant user activation. pointerdown/touchstart fire on
// finger-down and carry NO activation on a touch screen.
const GESTURE_EVENTS = ["click", "pointerup", "touchend", "keydown"];
// Until the customer monitor is known, the window stays smaller than the screen
// so it cannot sit exactly on top of the register and look like the PoS is gone.
const SAFE_FRACTION = 0.62;

/* ============================================================
   REMEMBERED PLACEMENT
   Dragging the window to the customer screen once is the fallback
   when the browser has no multi-screen API, or the permission was
   refused. A placement the cashier chose always wins.
   ============================================================ */
const placementKey = (pos) => `posCustomerDisplayPlacement:${pos.config.id}`;

function savedPlacement(pos) {
    try {
        const raw = window.localStorage.getItem(placementKey(pos));
        if (!raw) {
            return null;
        }
        const g = JSON.parse(raw);
        return Number.isFinite(g.width) && g.width > 200 ? g : null;
    } catch {
        return null;
    }
}

function savePlacement(pos, geometry) {
    try {
        window.localStorage.setItem(placementKey(pos), JSON.stringify(geometry));
    } catch {
        // Private mode / quota: we just lose the memory of where it sat.
    }
}

/** Follow the window so a manual move or resize becomes the new default. */
function watchPlacement(pos, win) {
    clearInterval(placementWatch);
    placementWatch = setInterval(() => {
        if (!win || win.closed) {
            clearInterval(placementWatch);
            placementWatch = null;
            return;
        }
        try {
            const now = {
                left: win.screenX,
                top: win.screenY,
                width: win.outerWidth,
                height: win.outerHeight,
            };
            const moved =
                lastApplied &&
                ["left", "top", "width", "height"].some(
                    (k) => Math.abs(now[k] - lastApplied[k]) > 24
                );
            if (moved) {
                savePlacement(pos, now);
                lastApplied = now;
            }
        } catch {
            // Window went away between the closed check and the read.
        }
    }, 1500);
}

/* ============================================================ SCREENS */

/**
 * Size and position of the screen the PoS itself runs on. Read synchronously:
 * Chromium only allows a pop-up while the user activation from the click is
 * still live, so nothing may be awaited before window.open().
 */
function currentScreenGeometry() {
    const screen = window.screen;
    return {
        left: screen.availLeft ?? 0,
        top: screen.availTop ?? 0,
        width: screen.availWidth,
        height: screen.availHeight,
    };
}

/** Same screen, but deliberately smaller than full so the PoS stays visible. */
function safeGeometry() {
    const s = currentScreenGeometry();
    const width = Math.round(s.width * SAFE_FRACTION);
    const height = Math.round(s.height * SAFE_FRACTION);
    return {
        left: s.left + Math.round((s.width - width) / 2),
        top: s.top + Math.round((s.height - height) / 2),
        width,
        height,
    };
}

/** State of the multi-screen permission: "granted", "prompt" or "denied". */
async function screenPermissionState() {
    for (const name of ["window-management", "window-placement"]) {
        try {
            return (await navigator.permissions.query({ name })).state;
        } catch {
            // Permission name unknown in this browser, try the next spelling.
        }
    }
    return "prompt";
}

/**
 * Read the screen layout and remember the customer-facing monitor.
 *
 * getScreenDetails() needs a live user activation *only* while the permission
 * is still "prompt" — and window.open() eats that activation. So the automatic
 * path only runs once the permission is granted; obtaining it in the first
 * place is armScreenPermission()'s job.
 */
async function refreshExternalScreen({ mayPrompt = false } = {}) {
    if (!window.getScreenDetails) {
        return null;
    }
    if (!mayPrompt && (await screenPermissionState()) !== "granted") {
        return null;
    }
    try {
        const details = await window.getScreenDetails();
        const screen = details.screens.find((s) => s !== details.currentScreen);
        externalScreen = screen
            ? {
                  left: screen.availLeft,
                  top: screen.availTop,
                  width: screen.availWidth,
                  height: screen.availHeight,
              }
            : null;
        return externalScreen;
    } catch {
        // Not supported, or the prompt was dismissed: stay on this screen.
        return null;
    }
}

/**
 * Warm the cache at start-up so the very first press of the button can open
 * straight onto the customer monitor. Silent unless the permission is granted.
 */
export function warmScreenCache() {
    refreshExternalScreen();
}

/**
 * The permission prompt needs an activation that window.open() has already
 * spent, so ask on the next gesture instead and move the display across as
 * soon as access is granted.
 */
function armScreenPermission(pos, notification) {
    if (permissionHandler) {
        return;
    }
    permissionHandler = () => {
        disarmScreenPermission();
        refreshExternalScreen({ mayPrompt: true }).then((external) => {
            if (external && displayWindow && !displayWindow.closed) {
                place(displayWindow, external);
                setTimeout(() => place(displayWindow, external), 500);
                notification?.add(_t("Customer Display moved to the customer screen"), {
                    type: "success",
                });
            }
        });
    };
    for (const event of GESTURE_EVENTS) {
        window.addEventListener(event, permissionHandler, { capture: true });
    }
}

function disarmScreenPermission() {
    if (!permissionHandler) {
        return;
    }
    for (const event of GESTURE_EVENTS) {
        window.removeEventListener(event, permissionHandler, { capture: true });
    }
    permissionHandler = null;
}

function place(win, geometry) {
    if (!win || win.closed) {
        return;
    }
    lastApplied = geometry;
    try {
        win.moveTo(geometry.left, geometry.top);
        win.resizeTo(geometry.width, geometry.height);
    } catch {
        // The browser refused to move the window; the user can do it manually.
    }
}

/**
 * Open (or re-focus) the local customer display window.
 *
 * Placement, in order of preference:
 *   1. where the cashier last dragged it — explicit intent beats detection,
 *   2. the detected customer-facing monitor, full screen,
 *   3. a reduced size on the register's own screen, so it never hides the PoS.
 *
 * Synchronous on purpose — see currentScreenGeometry().
 *
 * @param {Object} pos the PosStore
 * @param {Object} [notification] notification service, used to report failures
 * @returns {Window|null} null when the pop-up was blocked
 */
export function openCustomerDisplayWindow(pos, notification) {
    if (pos.config.customer_display_type !== "local") {
        return null;
    }
    if (displayWindow && !displayWindow.closed) {
        displayWindow.focus();
        return displayWindow;
    }

    const remembered = savedPlacement(pos);
    const geometry = remembered || externalScreen || safeGeometry();
    const url = `/pos_customer_display/${pos.config.id}/${pos.config.access_token}`;
    const features = [
        "popup=yes",
        `width=${geometry.width}`,
        `height=${geometry.height}`,
        `left=${geometry.left}`,
        `top=${geometry.top}`,
    ].join(",");

    const win = window.open(url, WINDOW_NAME, features);
    if (!win) {
        notification?.add(
            _t("The Customer Display window was blocked. Allow pop-ups for this site."),
            { type: "warning" }
        );
        return null;
    }
    displayWindow = win;

    // Two cases need an explicit placement: Chromium ignores the requested
    // position when the window is opened at screen size, and it ignores the
    // whole feature string when it re-uses an already-open window of that name.
    place(win, geometry);
    setTimeout(() => place(win, geometry), 500);
    watchPlacement(pos, win);

    // A placement the cashier chose is final; only auto-place when there is none.
    if (!remembered) {
        refreshExternalScreen().then((external) => {
            if (external) {
                place(win, external);
                setTimeout(() => place(win, external), 500);
            } else {
                armScreenPermission(pos, notification);
            }
        });
    }

    return win;
}
