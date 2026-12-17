/**
 * The resume dialog, on every page.
 *
 * The nav's resume button ([data-resume-open], hotkey r) is a plain link to /resume/, so it works without
 * JavaScript. With it, the first click fetches that page, moves its sheet ([data-resume-sheet]) into the
 * <dialog data-resume-dialog> from base.html and opens it; later clicks reopen it at once. resume.css is
 * added on that first click too, so pages that never open the resume don't load it.
 * Inside the dialog: Esc closes, d downloads the PDF, and the site's other shortcuts are kept from firing behind it.
 */
(() => {
    "use strict";

    // #region Setup
    const dialog = /** @type {HTMLDialogElement | null} */ (document.querySelector("[data-resume-dialog]"));
    if (!dialog || typeof dialog.showModal !== "function") {
        return;
    }
    // On the resume page itself the sheet is already showing: the button stays a plain link.
    if (document.querySelector("[data-resume-page]")) {
        return;
    }
    const body = /** @type {HTMLElement | null} */ (dialog.querySelector("[data-resume-body]"));
    const status = dialog.querySelector("[data-resume-status]");
    const download = /** @type {HTMLAnchorElement | null} */ (dialog.querySelector("[data-resume-download]"));
    const pageUrl = dialog.getAttribute("data-resume-page-url") || "/resume/";
    const cssUrl = dialog.getAttribute("data-resume-css");
    /** @type {Promise<void> | null} */
    let loading = null;
    // #endregion

    // #region Loading
    /**
     * Add resume.css to the page and resolve once it has loaded (or failed, so the sheet still shows).
     * @returns {Promise<void>}
     */
    function loadStyles() {
        if (!cssUrl || document.querySelector(`link[href="${CSS.escape(cssUrl)}"]`)) {
            return Promise.resolve();
        }
        return new Promise((resolve) => {
            const link = document.createElement("link");
            link.rel = "stylesheet";
            link.href = cssUrl;
            link.addEventListener("load", () => resolve());
            link.addEventListener("error", () => resolve());
            document.head.append(link);
        });
    }

    /**
     * Fetch the resume page and move its sheet into the dialog. Runs once; a failure leaves a link to the page.
     * @returns {Promise<void>}
     */
    function loadSheet() {
        if (!loading) {
            const sheet = fetch(pageUrl, { headers: { Accept: "text/html" } })
                .then((response) => {
                    if (!response.ok) throw new Error(String(response.status));
                    return response.text();
                })
                .then((html) => new DOMParser().parseFromString(html, "text/html").querySelector("[data-resume-sheet]"));
            loading = Promise.all([sheet, loadStyles()])
                .then(([node]) => {
                    if (!node) throw new Error("no sheet");
                    body?.replaceChildren(document.adoptNode(node));
                })
                .catch(() => {
                    loading = null;
                    if (status) status.innerHTML = `Couldn't load the resume. <a href="${pageUrl}">Open it as a page</a>.`;
                });
        }
        return loading;
    }
    // #endregion

    // #region Events
    /** Open the dialog, loading the sheet the first time. */
    function open() {
        if (!dialog.open) dialog.showModal();
        body?.scrollTo(0, 0);
        body?.focus({ preventScroll: true });
        loadSheet();
    }

    document.addEventListener("click", (event) => {
        const button = event.target instanceof Element ? event.target.closest("[data-resume-open]") : null;
        // Ctrl/Cmd/middle clicks keep their usual meaning (open the page in a new tab).
        if (!button || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
            return;
        }
        event.preventDefault();
        open();
    });

    // Start fetching as soon as the pointer heads for the button, so the sheet is usually there on click.
    document.querySelectorAll("[data-resume-open]").forEach((button) => {
        button.addEventListener("pointerenter", () => loadSheet(), { once: true });
        button.addEventListener("focus", () => loadSheet(), { once: true });
    });

    dialog.querySelector("[data-resume-close]")?.addEventListener("click", () => dialog.close());
    // A click on the dimmed area around the frame closes it.
    dialog.addEventListener("click", (event) => {
        if (event.target === dialog) dialog.close();
    });
    // Single-key shortcuts are handled here and go no further, so the page behind the dialog doesn't react.
    dialog.addEventListener("keydown", (event) => {
        if (event.ctrlKey || event.metaKey || event.altKey) {
            return;
        }
        if (event.key === "d") {
            download?.click();
        } else if (event.key === "j" || event.key === "k") {
            body?.scrollBy({ top: event.key === "j" ? 80 : -80 });
        } else if (event.key === "Escape") {
            dialog.close();
        } else if (event.key.length !== 1 || event.key === " ") {
            return;
        }
        event.preventDefault();
        event.stopPropagation();
    });
    // #endregion
})();
