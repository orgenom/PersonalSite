/**
 * The loading bar along the top of the screen (base.html, base.css "Loading bar").
 *
 * Before this script runs the bar creeps forward on a CSS animation, so it moves even while the page is still
 * arriving. Once the page is parsed the script takes over from wherever the animation had got to and moves it
 * with what has actually arrived: the page itself, then its fonts and the images it is waiting for. The load
 * event finishes it and it fades out.
 *
 * Following a link to another page of the site (or sending a form) starts it again at once, so a tap on a
 * slow phone shows that something is happening while the next page is fetched. The next page picks the bar up
 * where this one left it rather than starting over.
 */
(() => {
    "use strict";

    const bar = /** @type {HTMLElement | null} */ (document.querySelector("[data-loadbar]"));
    const fill = /** @type {HTMLElement | null} */ (bar?.querySelector(".loadbar__fill") ?? null);
    if (!bar || !fill) {
        return;
    }

    // #region Settings
    /** How far the parsed page alone takes the bar; fonts and images share the rest up to `WAITING`. */
    const PARSED = 0.45;
    /** Where the bar stops while it waits; only the load event (or the next page) takes it to the end. */
    const WAITING = 0.9;
    /** Every tick, the bar closes this share of the gap to `WAITING`, so a long wait never looks frozen. */
    const CREEP = 0.06;
    const TICK_MS = 500;
    /** A click that has not led to a new page after this long (a download, a cancelled load) clears the bar. */
    const GIVE_UP_MS = 20000;
    /** Where a page leaving for another of the site tells the next one how far its bar had got. */
    const HANDOFF_KEY = "loadbar";
    const HANDOFF_MAX_AGE_MS = 30000;
    // #endregion

    /** The bar's position, 0 to 1, once the script drives it. */
    let shown = 0;
    /** @type {number | undefined} */
    let ticker;
    /** @type {number | undefined} */
    let giveUp;
    /** Whether a click has started the bar for the next page. */
    let leaving = false;

    // #region Drawing
    /**
     * How far the CSS animation has drawn the bar, read from its transform (scaleX).
     * @returns {number}
     */
    function drawn() {
        const transform = getComputedStyle(fill).transform;
        const match = /^matrix\(([^,]+)/.exec(transform);
        return match ? Number(match[1]) || 0 : 0;
    }

    /** Take the bar over from the CSS animation, from where the animation had got to. */
    function takeOver() {
        if (bar.classList.contains("is-live")) {
            return;
        }
        shown = Math.max(shown, drawn());
        fill.style.transform = `scaleX(${shown})`;
        bar.classList.add("is-live");
    }

    /**
     * Move the bar forward to `fraction` (never back).
     * @param {number} fraction 0 to 1.
     */
    function moveTo(fraction) {
        takeOver();
        if (fraction <= shown) {
            return;
        }
        shown = Math.min(1, fraction);
        fill.style.transform = `scaleX(${shown})`;
    }

    /** Keep the bar creeping toward `WAITING` while nothing else moves it. */
    function creep() {
        window.clearInterval(ticker);
        ticker = window.setInterval(() => moveTo(shown + (WAITING - shown) * CREEP), TICK_MS);
    }

    /** Fill the bar and fade it out. */
    function finish() {
        window.clearInterval(ticker);
        window.clearTimeout(giveUp);
        moveTo(1);
        bar.classList.add("is-done");
    }
    // #endregion

    // #region This page
    /**
     * Whether an image is one the load event waits for: on the page, not lazy, not yet arrived.
     * @param {HTMLImageElement} image
     * @returns {boolean}
     */
    function pending(image) {
        return !image.complete && image.loading !== "lazy";
    }

    /** Follow this page's own load: parsed, then its fonts and images, then the load event. */
    function followPage() {
        if (document.readyState === "complete") {
            finish();
            return;
        }
        // A page reached from a link of this site carries on from where the last page's bar stopped.
        try {
            const handoff = JSON.parse(sessionStorage.getItem(HANDOFF_KEY) || "null");
            sessionStorage.removeItem(HANDOFF_KEY);
            if (handoff && Date.now() - handoff.at < HANDOFF_MAX_AGE_MS) {
                moveTo(Math.min(WAITING, handoff.shown));
            }
        } catch {
            // No session storage here (private mode, blocked): start from the page's own progress.
        }

        /** @type {Promise<unknown>[]} */
        const waits = [...document.images].filter(pending).map(
            (image) => new Promise((resolve) => {
                image.addEventListener("load", resolve, { once: true });
                image.addEventListener("error", resolve, { once: true });
            }),
        );
        if (document.fonts) {
            waits.push(document.fonts.ready);
        }
        let arrived = 0;
        const step = () => moveTo(PARSED + ((WAITING - PARSED) * ++arrived) / Math.max(1, waits.length));
        waits.forEach((wait) => wait.then(step, step));
        moveTo(PARSED);
        creep();
        window.addEventListener("load", finish, { once: true });
    }
    // #endregion

    // #region Leaving for another page
    /** Start the bar again for a page that is on its way. */
    function startLeaving() {
        leaving = true;
        window.clearInterval(ticker);
        window.clearTimeout(giveUp);
        shown = 0;
        bar.classList.remove("is-done", "is-live");
        fill.style.transform = "";
        // Restart the CSS creep from the beginning.
        fill.style.animation = "none";
        void fill.offsetWidth;
        fill.style.animation = "";
        giveUp = window.setTimeout(() => {
            leaving = false;
            finish();
        }, GIVE_UP_MS);
    }

    /**
     * Whether following this link loads another page of this site in this tab.
     * @param {HTMLAnchorElement} link
     * @returns {boolean}
     */
    function loadsPage(link) {
        if ((link.target && link.target !== "_self") || link.hasAttribute("download")) {
            return false;
        }
        const url = new URL(link.href, location.href);
        if (url.origin !== location.origin || !/^https?:$/.test(url.protocol)) {
            return false;
        }
        // Only a different hash on this page: the page scrolls (or a script handles it), nothing loads.
        return !(url.pathname === location.pathname && url.search === location.search && url.hash);
    }

    document.addEventListener("click", (event) => {
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
            return;
        }
        const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
        if (!(link instanceof HTMLAnchorElement) || !loadsPage(link)) {
            return;
        }
        // Wait until every other handler has run: one may keep the click on this page (a lightbox, the atlas).
        window.setTimeout(() => {
            if (!event.defaultPrevented) {
                startLeaving();
            }
        });
    });

    document.addEventListener("submit", (event) => {
        window.setTimeout(() => {
            if (!event.defaultPrevented) {
                startLeaving();
            }
        });
    });

    window.addEventListener("pagehide", () => {
        if (!leaving) {
            return;
        }
        try {
            sessionStorage.setItem(HANDOFF_KEY, JSON.stringify({ shown: Math.max(shown, drawn()), at: Date.now() }));
        } catch {
            // Nothing to hand over; the next page starts its own bar.
        }
    });

    // Back to this page from the browser's page cache: it is already loaded, so the bar has nothing to show.
    window.addEventListener("pageshow", (event) => {
        if (event.persisted) {
            leaving = false;
            finish();
        }
    });
    // #endregion

    followPage();
})();
