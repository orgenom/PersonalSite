/**
 * Projects scroller: caps the list's height so it shows --visible-items cards (set per
 * screen size in base.css) and scrolls the rest, handing wheel scrolling on to the page once
 * the list reaches either end. Without this script the list shows in full.
 */
(() => {
    "use strict";

    // #region Setup
    const scroller = document.querySelector("[data-project-scroller]");
    const list = scroller?.querySelector(".project-list");
    if (!scroller || !list) return;
    // #endregion

    // #region Sizing
    /**
     * Sets --scroller-max to the height of the first N cards and --scrollbar-w to the space
     * the scrollbar takes, and makes the box keyboard-focusable only when it actually scrolls.
     * @returns {void}
     */
    function fit() {
        scroller.style.setProperty("--scrollbar-w", `${scroller.offsetWidth - scroller.clientWidth}px`);

        const items = list.children;
        const count = Math.max(1, Math.round(parseFloat(getComputedStyle(scroller).getPropertyValue("--visible-items")) || 3));

        if (items.length <= count) {
            scroller.style.removeProperty("--scroller-max");
            scroller.removeAttribute("tabindex");
            return;
        }

        const lastShown = items[count - 1];
        const height = lastShown.offsetTop + lastShown.offsetHeight - items[0].offsetTop;
        scroller.style.setProperty("--scroller-max", `${height}px`);
        scroller.tabIndex = 0;
    }
    // #endregion

    // #region Wheel hand-off
    /** Pixels per wheel "line", for mice that report deltaMode 1. */
    const LINE_PX = 16;
    /** Share of the remaining distance the page covers each frame while easing. */
    const EASE = 0.18;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    /** Page scroll position the hand-off is easing toward, or null when idle. */
    let target = null;
    /** Position this script last set, to notice when something else scrolls the page. */
    let lastSet = 0;
    let frame = 0;

    /**
     * Eases the page one step toward target, stopping once it arrives or the page is
     * scrolled by anything else (keyboard, scrollbar, a wheel outside the list).
     * @returns {void}
     */
    function step() {
        if (target === null || Math.abs(window.scrollY - lastSet) > 2) {
            target = null;
            frame = 0;
            return;
        }

        // At least 1px per frame, so rounding to whole pixels can't stall it short of the target.
        const remaining = target - window.scrollY;
        const move = Math.sign(remaining) * Math.max(1, Math.abs(remaining) * EASE);
        lastSet = Math.abs(remaining) <= 1 ? target : window.scrollY + move;
        window.scrollTo(0, lastSet);

        if (lastSet === target) {
            target = null;
            frame = 0;
        } else {
            frame = requestAnimationFrame(step);
        }
    }

    /**
     * Adds a wheel delta to the page's scroll target and starts easing toward it, so mouse
     * notches glide like native scrolling instead of jumping.
     * @param {number} dy Distance to scroll the page, in pixels.
     * @returns {void}
     */
    function scrollPage(dy) {
        const max = document.documentElement.scrollHeight - window.innerHeight;
        const from = target ?? window.scrollY;
        const next = Math.min(max, Math.max(0, from + dy));

        if (reducedMotion.matches) {
            window.scrollTo(0, next);
            return;
        }

        target = next;
        if (!frame) {
            lastSet = window.scrollY;
            frame = requestAnimationFrame(step);
        }
    }

    /**
     * Browsers keep a wheel gesture attached to the list it started on, so a continuous
     * scroll stops dead when the list hits an end. Once the list can't move further in the
     * gesture's direction, this scrolls the page by the same amount instead, eased.
     * @param {WheelEvent} event The wheel event over the list.
     * @returns {void}
     */
    function handOffWheel(event) {
        if (event.ctrlKey || !event.deltaY) return;

        const unit = event.deltaMode === 1 ? LINE_PX : event.deltaMode === 2 ? window.innerHeight : 1;
        const dy = event.deltaY * unit;
        const atTop = scroller.scrollTop <= 0;
        const atBottom = scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 1;

        if ((dy > 0 && atBottom) || (dy < 0 && atTop)) {
            event.preventDefault();
            scrollPage(dy);
        }
    }

    scroller.addEventListener("wheel", handOffWheel, { passive: false });
    // #endregion

    // #region Observers
    // Card heights change with the viewport width and with font loading.
    new ResizeObserver(fit).observe(list);
    window.addEventListener("resize", fit);
    fit();
    // #endregion
})();
