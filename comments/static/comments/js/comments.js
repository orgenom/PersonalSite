/**
 * Comment dock: sends the form without leaving the page and closes the sheet with Esc.
 *
 * Without JavaScript the dock still works: <details> opens on click and the form posts normally
 * (the server redirects back with ?comment=sent). With it, the form is sent with fetch and the
 * server answers in JSON, so the visitor keeps their place on the page.
 */
(() => {
    "use strict";

    const dock = /** @type {HTMLDetailsElement | null} */ (document.querySelector("[data-dock]"));
    if (!dock) {
        return;
    }
    const form = /** @type {HTMLFormElement | null} */ (dock.querySelector("[data-dock-form]"));
    const status = dock.querySelector("[data-dock-status]");
    const pill = /** @type {HTMLElement | null} */ (dock.querySelector("summary"));

    // #region Open and close
    /** Close the sheet and give focus back to the pill. */
    function close() {
        dock.open = false;
        pill?.focus();
    }

    dock.querySelector("[data-dock-close]")?.addEventListener("click", close);

    // Capture phase on window runs before the page's own Esc shortcut (which goes back a page).
    window.addEventListener(
        "keydown",
        (event) => {
            if (event.key === "Escape" && dock.open) {
                event.preventDefault();
                event.stopPropagation();
                close();
            }
        },
        true,
    );

    dock.addEventListener("toggle", () => {
        if (dock.open) {
            /** @type {HTMLTextAreaElement | null} */ (form?.querySelector("textarea"))?.focus();
        }
    });
    // #endregion

    // #region Sending
    /**
     * Show a line under the form.
     * @param {string} message
     * @param {"info" | "error"} tone
     */
    function say(message, tone) {
        if (!status) {
            return;
        }
        status.textContent = message;
        status.setAttribute("data-tone", tone);
    }

    /**
     * First error message from a Django form error payload (field -> [{message, code}]), if any.
     * @param {Record<string, {message: string}[]> | undefined} errors
     * @returns {string}
     */
    function firstError(errors) {
        const messages = errors ? Object.values(errors).flat().map((error) => error.message) : [];
        return messages[0] || "That message couldn't be sent. Check it and try again.";
    }

    form?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const button = /** @type {HTMLButtonElement | null} */ (form.querySelector("button[type=submit]"));
        if (button) {
            button.disabled = true;
        }
        try {
            const response = await fetch(form.action, {
                method: "POST",
                body: new FormData(form),
                headers: { Accept: "application/json" },
                credentials: "same-origin",
            });
            const data = await response.json().catch(() => ({}));
            if (response.ok && data.published) {
                // Published at once: reload with the dock open so the new comment shows in the list.
                window.location.assign(`${window.location.pathname}?comment=posted#comments`);
            } else if (response.ok) {
                form.reset();
                say(data.message || "Thanks. It shows up once approved.", "info");
            } else if (response.status === 429) {
                say(data.message || "Too many messages for now. Try again later.", "error");
            } else {
                say(firstError(data.errors), "error");
            }
        } catch {
            say("Network error. Try again in a moment.", "error");
        } finally {
            if (button) {
                button.disabled = false;
            }
        }
    });

    // Ctrl/Cmd + Enter sends from the textarea.
    form?.querySelector("textarea")?.addEventListener("keydown", (event) => {
        const key = /** @type {KeyboardEvent} */ (event);
        if (key.key === "Enter" && (key.ctrlKey || key.metaKey)) {
            key.preventDefault();
            form.requestSubmit();
        }
    });
    // #endregion
})();
