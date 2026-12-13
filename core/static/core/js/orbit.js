/**
 * Orbit site behaviour: keyboard shortcuts and the small-screen menu.
 *
 * Shortcuts are declared in markup, so pages add their own without touching this file:
 *   - data-hotkey="r" on a link or button: pressing r clicks it (inputs and textareas are focused instead).
 *   - data-row on list rows: j / k move focus down / up through them; Enter follows the focused link.
 *   - data-hotkey="Escape" works the same way for the Esc key.
 * Keys are ignored while typing in a field or when a modifier (Ctrl, Alt, Meta) is held.
 */
(() => {
    "use strict";

    // #region Helpers
    /**
     * Whether the key event started in a place where the user is typing text.
     * @param {EventTarget | null} target
     * @returns {boolean}
     */
    function isTyping(target) {
        if (!(target instanceof HTMLElement)) {
            return false;
        }
        return target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName);
    }

    /**
     * Whether an element is rendered and can take focus or clicks.
     * @param {Element} element
     * @returns {boolean}
     */
    function isVisible(element) {
        return element instanceof HTMLElement && element.getClientRects().length > 0;
    }
    // #endregion

    // #region Hotkeys
    /**
     * Run the action bound to a key with data-hotkey, if any.
     * @param {string} key KeyboardEvent.key value.
     * @returns {boolean} True when an element handled the key.
     */
    function triggerHotkey(key) {
        const candidates = document.querySelectorAll(`[data-hotkey="${CSS.escape(key)}"]`);
        const element = Array.from(candidates).find(isVisible);
        if (!element) {
            return false;
        }
        if (["INPUT", "TEXTAREA", "SELECT"].includes(element.tagName)) {
            element.focus();
        } else {
            element.click();
        }
        return true;
    }

    /**
     * Move focus to the next or previous [data-row] element.
     * @param {1 | -1} step
     */
    function moveRow(step) {
        const rows = Array.from(document.querySelectorAll("[data-row]")).filter(isVisible);
        if (rows.length === 0) {
            return;
        }
        const current = rows.indexOf(/** @type {Element} */ (document.activeElement));
        const next = current === -1 ? (step > 0 ? 0 : rows.length - 1) : Math.min(Math.max(current + step, 0), rows.length - 1);
        const row = /** @type {HTMLElement} */ (rows[next]);
        row.focus();
        row.scrollIntoView({ block: "nearest" });
    }

    document.addEventListener("keydown", (event) => {
        if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) {
            return;
        }
        if (event.key !== "Escape" && isTyping(event.target)) {
            return;
        }
        if (event.key === "j" || event.key === "k") {
            moveRow(event.key === "j" ? 1 : -1);
            event.preventDefault();
            return;
        }
        if (triggerHotkey(event.key)) {
            event.preventDefault();
        }
    });
    // #endregion

    // #region Menu
    const header = document.querySelector("[data-site-header]");
    const toggle = document.querySelector("[data-menu-toggle]");

    /**
     * Open or close the small-screen navigation panel.
     * @param {boolean} open
     */
    function setMenu(open) {
        if (!header || !toggle) {
            return;
        }
        header.toggleAttribute("data-menu-open", open);
        toggle.setAttribute("aria-expanded", String(open));
    }

    toggle?.addEventListener("click", () => setMenu(toggle.getAttribute("aria-expanded") !== "true"));
    document.addEventListener("click", (event) => {
        if (header && event.target instanceof Node && !header.contains(event.target)) {
            setMenu(false);
        }
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && toggle?.getAttribute("aria-expanded") === "true") {
            setMenu(false);
            /** @type {HTMLElement} */ (toggle).focus();
        }
    });
    // #endregion
})();
