/**
 * Photo reel beside the name on the home page (components/photo_reel.html).
 *
 * Every photo is already in the page, stacked in one frame with the first marked current, so without JavaScript
 * the first photo simply shows. This script moves the current mark every `data-reel-seconds` (the CSS crossfades),
 * fills the progress line meanwhile, and wires the previous / pause / next buttons, thumbnails ([data-reel-goto])
 * and swipes. It holds still while the pointer or keyboard focus is on the reel and while the tab is hidden. Each
 * [data-reel] runs on its own.
 */
(() => {
    "use strict";

    // #region Configuration
    const DEFAULT_SECONDS = 6;
    const SWIPE_PIXELS = 40; // A horizontal drag at least this long, and longer than it is tall, changes photo.
    // #endregion

    // #region Reel
    /**
     * Run one reel.
     * @param {HTMLElement} reel The [data-reel] element.
     */
    function startReel(reel) {
        const slides = /** @type {HTMLElement[]} */ ([...reel.querySelectorAll("[data-reel-slide]")]);
        if (slides.length < 2) {
            return;
        }
        const caption = reel.querySelector("[data-reel-caption]");
        const count = reel.querySelector("[data-reel-count]");
        const thumbs = /** @type {HTMLElement[]} */ ([...reel.querySelectorAll("[data-reel-goto]")]);
        const toggle = reel.querySelector("[data-reel-toggle]");
        const seconds = Number(reel.dataset.reelSeconds) > 0 ? Number(reel.dataset.reelSeconds) : DEFAULT_SECONDS;
        reel.style.setProperty("--reel-seconds", `${seconds}s`);

        let current = Math.max(slides.findIndex((slide) => slide.classList.contains("is-current")), 0);
        let timer = 0;
        let paused = false; // The visitor pressed pause.
        const holds = new Set(); // Hover, focus and a hidden tab each hold the reel; it plays only when empty.

        /** Show photo `index` (wrapping around) and, when playing, restart its timer. */
        function show(index) {
            current = (index + slides.length) % slides.length;
            slides.forEach((slide, i) => {
                const on = i === current;
                slide.classList.toggle("is-current", on);
                // How many places behind the current photo this one is (0 = current), for looks that show a pile.
                const offset = (i - current + slides.length) % slides.length;
                slide.style.setProperty("--reel-offset", String(offset));
                // Its place left (-) or right (+) of the current photo, the shorter way round, for carousel looks.
                // A photo that wraps from one end to the other jumps there instead of sliding across the frame.
                const position = offset > slides.length / 2 ? offset - slides.length : offset;
                const before = Number(slide.style.getPropertyValue("--reel-pos") || position);
                slide.classList.toggle("is-jumping", Math.abs(position - before) > 1);
                slide.style.setProperty("--reel-pos", String(position));
                slide.style.setProperty("--reel-dist", String(Math.abs(position)));
                if (on) {
                    slide.removeAttribute("aria-hidden");
                } else {
                    slide.setAttribute("aria-hidden", "true");
                }
            });
            thumbs.forEach((thumb, i) => {
                thumb.classList.toggle("is-current", i === current);
                if (i === current) {
                    thumb.setAttribute("aria-current", "true");
                } else {
                    thumb.removeAttribute("aria-current");
                }
            });
            if (caption) {
                caption.textContent = slides[current].dataset.caption || "";
            }
            if (count) {
                count.textContent = `${current + 1}/${slides.length}`;
            }
            schedule();
        }

        /** Restart the countdown to the next photo (and its progress line), or stop it if the reel is held. */
        function schedule() {
            window.clearTimeout(timer);
            const playing = !paused && holds.size === 0;
            reel.classList.remove("is-playing");
            if (!playing) {
                return;
            }
            void reel.offsetWidth; // Restart the progress line's CSS animation.
            reel.classList.add("is-playing");
            timer = window.setTimeout(() => show(current + 1), seconds * 1000);
        }

        /**
         * Hold or release the reel for one reason.
         * @param {string} reason
         * @param {boolean} on
         */
        function hold(reason, on) {
            const before = holds.size;
            if (on) {
                holds.add(reason);
            } else {
                holds.delete(reason);
            }
            if (holds.size !== before) {
                schedule();
            }
        }

        reel.querySelectorAll("[data-reel-prev]").forEach((button) => button.addEventListener("click", () => show(current - 1)));
        reel.querySelectorAll("[data-reel-next]").forEach((button) => button.addEventListener("click", () => show(current + 1)));
        // A photo beside the current one (carousel looks) comes forward when clicked.
        slides.forEach((slide, i) => slide.addEventListener("click", () => i !== current && show(i)));
        thumbs.forEach((thumb) => thumb.addEventListener("click", () => show(Number(thumb.dataset.reelGoto) || 0)));
        toggle?.addEventListener("click", () => {
            paused = !paused;
            toggle.setAttribute("aria-pressed", String(paused));
            toggle.setAttribute("aria-label", paused ? "Play photos" : "Pause photos");
            toggle.textContent = paused ? "▶" : "❚❚";
            schedule();
        });

        reel.addEventListener("pointerenter", (event) => event.pointerType === "mouse" && hold("hover", true));
        reel.addEventListener("pointerleave", (event) => event.pointerType === "mouse" && hold("hover", false));
        reel.addEventListener("focusin", () => hold("focus", true));
        reel.addEventListener("focusout", (event) => {
            if (!reel.contains(/** @type {Node | null} */ (event.relatedTarget))) {
                hold("focus", false);
            }
        });
        document.addEventListener("visibilitychange", () => hold("hidden", document.hidden));

        // Swipes on the photo itself.
        const frame = reel.querySelector(".reel__frame");
        let startX = 0;
        let startY = 0;
        frame?.addEventListener("pointerdown", (event) => {
            startX = event.clientX;
            startY = event.clientY;
        });
        frame?.addEventListener("pointerup", (event) => {
            const dx = event.clientX - startX;
            if (Math.abs(dx) >= SWIPE_PIXELS && Math.abs(dx) > Math.abs(event.clientY - startY)) {
                show(current + (dx < 0 ? 1 : -1));
            }
        });

        if (document.hidden) {
            holds.add("hidden");
        }
        show(current);
    }
    // #endregion

    document.querySelectorAll("[data-reel]").forEach((reel) => startReel(/** @type {HTMLElement} */ (reel)));
})();
