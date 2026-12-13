/**
 * Click-to-load Code Atlas panel.
 *
 * The project page shows a still image of the atlas with an "open atlas" link. The 3D viewer is a
 * Three.js app of a few megabytes, so it is only fetched when the visitor asks for it: clicking the link
 * (or pressing "a") swaps the still for an iframe of the published viewer. Browsers without WebGL keep
 * the default behaviour, which opens the full-screen viewer in a new tab.
 */
(() => {
    "use strict";

    // #region Helpers
    /**
     * Whether this browser can create a WebGL context, which the viewer needs.
     * @returns {boolean}
     */
    function hasWebGL() {
        try {
            const canvas = document.createElement("canvas");
            return Boolean(canvas.getContext("webgl2") || canvas.getContext("webgl"));
        } catch {
            return false;
        }
    }
    // #endregion

    // #region Panel
    /**
     * Wire up one atlas panel.
     * @param {HTMLElement} panel Element carrying data-atlas.
     */
    function setUp(panel) {
        const frame = panel.querySelector("[data-atlas-frame]");
        const open = /** @type {HTMLAnchorElement | null} */ (panel.querySelector("[data-atlas-open]"));
        const hint = panel.querySelector("[data-atlas-hint]");
        if (!frame || !open) {
            return;
        }
        if (!hasWebGL()) {
            if (hint) {
                hint.textContent = "This browser can't run the 3D viewer here; open it full screen to try.";
            }
            return;
        }

        open.addEventListener("click", (event) => {
            event.preventDefault();
            const iframe = document.createElement("iframe");
            iframe.className = "atlas__viewer";
            iframe.src = open.href;
            iframe.title = "Code Atlas viewer";
            iframe.setAttribute("allow", "fullscreen");
            frame.replaceChildren(iframe);
            panel.classList.add("is-open");
            if (hint) {
                hint.textContent = "drag to pan · scroll to zoom · click a module to read it";
            }
            iframe.focus();
        }, { once: true });
    }

    document.querySelectorAll("[data-atlas]").forEach((panel) => setUp(/** @type {HTMLElement} */ (panel)));
    // #endregion
})();
