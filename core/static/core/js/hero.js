/**
 * Home hero: condenses the photo/name/links block into a fixed bar at the top of the
 * viewport once it scrolls up to the top edge, and expands it again near the top of the page.
 *
 * The layout switch is a class toggle (.is-condensed, styled in base.css); each [data-flip]
 * piece is then animated from where it was to where it lands (FLIP: First, Last, Invert, Play).
 */
(() => {
    "use strict";

    // #region Setup
    const hero = document.querySelector("[data-hero]");
    if (!hero) return;

    const bar = hero.querySelector(".hero__bar");
    const pieces = [...hero.querySelectorAll("[data-flip]")];
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    const DURATION = 480;
    const EASING = "cubic-bezier(0.22, 1, 0.36, 1)";

    /** Scroll offset (px) at which the bar condenses; recalculated on resize. */
    let condenseAt = 0;
    let condensed = false;
    // #endregion

    // #region Measuring
    /**
     * Records where the expanded bar sits and how tall the block is, so the condensed state
     * can hold that height and know when to switch back.
     * @returns {void}
     */
    function measure() {
        const wasCondensed = condensed;
        if (wasCondensed) hero.classList.remove("is-condensed");
        hero.style.height = "";

        const barTop = bar.getBoundingClientRect().top + window.scrollY;
        condenseAt = Math.max(16, barTop - 8);

        if (wasCondensed) {
            hero.style.height = `${hero.offsetHeight}px`;
            hero.classList.add("is-condensed");
        }
    }
    // #endregion

    // #region Animation
    /**
     * Plays a FLIP animation for one piece from its previous box to its current one.
     * Text is scaled uniformly by font size so it never stretches.
     * @param {HTMLElement} el The element that moved.
     * @param {DOMRect} first Its box before the layout change.
     * @param {number} firstFont Its computed font size before the change (px).
     * @returns {void}
     */
    function flip(el, first, firstFont) {
        const last = el.getBoundingClientRect();

        // Hidden on one side of the change (e.g. the name on narrow screens): fade instead.
        if (!last.width || !first.width) {
            if (last.width) {
                el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: DURATION, easing: EASING });
            }
            return;
        }

        let sx = first.width / last.width;
        let sy = first.height / last.height;
        if (el.tagName === "H1") {
            sx = sy = firstFont / parseFloat(getComputedStyle(el).fontSize);
        }

        const dx = first.left - last.left;
        const dy = first.top - last.top;

        el.animate(
            [
                { transformOrigin: "0 0", transform: `translate(${dx}px, ${dy}px) scale(${sx}, ${sy})` },
                { transformOrigin: "0 0", transform: "none" },
            ],
            { duration: DURATION, easing: EASING },
        );
    }

    /**
     * Switches between the expanded block and the condensed bar, animating the pieces.
     * @param {boolean} on True to condense, false to expand.
     * @returns {void}
     */
    function setCondensed(on) {
        if (on === condensed) return;
        condensed = on;

        // First: where everything is now, including any half-finished animation.
        const firsts = pieces.map((el) => el.getBoundingClientRect());
        const fonts = pieces.map((el) => parseFloat(getComputedStyle(el).fontSize));
        pieces.forEach((el) => el.getAnimations().forEach((a) => a.cancel()));

        // Last: switch layout, holding the expanded height so the page below stays put.
        if (on) hero.style.height = `${hero.offsetHeight}px`;
        hero.classList.toggle("is-condensed", on);
        if (!on) hero.style.height = "";

        if (reducedMotion.matches) return;
        pieces.forEach((el, i) => flip(el, firsts[i], fonts[i]));
    }
    // #endregion

    // #region Scroll handling
    let ticking = false;

    /**
     * Condenses past condenseAt and expands below half of it; the gap stops flicker at the edge.
     * @returns {void}
     */
    function update() {
        ticking = false;
        const y = window.scrollY;
        if (!condensed && y > condenseAt) setCondensed(true);
        else if (condensed && y < condenseAt / 2) setCondensed(false);
    }

    /** Batches scroll and resize work into one update per frame. @returns {void} */
    function requestUpdate() {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(update);
    }

    window.addEventListener("scroll", requestUpdate, { passive: true });
    window.addEventListener("resize", () => {
        measure();
        requestUpdate();
    });

    measure();
    update();
    // #endregion
})();
