/**
 * Click-to-load Code Atlas panel, and links in the write-up that steer it.
 *
 * The project page shows a still image of the atlas with an "open atlas" link. The 3D viewer is a
 * Three.js app of a few megabytes, so it is only fetched when the visitor asks for it: clicking the link
 * (or pressing "a") swaps the still for an iframe of the shared viewer in embed mode (the map alone).
 * Browsers without WebGL keep the default behaviour, which opens the full-screen viewer in a new tab.
 *
 * A link in the project's Markdown written as `[the publish flow](#atlas:flow=codeatlas/publish@0&play=1)`
 * opens the frame (if it is not open yet) at that view: anything after "#atlas:" becomes the viewer's
 * hash (`flow=<id>@<step>`, `play=1`, `sel=entity:<id>`, `open=<ids>`, `lens=<name>`).
 */
(() => {
    "use strict";

    const GUIDE_PREFIX = "#atlas:";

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
     * @param {HTMLElement} panel Element carrying data-atlas and data-atlas-embed.
     * @returns {((view: string) => void) | null} Opens the frame at a view (a viewer hash, "" for the default), or null when the viewer cannot run here.
     */
    function setUp(panel) {
        const frame = panel.querySelector("[data-atlas-frame]");
        const open = /** @type {HTMLAnchorElement | null} */ (panel.querySelector("[data-atlas-open]"));
        const hint = panel.querySelector("[data-atlas-hint]");
        const embed = panel.dataset.atlasEmbed;
        if (!frame || !open || !embed) {
            return null;
        }
        if (!hasWebGL()) {
            if (hint) {
                hint.textContent = "This browser can't run the 3D viewer here; open it full screen to try.";
            }
            return null;
        }

        /** @type {HTMLIFrameElement | null} */
        let iframe = null;

        /** @param {string} view */
        function show(view) {
            const src = view ? `${embed}#${view}` : embed;
            if (iframe) {
                // Same page, new hash: the viewer follows it without reloading.
                iframe.src = src;
                return;
            }
            iframe = document.createElement("iframe");
            iframe.className = "atlas__viewer";
            iframe.src = src;
            iframe.title = "Code Atlas viewer";
            iframe.setAttribute("allow", "fullscreen");
            frame.replaceChildren(iframe);
            panel.classList.add("is-open");
            if (hint) {
                hint.textContent = "drag to move · scroll to zoom · click a part to read it · double-click to expand";
            }
        }

        open.addEventListener("click", (event) => {
            event.preventDefault();
            show("");
            iframe?.focus();
        });
        return show;
    }
    // #endregion

    // #region Guided links
    const panel = /** @type {HTMLElement | null} */ (document.querySelector("[data-atlas]"));
    const show = panel ? setUp(panel) : null;

    document.addEventListener("click", (event) => {
        const link = /** @type {Element | null} */ (event.target instanceof Element ? event.target : null)?.closest(`a[href^="${GUIDE_PREFIX}"]`);
        if (!link || !panel) {
            return;
        }
        event.preventDefault();
        const view = (link.getAttribute("href") || "").slice(GUIDE_PREFIX.length);
        if (show) {
            show(view);
            panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } else {
            // No WebGL here: the full-screen viewer in a new tab, at the same view.
            const full = panel.querySelector("[data-atlas-open]");
            if (full instanceof HTMLAnchorElement) {
                window.open(`${full.href}#${view}`, "_blank", "noopener");
            }
        }
    });
    // #endregion
})();
