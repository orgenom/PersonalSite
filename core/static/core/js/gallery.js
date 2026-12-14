/**
 * Screenshot lightbox for project pages and the "+N more" shots page.
 *
 * Every tile is a plain link to its image, so the page works without JavaScript. With it, a click opens
 * the <dialog data-lightbox> at that shot: arrows or ← → page through every shot (not only the ones the
 * page previews, which the server lists in the #gallery-data JSON), the strip jumps, Esc closes.
 */
(() => {
    "use strict";

    // #region Setup
    const dialog = /** @type {HTMLDialogElement | null} */ (document.querySelector("[data-lightbox]"));
    const dataNode = document.getElementById("gallery-data");
    if (!dialog || !dataNode || typeof dialog.showModal !== "function") {
        return;
    }
    /** @type {{url: string, caption: string, video: boolean}[]} */
    const shots = JSON.parse(dataNode.textContent || "[]");
    if (!shots.length) {
        return;
    }
    const media = dialog.querySelector("[data-lightbox-media]");
    const caption = dialog.querySelector("[data-lightbox-caption]");
    const count = dialog.querySelector("[data-lightbox-count]");
    const file = dialog.querySelector("[data-lightbox-file]");
    const strip = dialog.querySelector("[data-lightbox-strip]");
    let current = 0;
    // #endregion

    // #region Drawing
    /**
     * An <img> or a muted looping <video> for one shot.
     * @param {{url: string, caption: string, video: boolean}} shot
     * @param {boolean} large Whether it is the main view (videos get controls there).
     * @returns {HTMLElement}
     */
    function mediaFor(shot, large) {
        if (shot.video) {
            const video = document.createElement("video");
            video.src = shot.url;
            video.muted = true;
            video.loop = true;
            video.playsInline = true;
            video.autoplay = large;
            video.controls = large;
            video.preload = "metadata";
            return video;
        }
        const image = document.createElement("img");
        image.src = shot.url;
        image.alt = large ? shot.caption : "";
        image.loading = large ? "eager" : "lazy";
        return image;
    }

    /** Fill the strip once with one button per shot. */
    function buildStrip() {
        if (!strip) {
            return;
        }
        shots.forEach((shot, index) => {
            const button = document.createElement("button");
            button.type = "button";
            button.className = "lightbox__thumb";
            button.setAttribute("aria-label", `${index + 1}: ${shot.caption}`);
            button.append(mediaFor(shot, false));
            button.addEventListener("click", () => show(index));
            strip.append(button);
        });
    }

    /**
     * Show one shot in the dialog.
     * @param {number} index Wraps around at either end.
     */
    function show(index) {
        current = (index + shots.length) % shots.length;
        const shot = shots[current];
        media?.replaceChildren(mediaFor(shot, true));
        if (caption) caption.textContent = shot.caption;
        if (count) count.textContent = `${current + 1} / ${shots.length}`;
        if (file) file.textContent = decodeURIComponent(shot.url.split("/").pop() || "").replace(/\.[0-9a-f]{12}(?=\.)/, "");
        strip?.querySelectorAll(".lightbox__thumb").forEach((thumb, i) => {
            thumb.toggleAttribute("aria-current", i === current);
            if (i === current) thumb.scrollIntoView({ block: "nearest", inline: "nearest" });
        });
    }
    // #endregion

    // #region Events
    buildStrip();

    document.addEventListener("click", (event) => {
        const tile = event.target instanceof Element ? event.target.closest("[data-shot]") : null;
        if (!tile) {
            return;
        }
        event.preventDefault();
        show(Number(tile.getAttribute("data-shot")) || 0);
        dialog.showModal();
    });

    dialog.querySelectorAll("[data-lightbox-step]").forEach((button) => {
        button.addEventListener("click", () => show(current + Number(button.getAttribute("data-lightbox-step"))));
    });
    dialog.querySelector("[data-lightbox-close]")?.addEventListener("click", () => dialog.close());
    // A click on the dimmed area around the content closes it.
    dialog.addEventListener("click", (event) => {
        if (event.target === dialog) dialog.close();
    });
    // Keys are handled here and marked handled, so the site's own shortcuts (orbit.js) leave them alone.
    dialog.addEventListener("keydown", (event) => {
        if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
            show(current + (event.key === "ArrowLeft" ? -1 : 1));
        } else if (event.key === "Escape") {
            dialog.close();
        } else if (/^[1-9]$/.test(event.key) && Number(event.key) <= shots.length) {
            show(Number(event.key) - 1);
        } else {
            return;
        }
        event.preventDefault();
        event.stopPropagation();
    });
    // Stop a playing clip when the dialog closes.
    dialog.addEventListener("close", () => media?.replaceChildren());
    // #endregion
})();
