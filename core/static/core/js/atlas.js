/**
 * Click-to-load Code Atlas panel, its story player, and links in the write-up that steer it.
 *
 * The project page shows a still image of the atlas with an "open atlas" link. The 3D viewer is a
 * Three.js app of a few megabytes, so it is only fetched when the visitor asks for it: clicking the link
 * (or pressing "a") swaps the still for an iframe of the shared viewer in embed mode (the map alone), which opens
 * with the viewer's reveal: the map starts closed and unfolds to its deepest level as the camera flies in.
 * Browsers without WebGL keep the default behaviour, which opens the full-screen viewer in a new tab. That is
 * checked on the first click, not on load: making a WebGL context starts the graphics process, which held a
 * phone's main thread for about a second before the page could settle.
 *
 * The same check reads what draws the context. A browser with its graphics acceleration off draws in software,
 * many times slower; the page then says so before the map loads (with the steps for the browser in use) and keeps
 * a warning in the player's bar. The frame is opened with `graphics-notice=off`, so there is only one warning.
 *
 * While it loads, a loading screen over the frame shows how far along it is. The page first fetches the
 * viewer's own files itself (listed with their sizes in `data-atlas-preload`), counting the bytes as they
 * arrive, because the viewer cannot show any progress until they are all in; the frame then opens the viewer
 * from the cache, and the screen follows the viewer's own loading steps until the map is drawn.
 *
 * Once open, the stage is a player: a HUD, one row above the map (the depth plates with the level and its parts;
 * the chapter being read; the graphics warning, the layout switch, full screen and the size switch), the map, and a
 * dock along the foot: a story's timeline (a segment per chapter, as long as its stops) or the stories to pick.
 * It opens at the size the still was; "expand" grows it in place, theater style, to the window's full width (the
 * page glides to it as it grows), and "shrink" or Esc puts it back.
 *
 * An atlas with stories leads with its first one ("watch the story"). The viewer is opened with `stories=page`:
 * it plays a story on the map exactly as the full viewer does, leaves its own story dock out, and talks to this
 * page with postMessage. It says which chapter it is on (`{source: "codeatlas", type: "story", ...}`) and takes
 * `{target: "codeatlas", type: "open" | "play" | "pause" | "next" | "back" | "chapter" | "close"}` (CodeAtlas
 * docs/viewer.md, "Stories on the page"). It is also opened with `corner=page`: the plates show how far the map
 * is opened (its `view` message) and fold or open it a level (`depth`), and the HUD switches its layout (`layout`).
 *
 * A link in the project's Markdown written as `[the publish flow](#atlas:flow=codeatlas/publish@0&play=1)`
 * opens the frame (if it is not open yet) at that view: anything after "#atlas:" becomes the viewer's
 * hash (`flow=<id>@<step>`, `play=1`, `sel=entity:<id>`, `open=<ids>`, `lens=<name>`). `#atlas:story=<id>`
 * plays that story instead.
 */
(() => {
    "use strict";

    const GUIDE_PREFIX = "#atlas:";
    const STORY_PREFIX = "story=";
    const HINT = "drag to move · scroll to zoom · click a part to read it · double-click to expand";
    const STORY_HINT = "click the timeline to jump to a chapter · [ and ] fold or open the map · drag to move · scroll to zoom";
    /** On a touch screen one finger scrolls the page and two move the map (the viewer's embed touch choice "two"). */
    const TOUCH_HINT = "two fingers to move, pinch or turn the map · tap a part to read it";
    const TOUCH_STORY_HINT = `tap the timeline to jump to a chapter · ${TOUCH_HINT}`;

    /**
     * The line under the map while it is in the page, in touch words on a touch screen.
     * @param {boolean} stories Whether the player has stories.
     * @returns {string}
     */
    function hintFor(stories) {
        if (matchMedia("(pointer: coarse)").matches) {
            return stories ? TOUCH_STORY_HINT : TOUCH_HINT;
        }
        return stories ? STORY_HINT : HINT;
    }

    /**
     * A number as two digits, the way the player counts chapters ("03 / 08").
     * @param {number} n
     * @returns {string}
     */
    function two(n) {
        return String(n).padStart(2, "0");
    }

    /** Whether the reader asked for less motion. */
    function still() {
        return matchMedia("(prefers-reduced-motion: reduce)").matches;
    }

    // #region Helpers
    /**
     * Names software renderers go by: Chrome and Edge (SwiftShader), Windows (Basic Render, WARP), Linux (llvmpipe,
     * softpipe, swrast), macOS. The same list as the viewer's (CodeAtlas viewer/src/scene/graphics.ts).
     */
    const SOFTWARE = [/swiftshader/i, /llvmpipe/i, /softpipe/i, /swrast/i, /software/i, /basic render/i, /\bwarp\b/i, /mesa offscreen/i];

    /** @type {{ webgl: boolean, software: boolean } | null} What draws WebGL here; null until something first asks. */
    let probed = null;

    /**
     * Whether this browser can create a WebGL context, which the viewer needs, and whether it draws it in software
     * (its graphics acceleration off). Asked only when the visitor opens the map, never on load (see the top of this
     * file), and answered once; the test context is let go at once.
     * @returns {{ webgl: boolean, software: boolean }}
     */
    function probe() {
        if (probed === null) {
            try {
                const canvas = document.createElement("canvas");
                const gl = /** @type {WebGLRenderingContext | null} */ (canvas.getContext("webgl2") || canvas.getContext("webgl"));
                let renderer = "";
                if (gl) {
                    // Firefox names the renderer outright; Chromium says "WebKit WebGL" and keeps the name behind an extension.
                    renderer = String(gl.getParameter(gl.RENDERER) || "");
                    if (/^webkit webgl$/i.test(renderer)) {
                        const info = gl.getExtension("WEBGL_debug_renderer_info");
                        renderer = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL) || "") : "";
                    }
                    gl.getExtension("WEBGL_lose_context")?.loseContext();
                }
                probed = { webgl: Boolean(gl), software: SOFTWARE.some((name) => name.test(renderer)) };
            } catch {
                probed = { webgl: false, software: false };
            }
        }
        return probed;
    }

    /**
     * Make an element with a class and text. Atlas text only ever reaches the page as text.
     * @param {string} tag
     * @param {string} className
     * @param {string} [text]
     * @returns {HTMLElement}
     */
    function make(tag, className, text) {
        const element = document.createElement(tag);
        element.className = className;
        if (text) {
            element.textContent = text;
        }
        return element;
    }

    /**
     * A player button. `label` names it for screen readers and in its tooltip; `short` is the part of its text a
     * phone leaves out (`.atlas__label`), after the `icon`.
     * @param {string} className Extra classes after `atlas__btn`.
     * @param {string} icon
     * @param {string} label
     * @param {() => void} run
     * @param {string} [short]
     * @returns {HTMLButtonElement}
     */
    function button(className, icon, label, run, short = "") {
        const element = /** @type {HTMLButtonElement} */ (make("button", `atlas__btn ${className}`.trim()));
        element.type = "button";
        setText(element, icon, short);
        element.setAttribute("aria-label", label);
        element.title = label;
        element.addEventListener("click", run);
        return element;
    }

    /**
     * Put a button's icon and the words a phone leaves out.
     * @param {HTMLElement} element
     * @param {string} icon
     * @param {string} short
     */
    function setText(element, icon, short) {
        element.replaceChildren(icon);
        if (short) {
            element.append(make("span", "atlas__label", short));
        }
    }

    /**
     * Whether a key press is meant for a field being typed in.
     * @param {EventTarget | null} target
     * @returns {boolean}
     */
    function typing(target) {
        return target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName));
    }
    // #endregion

    // #region Loading screen
    /** How often the loading screen reads the viewer's own progress. */
    const POLL_MS = 120;
    /** A viewer without a loading screen of its own counts as up this long after its page has loaded. */
    const NO_SCREEN_MS = 1500;
    /** The loading screen never stays up longer than this, whatever the viewer says. */
    const GIVE_UP_MS = 90000;

    /**
     * The loading screen over the frame: what is happening, and a bar of how far along it is.
     * @returns {{ element: HTMLElement, show: (fraction: number, step?: string, note?: string) => void, done: () => void }}
     */
    function loadingScreen() {
        const element = make("div", "atlas__loading");
        const step = make("p", "atlas__loading-step");
        step.setAttribute("role", "status");
        const track = make("div", "atlas__loading-track");
        track.setAttribute("role", "progressbar");
        track.setAttribute("aria-label", "Loading the map");
        track.setAttribute("aria-valuemin", "0");
        track.setAttribute("aria-valuemax", "100");
        const fill = make("div", "atlas__loading-fill");
        track.append(fill);
        const note = make("p", "atlas__loading-note");
        note.setAttribute("aria-hidden", "true");
        element.append(step, track, note);
        let at = 0;
        return {
            element,
            show(fraction, label, detail = "") {
                at = Math.max(at, Math.min(1, fraction));
                fill.style.transform = `scaleX(${at})`;
                track.setAttribute("aria-valuenow", String(Math.round(at * 100)));
                if (label && step.textContent !== label) {
                    step.textContent = label;
                }
                note.textContent = detail;
            },
            done() {
                this.show(1);
                element.classList.add("is-done");
                window.setTimeout(() => element.remove(), 600);
            },
        };
    }

    /**
     * Fetch files into the browser's cache, counting their bytes as they arrive.
     * @param {[string, number][]} files `[url, bytes]`, bytes uncompressed (what a response body reads as).
     * @param {(got: number, total: number) => void} onProgress
     * @returns {Promise<void>} Settles once every file has arrived or failed; a failed one is left to the viewer.
     */
    async function preload(files, onProgress) {
        const total = files.reduce((sum, [, size]) => sum + size, 0);
        /** @type {Map<string, number>} */
        const got = new Map();
        const report = () => onProgress([...got.values()].reduce((sum, n) => sum + n, 0), total);
        await Promise.all(
            files.map(async ([url, size]) => {
                try {
                    const response = await fetch(url, { credentials: "same-origin" });
                    const reader = response.ok ? response.body?.getReader() : undefined;
                    let read = 0;
                    while (reader) {
                        const { done, value } = await reader.read();
                        if (done) {
                            break;
                        }
                        read += value.byteLength;
                        got.set(url, Math.min(read, size));
                        report();
                    }
                } catch {
                    // Offline or refused: the viewer asks again and shows its own error.
                }
                got.set(url, size);
                report();
            }),
        );
    }

    /**
     * Follow the viewer's own loading screen (`#loading` in its page, CodeAtlas src/ui/loading.ts) until the map is up.
     * @param {HTMLIFrameElement} iframe The frame, already pointed at the viewer.
     * @param {(fraction: number, step: string) => void} onReading How far the viewer is (0 to 1) and its step.
     * @param {() => void} onDone Called once, when the map is drawn (or the viewer cannot be followed).
     */
    function followViewer(iframe, onReading, onDone) {
        let loadedAt = 0;
        let finished = false;
        /** @type {number | undefined} */
        let limit;
        const finish = () => {
            if (!finished) {
                finished = true;
                window.clearInterval(timer);
                window.clearTimeout(limit);
                onDone();
            }
        };
        iframe.addEventListener("load", () => {
            loadedAt = performance.now();
        });
        const timer = window.setInterval(() => {
            /** @type {HTMLElement | null} */
            let screen = null;
            try {
                screen = iframe.contentDocument?.getElementById("loading") ?? null;
            } catch {
                // The viewer is on another origin: only its load event can be followed.
            }
            if (screen) {
                if (screen.hidden || screen.classList.contains("loading-done")) {
                    finish();
                    return;
                }
                const fill = /** @type {HTMLElement | null} */ (screen.querySelector(".loading-fill"));
                onReading((parseFloat(fill?.style.width || "0") || 0) / 100, screen.querySelector(".loading-step")?.textContent || "");
            } else if (loadedAt && performance.now() - loadedAt > NO_SCREEN_MS) {
                finish();
            }
        }, POLL_MS);
        limit = window.setTimeout(finish, GIVE_UP_MS);
    }

    /**
     * Sizes for the loading screen's note.
     * @param {number} bytes
     * @returns {string}
     */
    function kB(bytes) {
        return Math.round(bytes / 1024).toLocaleString("en");
    }
    // #endregion

    // #region Graphics card
    /**
     * @typedef {object} Guide Where a browser keeps its graphics acceleration switch (CodeAtlas ui/graphicsGuide.ts).
     * @property {string} name
     * @property {(userAgent: string, brands: string[]) => boolean} match Whether this is the browser in use.
     * @property {string} [address] The settings page to paste into the address bar, where the browser has one.
     * @property {string[]} steps What to do, in order.
     * @property {string} [report] Where the browser says what it draws with, for when the switch is already on.
     */

    const SWITCH = 'Turn on "Use graphics acceleration when available" (or "hardware acceleration")';
    /**
     * @param {string[]} brands
     * @param {string} name
     */
    const branded = (brands, name) => brands.some((brand) => brand.toLowerCase().includes(name));

    /**
     * One entry per browser, checked December 2026 against each browser's help pages; add a browser by adding one.
     * The first whose `match` holds is the reader's own; Chrome is last, as every Chromium browser says "Chrome" too.
     * A page cannot open a browser's settings address, only offer it to copy.
     * @type {Guide[]}
     */
    const GUIDES = [
        { name: "Edge", match: (ua, brands) => branded(brands, "edge") || /\bEdg\//.test(ua), address: "edge://settings/system", steps: ["Open Settings, then System and performance", SWITCH, "Press Restart"], report: "edge://gpu" },
        { name: "Opera", match: (ua, brands) => branded(brands, "opera") || /\bOPR\//.test(ua), address: "opera://settings/system", steps: ["Open Settings, then Advanced, then Browser, and find System", SWITCH, "Press Relaunch"], report: "opera://gpu" },
        { name: "Vivaldi", match: (ua, brands) => branded(brands, "vivaldi") || /Vivaldi/.test(ua), steps: ["Open Settings, then Performance", 'Turn on "Use Hardware Acceleration When Available"', "Restart Vivaldi"], report: "vivaldi://gpu" },
        { name: "Brave", match: (_ua, brands) => branded(brands, "brave"), address: "brave://settings/system", steps: ["Open Settings, then System", SWITCH, "Press Relaunch"], report: "brave://gpu" },
        {
            name: "Firefox",
            match: (ua) => /Firefox\//.test(ua),
            address: "about:preferences#general",
            steps: ["Open Settings, then General, and scroll to Performance", 'Untick "Use recommended performance settings"', 'Tick "Use hardware acceleration when available"', "Restart Firefox"],
            report: "about:support",
        },
        { name: "Safari", match: (ua) => /Safari\//.test(ua) && !/Chrom(e|ium)\//.test(ua), steps: ["Safari has no switch for this: it always uses the graphics card", "Update macOS, or try another browser"] },
        { name: "Chrome", match: (ua, brands) => branded(brands, "chrome") || branded(brands, "chromium") || /Chrom(e|ium)\//.test(ua), address: "chrome://settings/system", steps: ["Open Settings, then System", SWITCH, "Press Relaunch"], report: "chrome://gpu" },
    ];

    /**
     * The guide for the browser in use, or null when it is none of the ones known.
     * @returns {Guide | null}
     */
    function guideHere() {
        const data = /** @type {{ userAgentData?: { brands?: { brand: string }[] } }} */ (/** @type {unknown} */ (navigator)).userAgentData;
        const brands = (data?.brands || []).map((entry) => entry.brand);
        return GUIDES.find((guide) => guide.match(navigator.userAgent, brands)) || null;
    }

    /** The warning before the map loads is shown once a session; the one in the HUD stays. */
    const SEEN = "atlas-graphics-seen";

    /**
     * Whether to warn about drawing in software. `?graphics-notice=on` on the page shows the warning whatever draws
     * and `=off` never, as in the viewer; browsers driven by scripts (screenshots, tests) are not warned.
     * @param {boolean} software
     * @returns {boolean}
     */
    function warnFor(software) {
        const forced = new URLSearchParams(location.search).get("graphics-notice");
        if (forced === "on" || forced === "off") {
            return forced === "on";
        }
        return software && !navigator.webdriver;
    }

    /**
     * Copy a settings address, saying so on the button for a moment.
     * @param {HTMLButtonElement} element
     * @param {string} address
     */
    function copyAddress(element, address) {
        const was = element.textContent || "";
        const say = (/** @type {string} */ text) => {
            element.textContent = text;
            window.setTimeout(() => {
                element.textContent = was;
            }, 1800);
        };
        navigator.clipboard?.writeText(address).then(
            () => say("copied: paste it in the address bar"),
            () => say(address),
        ) ?? say(address);
    }

    /**
     * The card with the steps to turn graphics acceleration on, for this browser and, a click away, the others.
     * @param {() => void} onClose
     * @returns {HTMLElement}
     */
    function graphicsHelp(onClose) {
        const card = make("section", "atlas__gpu-help");
        card.id = `atlas-gpu-help-${Math.random().toString(36).slice(2, 8)}`;
        card.setAttribute("aria-label", "Turning graphics acceleration on");
        card.hidden = true;

        /** @param {Guide | null} guide */
        function draw(guide) {
            const close = button("atlas__btn--quiet", "✕", "Close", onClose);
            close.style.float = "right";
            const parts = [close, make("h3", "", "The map is drawn without the graphics card"), make("p", "", "This browser has its graphics (hardware) acceleration off, so the 3D map moves at a few frames a second.")];
            if (guide) {
                parts.push(make("p", "", `To turn it on in ${guide.name}:`));
                const list = make("ol", "");
                guide.steps.forEach((step) => list.append(make("li", "", step)));
                parts.push(list);
                if (guide.address) {
                    const line = make("p", "");
                    const copy = /** @type {HTMLButtonElement} */ (make("button", "atlas__btn", "copy the settings address"));
                    copy.type = "button";
                    copy.addEventListener("click", () => copyAddress(copy, /** @type {string} */ (guide.address)));
                    line.append("Settings page: ", make("code", "", guide.address), " ", copy);
                    parts.push(line);
                }
                if (guide.report) {
                    const line = make("p", "");
                    line.append("Already on? ", make("code", "", guide.report), " says what the browser draws with.");
                    parts.push(line);
                }
            } else {
                parts.push(make("p", "", "Look in this browser's settings for graphics or hardware acceleration and turn it on."));
            }
            const others = make("div", "atlas__gpu-others", "another browser:");
            GUIDES.filter((other) => other !== guide).forEach((other) => {
                const pick = /** @type {HTMLButtonElement} */ (make("button", "atlas__btn", other.name));
                pick.type = "button";
                pick.addEventListener("click", () => draw(other));
                others.append(pick);
            });
            parts.push(others);
            card.replaceChildren(...parts);
        }
        draw(guideHere());
        return card;
    }

    /**
     * The warning over the frame before the map loads: what to expect, the fix, and a way on.
     * @param {boolean} story Whether the visitor asked for a story (the button says "watch anyway").
     * @param {() => void} onHelp Opens the steps.
     * @param {() => void} onGo Goes on and loads the map.
     * @returns {HTMLElement}
     */
    function preflight(story, onHelp, onGo) {
        const element = make("div", "atlas__preflight");
        element.setAttribute("role", "alertdialog");
        element.setAttribute("aria-label", "Graphics acceleration is off");
        const guide = guideHere();
        const actions = make("div", "atlas__preflight-actions");
        const go = button("atlas__btn--accent", story ? "▶ watch anyway" : "▶ open the map anyway", "Load the map anyway", onGo);
        go.style.padding = "0 16px";
        actions.append(go, button("", "how to turn it on", "How to turn graphics acceleration on", onHelp));
        if (guide?.address) {
            const copy = button("", "copy the settings address", `Copy ${guide.address}`, () => copyAddress(copy, /** @type {string} */ (guide.address)));
            actions.append(copy);
        }
        element.append(
            make("p", "atlas__preflight-kicker", "⚠ graphics acceleration is off"),
            make("p", "atlas__preflight-title", "The map will run slowly in this browser"),
            make(
                "p",
                "atlas__preflight-text",
                `It is a 3D map, and this browser is drawing without the graphics card, so it will move at a few frames a second. Turning graphics acceleration on${guide && guide.name !== "Safari" ? ` in ${guide.name}'s settings` : " in the browser's settings"} takes a minute and fixes it.`,
            ),
            actions,
        );
        return element;
    }
    // #endregion

    // #region Depth
    /**
     * @typedef {object} View What the viewer says about the map, as its `view` message (CodeAtlas story/host.ts).
     * @property {{ label: string, count: number }[]} levels How far the map can be opened, closed first.
     * @property {number} level How far it is opened now.
     * @property {{ name: string, label: string }[]} layouts The layouts it can draw.
     * @property {string} layout The one it draws now.
     */

    const SVG = "http://www.w3.org/2000/svg";
    /** How long the note under the plates stays after a change. */
    const NOTE_MS = 2200;

    /**
     * How far the map is opened, drawn as a stack of plates: one per level, the top one the map closed, the one it is
     * opened to lit and those above it washed. Beside it the level's number, name and parts, and small ▲ fold and ▼ open
     * steps stacked to go a level up or down. A note under it says where each change went and how much it added or folded.
     * @param {(level: number) => void} go Asks the viewer for a level.
     * @returns {{ element: HTMLElement, draw: (view: View) => void, step: (way: number) => void }}
     */
    function depthControl(go) {
        const element = make("div", "atlas__depth");
        element.setAttribute("role", "group");
        element.setAttribute("aria-label", "How far the map is opened");
        element.hidden = true;
        const plates = document.createElementNS(SVG, "svg");
        plates.setAttribute("class", "atlas__plates");
        plates.setAttribute("aria-hidden", "true");
        const of = make("span", "atlas__depth-of");
        const name = make("span", "atlas__depth-name");
        name.setAttribute("aria-live", "polite");
        const parts = make("span", "atlas__depth-parts");
        const text = make("div", "atlas__depth-text");
        text.append(of, name, parts);
        const top = make("div", "atlas__depth-top");
        top.append(plates, text);
        const fold = button("", "▲", "Fold the map a level ([)", () => step(-1));
        const open = button("", "▼", "Open the map a level (])", () => step(1));
        const steps = make("div", "atlas__depth-steps");
        steps.append(fold, open);
        const note = make("p", "atlas__depth-note");
        note.setAttribute("aria-hidden", "true");
        element.append(top, steps, note);

        /** @type {{ label: string, count: number }[]} */
        let levels = [];
        /** The level drawn, which runs ahead of the viewer's answer for a moment after a click. */
        let level = 0;
        let noting = 0;

        /** Draw the stack for the number of levels: plates 16 apart, closer when there are many. */
        function drawPlates() {
            const gap = levels.length > 1 ? Math.min(16, 68 / (levels.length - 1)) : 0;
            const height = 28 + gap * (levels.length - 1);
            plates.setAttribute("viewBox", `0 0 80 ${height}`);
            plates.replaceChildren(
                ...levels.map((_, i) => {
                    const y = 4 + gap * i;
                    const path = document.createElementNS(SVG, "path");
                    path.setAttribute("d", `M40 ${y} L74 ${y + 10} L40 ${y + 20} L6 ${y + 10} Z`);
                    return path;
                }),
            );
        }

        /**
         * @param {number} at
         * @param {number} from The level before, for the note; the same as `at` for none.
         */
        function drawLevel(at, from) {
            [...plates.children].forEach((path, i) => path.setAttribute("class", i === at ? "is-on" : i < at ? "is-above" : ""));
            const here = levels[at];
            of.textContent = `level ${at + 1} of ${levels.length}`;
            name.textContent = here?.label || "";
            name.title = here?.label || "";
            parts.textContent = here ? `${here.count.toLocaleString("en")} part${here.count === 1 ? "" : "s"} shown` : "";
            fold.disabled = at <= 0;
            open.disabled = at >= levels.length - 1;
            if (from !== at && here) {
                const change = here.count - (levels[from]?.count ?? 0);
                note.textContent = `${at > from ? "▼" : "▲"} ${here.label} · ${change >= 0 ? "+" : "−"}${Math.abs(change).toLocaleString("en")} parts`;
                note.classList.add("is-on");
                window.clearTimeout(noting);
                noting = window.setTimeout(() => note.classList.remove("is-on"), NOTE_MS);
            }
        }

        /** @param {number} way -1 folds a level, 1 opens one. */
        function step(way) {
            const at = level + way;
            if (at < 0 || at >= levels.length) {
                return;
            }
            const from = level;
            level = at;
            drawLevel(at, from);
            go(at);
        }

        return {
            element,
            step,
            draw(view) {
                const from = level;
                const same = levels.length === view.levels.length;
                levels = view.levels;
                level = view.level;
                if (!same) {
                    drawPlates();
                }
                drawLevel(view.level, same ? from : view.level);
                element.hidden = levels.length < 2;
            },
        };
    }
    // #endregion

    // #region Layout switch
    /** Icons for the layouts this site knows; any other layout the viewer offers is a button with its name. */
    const LAYOUT_ICONS = {
        circuit:
            '<svg class="atlas__icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="1.5" pathLength="1"/><path d="M9.5 3.5v3.5M12 3.5v3.5M14.5 3.5v3.5M9.5 17v3.5M12 17v3.5M14.5 17v3.5M3.5 9.5H7M3.5 12H7M3.5 14.5H7M17 9.5h3.5M17 12h3.5M17 14.5h3.5" pathLength="1"/><rect class="atlas__icon-life" x="9.5" y="9.5" width="5" height="5" rx=".6"/></svg>',
        factory:
            '<svg class="atlas__icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 20.5V11l4.5 3v-3l4.5 3v-3l4.5 3V4.5h3.5v16Z" pathLength="1"/><path d="M6 17.5h2M10.5 17.5h2" pathLength="1"/><circle class="atlas__icon-life atlas__icon-smoke" cx="18.2" cy="2.6" r="1.3"/><circle class="atlas__icon-life atlas__icon-smoke" cx="19.6" cy="1.2" r="1"/></svg>',
    };
    /** How long a layout icon takes to draw itself after a switch (base.css `atlas-draw`, with its delay). */
    const DRAW_MS = 900;

    /**
     * The layout pill in the player's bar: a red thumb springs under the layout drawn, and the new icon draws itself.
     * @param {(layout: string) => void} pick Asks the viewer for a layout.
     * @returns {{ element: HTMLElement, draw: (view: View) => void }}
     */
    function layoutSwitch(pick) {
        const element = make("div", "atlas__layouts");
        element.setAttribute("role", "group");
        element.setAttribute("aria-label", "Layout");
        element.hidden = true;
        let names = "";
        let on = "";
        let drawing = 0;

        /**
         * Mark the layout drawn; `animate` plays the thumb's spring and the new icon drawing itself.
         * @param {string} layout
         * @param {boolean} animate
         */
        function mark(layout, animate) {
            on = layout;
            const buttons = [...element.querySelectorAll("button")];
            const index = Math.max(0, buttons.findIndex((b) => b.dataset.layout === layout));
            element.style.setProperty("--at", String(index));
            buttons.forEach((b, i) => {
                b.setAttribute("aria-pressed", String(i === index));
                b.classList.toggle("is-on", i === index);
            });
            if (animate) {
                element.classList.remove("is-drawing");
                void element.offsetWidth;
                element.classList.add("is-drawing");
                window.clearTimeout(drawing);
                drawing = window.setTimeout(() => element.classList.remove("is-drawing"), DRAW_MS);
            }
        }

        /** @param {View} view */
        function build(view) {
            element.replaceChildren(make("span", "atlas__layouts-thumb"));
            element.style.setProperty("--count", String(view.layouts.length));
            // Circuit first, then factory, as the site lists them; any other layout after them, in the viewer's order.
            const known = Object.keys(LAYOUT_ICONS);
            const rank = (/** @type {string} */ key) => (known.includes(key) ? known.indexOf(key) : known.length);
            [...view.layouts].sort((a, b) => rank(a.name) - rank(b.name)).forEach(({ name: key, label }) => {
                const b = /** @type {HTMLButtonElement} */ (make("button", "atlas__layout"));
                b.type = "button";
                b.dataset.layout = key;
                b.setAttribute("aria-label", `${label} layout`);
                b.title = label;
                const icon = Object.prototype.hasOwnProperty.call(LAYOUT_ICONS, key) ? LAYOUT_ICONS[/** @type {keyof typeof LAYOUT_ICONS} */ (key)] : "";
                if (icon) {
                    b.innerHTML = icon;
                } else {
                    b.textContent = label;
                    b.classList.add("atlas__layout--word");
                }
                b.addEventListener("click", () => {
                    if (on !== key) {
                        mark(key, true);
                        pick(key);
                    }
                });
                element.append(b);
            });
            element.hidden = view.layouts.length < 2;
        }

        return {
            element,
            draw(view) {
                const now = view.layouts.map((l) => `${l.name}:${l.label}`).join("|");
                const changed = Boolean(on) && view.layout !== on;
                if (now !== names) {
                    names = now;
                    build(view);
                }
                mark(view.layout, changed);
            },
        };
    }
    // #endregion

    // #region Story
    /**
     * @typedef {{ label: string, kind: string, pass: string | null, stops?: number }} Chapter
     * @typedef {{ to: string, from: string | null, text: string, written: boolean }} Reason
     *   Why the story came to this stop, as the map shows it while it travels there.
     * @typedef {{ ways: { when: string, what: string, why: string | null, chapters: number }[], taken: number,
     *   waiting: boolean }} Fork
     *   At a decision: the ways out, which one is taken, and whether the map stopped to ask.
     * @typedef {{ to: string, why: string | null, when: string }} Ask
     *   Before a step that does not always happen: the map asks whether to go there.
     * @typedef {{ story: { id: string, name: string, summary: string | null } | null, chapters?: Chapter[],
     *   chapter?: number, stop?: number, stops?: number, caption?: string, reason?: Reason | null,
     *   fork?: Fork | null, ask?: Ask | null, playing?: boolean, seconds?: number }} Reading
     *   Where the viewer is in a story, as its `story` message (CodeAtlas story/dock.ts).
     * @typedef {{ id: string, name: string, summary: string }} Listed A story the page lists.
     */

    /** Marks after a chapter's number on the timeline: a decision, a moment. */
    const KIND_MARKS = { choice: " ◆", moment: " ◇" };
    const KIND_NAMES = { choice: "a choice", moment: "a moment", repeat: "a loop", together: "at once", flow: "" };

    /**
     * What the map is asking, said in the caption: the map itself has the card with the choices.
     * @param {Reading} reading
     * @returns {string}
     */
    function askedOf(reading) {
        if (reading.fork?.waiting) {
            return "◆ Pick a way on the map";
        }
        if (reading.ask) {
            const when = reading.ask.when.trim().replace(/^only\s+/i, "").replace(/\.$/, "");
            return `↯ Next stop only ${/^(if|when|while|once|after|before|unless)\b/i.test(when) ? when : `when ${when}`}: go or skip on the map`;
        }
        return "";
    }

    /**
     * The story parts of the player: the caption in the HUD, the dock along its foot (a story's timeline, or the
     * stories to pick from), and the two lists the dock opens over the map (the chapters, the stories).
     * @param {Listed[]} stories
     * @param {(command: Record<string, unknown>) => void} send Sends a command to the viewer.
     * @param {(id: string | null) => void} onStory Told which story is open, or null.
     * @returns {{ caption: HTMLElement, dock: HTMLElement, menus: HTMLElement[], draw: (reading: Reading) => void,
     *   closeMenus: () => boolean }}
     */
    function storyParts(stories, send, onStory) {
        const caption = make("div", "atlas__caption");
        caption.hidden = true;
        caption.setAttribute("aria-live", "polite");
        const dock = make("div", "atlas__dock");
        dock.setAttribute("role", "group");
        dock.setAttribute("aria-label", "Story");
        dock.hidden = stories.length === 0;

        /** @type {Reading} */
        let reading = { story: null };

        // The lists the dock opens over the map.
        const chapterMenu = make("div", "atlas__menu");
        chapterMenu.id = "atlas-chapters";
        chapterMenu.hidden = true;
        const storyMenu = make("div", "atlas__menu");
        storyMenu.id = "atlas-stories";
        storyMenu.hidden = true;
        /** @type {HTMLButtonElement[]} */
        let toggles = [];

        /** Close the lists; says whether one was open. */
        function closeMenus() {
            const was = !chapterMenu.hidden || !storyMenu.hidden;
            chapterMenu.hidden = true;
            storyMenu.hidden = true;
            toggles.forEach((toggle) => toggle.setAttribute("aria-expanded", "false"));
            return was;
        }

        /**
         * A button that opens one list and closes the other.
         * @param {HTMLButtonElement} toggle
         * @param {HTMLElement} menu
         * @param {() => void} fill
         */
        function opens(toggle, menu, fill) {
            toggle.setAttribute("aria-controls", menu.id);
            toggle.setAttribute("aria-expanded", "false");
            toggle.addEventListener("click", () => {
                const open = menu.hidden;
                closeMenus();
                if (open) {
                    fill();
                    menu.hidden = false;
                    toggle.setAttribute("aria-expanded", "true");
                    /** @type {HTMLElement | null} */ (menu.querySelector("[aria-current]") || menu.querySelector("button"))?.focus();
                }
            });
            toggles.push(toggle);
        }

        /**
         * A list's row.
         * @param {string} mark
         * @param {string} label
         * @param {string} sub
         * @param {boolean} current
         * @param {() => void} run
         * @returns {HTMLLIElement}
         */
        function row(mark, label, sub, current, run) {
            const item = /** @type {HTMLLIElement} */ (make("li", ""));
            const b = make("button", "atlas__menu-item");
            b.setAttribute("type", "button");
            if (current) {
                b.setAttribute("aria-current", "true");
            }
            const text = make("span", "atlas__menu-text");
            text.append(make("span", "", label));
            if (sub) {
                text.append(make("span", "atlas__menu-sub", sub));
            }
            b.append(make("span", "atlas__menu-mark", mark), text);
            b.addEventListener("click", () => {
                closeMenus();
                run();
            });
            item.append(b);
            return item;
        }

        function fillChapters() {
            const chapters = reading.chapters || [];
            const at = reading.chapter ?? -1;
            const list = make("ol", "atlas__menu-list");
            list.append(row(at < 0 ? "▸" : "··", "The whole route", reading.story?.summary || "", at < 0, () => send({ type: "chapter", chapter: -1 })));
            chapters.forEach((chapter, i) => {
                list.append(row(i < at ? "✓" : i === at ? "▸" : two(i + 1), chapter.label, chapter.pass ? `↻ ${chapter.pass}` : "", i === at, () => send({ type: "chapter", chapter: i })));
            });
            chapterMenu.replaceChildren(make("p", "atlas__menu-head", `◆ ${reading.story?.name || ""} · ${chapters.length} chapters`), list);
        }

        function fillStories() {
            const list = make("ol", "atlas__menu-list");
            stories.forEach((story, i) => {
                const current = story.id === reading.story?.id;
                list.append(row(current ? "▸" : two(i + 1), story.name, story.summary, current, () => send({ type: "open", story: story.id, play: true })));
            });
            list.append(row("◇", "Explore freely", "Leave the story and move around the map yourself", !reading.story, () => send({ type: "close" })));
            storyMenu.replaceChildren(make("p", "atlas__menu-head", `${stories.length} stor${stories.length === 1 ? "y" : "ies"} through the code`), list);
        }

        // The dock while a story is open: play, back, next, the timeline, where it is, and the two lists.
        const play = button("atlas__btn--accent", "▶", "Play the story", () => send({ type: reading.playing ? "pause" : "play" }));
        const back = button("", "‹", "The chapter before", () => send({ type: "back" }));
        const next = button("", "›", "The next chapter", () => send({ type: "next" }));
        const track = make("div", "atlas__track");
        track.setAttribute("role", "group");
        track.setAttribute("aria-label", "Chapters");
        const tip = make("div", "atlas__tip");
        tip.hidden = true;
        const count = make("span", "atlas__count");
        const chapterList = button("atlas__btn--quiet", "☰", "All the chapters", () => {}, " chapters");
        const storyList = button("atlas__btn--quiet", "◆", "All the stories", () => {}, " stories ▴");
        opens(chapterList, chapterMenu, fillChapters);
        opens(storyList, storyMenu, fillStories);
        const playing = [play, back, next, make("span", "atlas__dock-spacer"), track, count, chapterList, storyList];

        // The dock with no story open: the stories to pick from.
        const pick = button("", "◆", "Pick a story", () => {}, ` ${stories.length} stor${stories.length === 1 ? "y" : "ies"} · pick one ▴`);
        opens(pick, storyMenu, fillStories);
        const free = make("span", "atlas__dock-note", "or explore freely: the map is yours");
        const choosing = [pick, free];

        /** @type {HTMLButtonElement[]} */
        let segments = [];
        /** The story and chapters the timeline is drawn for, so a step only updates it. */
        let shape = "";
        /** The story and chapter the open list was last drawn for. */
        let listed = "";

        /**
         * Name a chapter above the timeline, over its segment.
         * @param {number} i
         */
        function showTip(i) {
            const chapter = reading.chapters?.[i];
            const segment = segments[i];
            if (!chapter || !segment) {
                return;
            }
            const kind = KIND_NAMES[/** @type {keyof typeof KIND_NAMES} */ (chapter.kind)] || "";
            const head = make("b", "", `${two(i + 1)}${kind ? ` · ${kind}` : ""}${chapter.pass ? ` · ${chapter.pass}` : ""}`);
            tip.replaceChildren(head, chapter.label);
            tip.hidden = false;
            const middle = segment.offsetLeft + segment.offsetWidth / 2;
            const left = Math.max(0, Math.min(track.clientWidth - tip.offsetWidth, middle - tip.offsetWidth / 2));
            tip.style.left = `${left}px`;
        }

        /** Draw the timeline for a newly opened story: a segment per chapter, as long as its stops. */
        function buildTrack() {
            const chapters = reading.chapters || [];
            segments = chapters.map((chapter, i) => {
                const segment = /** @type {HTMLButtonElement} */ (make("button", "atlas__seg"));
                segment.type = "button";
                segment.style.flexGrow = String(Math.max(1, chapter.stops || 1));
                segment.setAttribute("aria-label", `Chapter ${i + 1}: ${chapter.label}`);
                const bar = make("span", "atlas__seg-bar");
                bar.append(make("span", "atlas__seg-fill"));
                segment.append(make("span", "atlas__seg-mark", `${two(i + 1)}${KIND_MARKS[/** @type {keyof typeof KIND_MARKS} */ (chapter.kind)] || ""}`), bar);
                segment.addEventListener("click", () => send({ type: "chapter", chapter: i }));
                segment.addEventListener("pointerenter", () => showTip(i));
                segment.addEventListener("focus", () => showTip(i));
                segment.addEventListener("pointerleave", () => {
                    tip.hidden = true;
                });
                segment.addEventListener("blur", () => {
                    tip.hidden = true;
                });
                return segment;
            });
            track.replaceChildren(...segments, tip);
        }

        /** Draw the caption: the story on its overview, or the chapter being read. */
        function drawCaption() {
            const story = /** @type {NonNullable<Reading["story"]>} */ (reading.story);
            const chapters = reading.chapters || [];
            const at = reading.chapter ?? -1;
            const index = stories.findIndex((s) => s.id === story.id);
            const which = index >= 0 ? `story ${index + 1} of ${stories.length}` : "";
            const chapter = chapters[at];
            if (!chapter) {
                const minutes = Math.max(1, Math.round((reading.seconds || 0) / 60));
                const head = ["◆ " + (which || "a story"), ...(chapters.length ? [`${chapters.length} chapters`, `about ${minutes} min`] : [])].join(" · ");
                const title = make("p", "atlas__caption-title", story.name);
                title.title = story.summary || story.name;
                caption.replaceChildren(make("p", "atlas__caption-kicker", head), title);
                return;
            }
            const head = [`${two(at + 1)} / ${two(chapters.length)}`, ...(chapter.pass ? [`↻ ${chapter.pass}`] : []), ...(which ? [which] : [])].join(" · ");
            // One line for the chapter, so the row stays short: its sentence is the title's tooltip.
            const title = make("p", "atlas__caption-title", chapter.label);
            title.title = reading.caption && reading.caption !== chapter.label ? reading.caption : chapter.label;
            caption.replaceChildren(make("p", "atlas__caption-kicker", head), title, make("p", "atlas__caption-ask", askedOf(reading)));
        }

        /** @param {Reading} next */
        function draw(next) {
            reading = next;
            if (!reading.story) {
                shape = "";
                caption.hidden = true;
                dock.replaceChildren(...choosing);
                dock.classList.remove("is-story");
                onStory(null);
            } else {
                const chapters = reading.chapters || [];
                const key = `${reading.story.id}|${chapters.map((chapter) => `${chapter.label}:${chapter.stops || 1}`).join("|")}`;
                if (key !== shape) {
                    shape = key;
                    buildTrack();
                    dock.replaceChildren(...playing);
                    dock.classList.add("is-story");
                }
                const at = reading.chapter ?? -1;
                segments.forEach((segment, i) => {
                    const stops = Math.max(1, reading.stops || 1);
                    const fill = i < at ? 1 : i === at ? Math.min(1, ((reading.stop ?? 0) + 1) / stops) : 0;
                    segment.style.setProperty("--fill", String(fill));
                    segment.classList.toggle("is-done", i < at);
                    segment.classList.toggle("is-now", i === at);
                    if (i === at) {
                        segment.setAttribute("aria-current", "step");
                    } else {
                        segment.removeAttribute("aria-current");
                    }
                });
                count.textContent = chapters.length ? `${at < 0 ? "··" : two(at + 1)}/${two(chapters.length)}` : "";
                setText(play, reading.playing ? "❚❚" : "▶", "");
                play.setAttribute("aria-label", reading.playing ? "Pause the story" : "Play the story");
                play.title = play.getAttribute("aria-label") || "";
                back.disabled = at < 0;
                next.disabled = chapters.length > 0 && at >= chapters.length - 1;
                caption.hidden = false;
                drawCaption();
                onStory(reading.story.id);
            }
            // An open list is drawn again only when the place changes, so a step while it is open keeps its focus.
            const place = `${reading.story?.id || ""}|${reading.chapter ?? -1}`;
            if (place !== listed) {
                listed = place;
                if (!chapterMenu.hidden) {
                    fillChapters();
                }
                if (!storyMenu.hidden) {
                    fillStories();
                }
            }
        }

        draw(reading);
        return { caption, dock, menus: [chapterMenu, storyMenu], draw, closeMenus };
    }
    // #endregion

    // #region Theater
    /** How long growing and shrinking take; base.css's `--grow-ms` default says the same. */
    const GROW_MS = 650;

    /**
     * Grow the player in place, and put it back, like a video site's theater mode: it stays in the page (nothing over
     * it, the page still scrolls), spans the window edge to edge and grows as tall as 16:9 allows (a phone: as tall as
     * it can), never taller than the window less the status bar. The page glides to it over the same time the player grows, so the two read as
     * one move. The sizes are measured here and set as custom properties, which base.css animates to. The frame
     * never leaves its parent, which would reload the map.
     * @param {HTMLElement} panel The section.
     * @param {HTMLElement} stage The player.
     * @param {HTMLElement} screen The map's box inside it, whose height changes.
     * @param {(on: boolean) => void} onChange Told after each change.
     * @returns {{ enter: () => void, leave: () => void, on: () => boolean }}
     */
    function grower(panel, stage, screen, onChange) {
        let on = false;
        /** The glide under way, stopped when the reader scrolls themselves. */
        let gliding = 0;

        /** Work out the grown box for the window as it is now. */
        function measure() {
            const width = document.documentElement.clientWidth;
            stage.style.setProperty("--grow-w", `${width}px`);
            stage.style.setProperty("--grow-x", `${-panel.getBoundingClientRect().left}px`);
            const status = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--status-height")) || 0;
            // The HUD, the dock and the borders keep their height; the map takes the rest, up to 16:9 where the window is
            // wide (on a phone held upright 16:9 would be smaller than the player already is).
            const chrome = stage.offsetHeight - screen.offsetHeight;
            const widest = width >= 700 ? (width * 9) / 16 : Infinity;
            const room = Math.min(window.innerHeight - status - chrome, widest);
            stage.style.setProperty("--grow-h", `${Math.round(Math.max(320, room))}px`);
        }

        /**
         * Scroll the page to `top` over GROW_MS, eased like the growth (base.css's curve, near enough).
         * @param {number} top
         */
        function glide(top) {
            cancelAnimationFrame(gliding);
            const from = window.scrollY;
            if (still() || Math.abs(top - from) < 2) {
                window.scrollTo(0, top);
                return;
            }
            const begun = performance.now();
            const step = (now) => {
                const t = Math.min(1, (now - begun) / GROW_MS);
                window.scrollTo(0, from + (top - from) * (1 - (1 - t) ** 4));
                gliding = t < 1 ? requestAnimationFrame(step) : 0;
            };
            gliding = requestAnimationFrame(step);
        }

        const stopGlide = () => cancelAnimationFrame(gliding);
        window.addEventListener("wheel", stopGlide, { passive: true });
        window.addEventListener("touchstart", stopGlide, { passive: true });

        window.addEventListener("resize", () => {
            if (on) {
                measure();
            }
        });

        function enter() {
            if (on) {
                return;
            }
            on = true;
            measure();
            panel.classList.add("is-big");
            document.documentElement.classList.add("atlas-grown");
            glide(Math.max(0, window.scrollY + stage.getBoundingClientRect().top));
            onChange(true);
        }

        function leave() {
            if (!on) {
                return;
            }
            on = false;
            stopGlide();
            panel.classList.remove("is-big");
            document.documentElement.classList.remove("atlas-grown");
            onChange(false);
        }

        return { enter, leave, on: () => on };
    }
    // #endregion

    // #region Backdrop hold
    /**
     * Hold the animated background still while the player is on screen on a phone (720 px or narrower), or grown to
     * the window anywhere: the stars, the aurora and the turning Earth would otherwise keep redrawing behind a map that
     * covers them, on the same graphics chip the map needs. backdrop.js and base.css read `html.bd-hold`.
     * @param {HTMLElement} stage The player.
     * @returns {() => void} Works the hold out again (call it when the player grows or shrinks).
     */
    function holdBackdrop(stage) {
        const narrow = matchMedia("(max-width: 720px)");
        let seen = false;
        const apply = () => {
            const grown = document.documentElement.classList.contains("atlas-grown");
            document.documentElement.classList.toggle("bd-hold", seen && (narrow.matches || grown));
        };
        new IntersectionObserver(([entry]) => {
            seen = entry.isIntersecting;
            apply();
        }, { threshold: 0.25 }).observe(stage);
        narrow.addEventListener("change", apply);
        return apply;
    }
    // #endregion

    // #region Panel
    /**
     * Wire up one atlas panel.
     * @param {HTMLElement} panel Element carrying data-atlas and data-atlas-embed.
     * @returns {{ show: (view: string) => void, play: (story: string) => void, runs: () => boolean } | null} Opens the
     *   player in the page at a view (a viewer hash, "" for the default) or playing a story; `runs` says whether the
     *   viewer can run here, and must be true before the other two are called. Null when the panel is incomplete.
     */
    function setUp(panel) {
        const stage = /** @type {HTMLElement | null} */ (panel.querySelector("[data-atlas-stage]"));
        const frame = /** @type {HTMLElement | null} */ (panel.querySelector("[data-atlas-frame]"));
        const open = /** @type {HTMLAnchorElement | null} */ (panel.querySelector("[data-atlas-open]"));
        const watch = panel.querySelector("[data-atlas-watch]");
        const hint = panel.querySelector("[data-atlas-hint]");
        const command = panel.querySelector("[data-atlas-command]");
        const embed = panel.dataset.atlasEmbed;
        if (!stage || !frame || !open || !embed) {
            return null;
        }
        /** @type {Listed[]} */
        const stories = [...panel.querySelectorAll("[data-atlas-stories] [data-atlas-story]")].map((item) => ({
            id: item.getAttribute("data-atlas-story") || "",
            name: item.querySelector(".atlas__story-name")?.textContent || "",
            summary: item.querySelector(".atlas__story-summary")?.textContent || "",
        }));
        /** With stories the viewer is opened with `stories=page` (core/atlas.py) and talks to the player. */
        const talks = stories.length > 0;

        // The frame's address: the player draws the depth plates and the layout switch (`corner=page`) when the viewer
        // talks to it, and the graphics warning always (`graphics-notice=off`), so the frame leaves its own out.
        const address = new URL(embed, location.href);
        if (talks) {
            address.searchParams.set("corner", "page");
        }
        address.searchParams.set("graphics-notice", "off");
        // For checking a phone with no developer tools at hand: `?atlas-stats=1` on the page shows the viewer's frame
        // rate readout, and `?atlas-look=full` or `lite` picks the look its phone check would (CodeAtlas scene/graphics.ts).
        const asked = new URLSearchParams(location.search);
        if (asked.get("atlas-stats") === "1") {
            address.searchParams.set("stats", "1");
        }
        const look = asked.get("atlas-look");
        if (look === "full" || look === "lite") {
            address.searchParams.set("look", look);
        }
        const origin = address.origin;
        const fullUrl = open.href;
        const opened = command?.textContent || "";

        /**
         * Whether the viewer can run in the frame. When it cannot, the hint says so and the links keep their default:
         * the full-screen viewer in a new tab.
         * @returns {boolean}
         */
        function runs() {
            if (probe().webgl) {
                return true;
            }
            if (hint) {
                hint.textContent = "This browser can't run the 3D viewer here; open it full screen to try.";
            }
            return false;
        }

        /** @type {HTMLIFrameElement | null} */
        let iframe = null;
        /** The viewer has said it is up; commands sent before then wait here. */
        let ready = false;
        /** @type {Record<string, unknown>[]} */
        let waiting = [];

        /** @param {Record<string, unknown>} message */
        function send(message) {
            if (!iframe?.contentWindow || !ready) {
                waiting.push(message);
                return;
            }
            iframe.contentWindow.postMessage({ target: "codeatlas", ...message }, origin);
        }

        /**
         * @type {{ depth: ReturnType<typeof depthControl>, layouts: ReturnType<typeof layoutSwitch>,
         *   story: ReturnType<typeof storyParts>, gpu: HTMLButtonElement, help: HTMLElement, over: HTMLElement,
         *   size: HTMLButtonElement, grow: ReturnType<typeof grower> } | null}
         */
        let player = null;

        /** @param {string | null} id The story open, or null. */
        function saySlug(id) {
            if (command) {
                command.textContent = id ? `atlas play ${panel.dataset.atlasSlug} --story ${id}` : opened;
            }
        }

        /** @param {boolean} [show] Show or hide the steps for turning graphics acceleration on; toggles without. */
        function toggleHelp(show) {
            if (!player) {
                return;
            }
            const on = show ?? player.help.hidden;
            player.help.hidden = !on;
            player.gpu.setAttribute("aria-expanded", String(on));
        }

        /** Show the warning in the HUD: the browser draws the map in software. */
        function warn() {
            if (player) {
                player.gpu.hidden = false;
            }
        }

        /**
         * Turn the stage into the player, around the frame (which stays where it is in the page): the HUD, one row above
         * the map with how far it is opened, the chapter and the tools; the screen with the map and the lists over it;
         * and the dock.
         */
        function build() {
            if (player || !stage || !frame) {
                return;
            }
            const help = graphicsHelp(() => toggleHelp(false));
            const gpu = button("atlas__gpu", "⚠", "Graphics acceleration is off: how to turn it on", () => toggleHelp(), " graphics card off");
            gpu.hidden = true;
            gpu.setAttribute("aria-controls", help.id);
            gpu.setAttribute("aria-expanded", "false");
            const depth = depthControl((level) => send({ type: "depth", level }));
            const layouts = layoutSwitch((layout) => send({ type: "layout", layout }));
            const full = make("a", "atlas__hud-full", "↗");
            full.setAttribute("href", fullUrl);
            full.setAttribute("target", "_blank");
            full.setAttribute("rel", "noopener");
            full.setAttribute("aria-label", "Open the map full screen in a new tab");
            full.title = full.getAttribute("aria-label") || "";
            const size = button("", "⤢", "Grow the map to the window", () => (room.on() ? room.leave() : room.enter()));
            const story = storyParts(stories, send, saySlug);

            const hud = make("div", "atlas__hud");
            const hudDepth = make("div", "atlas__hud-depth");
            hudDepth.append(depth.element);
            const hudStory = make("div", "atlas__hud-story");
            hudStory.append(story.caption);
            const hudTools = make("div", "atlas__hud-tools");
            hudTools.append(gpu, layouts.element, full, size);
            hud.append(hudDepth, hudStory, hudTools);

            const screen = make("div", "atlas__screen");
            const over = make("div", "atlas__over");
            over.append(...story.menus, help);
            stage.prepend(hud);
            stage.append(screen);
            // The frame moves into the screen before it holds the viewer, so the map is never reloaded by the move.
            screen.append(frame, over);
            if (talks) {
                stage.append(story.dock);
            }
            stage.classList.add("is-player");

            const hold = holdBackdrop(stage);
            const room = grower(panel, stage, screen, (on) => {
                hold();
                setText(size, on ? "⤡" : "⤢", "");
                size.setAttribute("aria-label", on ? "Shrink the map back (Esc)" : "Grow the map to the window");
                size.title = size.getAttribute("aria-label") || "";
                if (!on) {
                    story.closeMenus();
                }
            });
            player = { depth, layouts, story, gpu, help, over, size, grow: room };

            // Clicks outside an open list close it.
            stage.addEventListener("pointerdown", (event) => {
                const target = event.target instanceof Element ? event.target : null;
                if (target && !target.closest(".atlas__menu, [aria-controls^='atlas-']")) {
                    story.closeMenus();
                }
            });
        }

        // Esc puts away an open list, then the steps, then shrinks the grown map; [ and ] fold and open the map a level. In the
        // capture phase, before the site's own keys (orbit.js), which leave a press alone once it is taken.
        window.addEventListener(
            "keydown",
            (event) => {
                if (!player || event.metaKey || event.ctrlKey || event.altKey || typing(event.target)) {
                    return;
                }
                const inside = player.grow.on() || Boolean(stage?.contains(document.activeElement));
                if (event.key === "Escape") {
                    if (inside && player.story.closeMenus()) {
                        event.preventDefault();
                    } else if (!player.help.hidden && inside) {
                        toggleHelp(false);
                        event.preventDefault();
                    } else if (player.grow.on()) {
                        player.grow.leave();
                        event.preventDefault();
                    }
                } else if ((event.key === "[" || event.key === "]") && inside && !player.depth.element.hidden) {
                    player.depth.step(event.key === "]" ? 1 : -1);
                    event.preventDefault();
                }
            },
            true,
        );

        window.addEventListener("message", (event) => {
            if (!iframe || event.source !== iframe.contentWindow || event.origin !== origin) {
                return;
            }
            const data = event.data;
            if (!data || typeof data !== "object" || data.source !== "codeatlas") {
                return;
            }
            if (data.type === "stories") {
                ready = true;
                if (data.software === true && warnFor(true)) {
                    warn();
                }
                const queued = waiting;
                waiting = [];
                queued.forEach(send);
            } else if (data.type === "story") {
                player?.story.draw(data);
            } else if (data.type === "view" && Array.isArray(data.levels) && Array.isArray(data.layouts)) {
                player?.depth.draw(data);
                player?.layouts.draw(data);
            }
        });

        /** @type {[string, number][]} The viewer's files and their sizes, fetched before the frame opens. */
        let files = [];
        try {
            files = JSON.parse(panel.dataset.atlasPreload || "[]");
        } catch {
            files = [];
        }
        const codeBytes = files.reduce((sum, [, size]) => sum + size, 0);
        /** The share of the loading bar for the viewer's files; the viewer's own steps fill the rest. */
        const codeShare = codeBytes / Math.max(1, codeBytes + Number(panel.dataset.atlasDataBytes || 0));
        /** While the viewer's files are being fetched the frame has no address yet; this is the one it will open at. */
        let pending = "";

        /**
         * The frame's address without a hash. Opened from "explore the map", it asks the viewer for its opening
         * reveal (`reveal=1`, CodeAtlas docs/viewer.md): the map starts closed and unfolds to its deepest level while
         * the camera flies in. Kept for later hash changes, so a changed hash never reloads the frame.
         */
        let base = address.href;

        /**
         * Esc in the map shrinks the grown map too, when the viewer had nothing of its own to close with it (it takes
         * the press then, CodeAtlas ui/escape.ts). Only a viewer on this site's origin can be listened to.
         * @param {HTMLIFrameElement} element
         */
        function listenInside(element) {
            element.addEventListener("load", () => {
                try {
                    element.contentWindow?.addEventListener("keydown", (event) => {
                        if (event.key === "Escape" && !event.defaultPrevented && player?.grow.on()) {
                            player.grow.leave();
                        }
                    });
                } catch {
                    // Another origin: Esc works from the player's own buttons.
                }
            });
        }

        /**
         * Open the player.
         * @param {string} view A viewer hash, "" for the default.
         * @param {{ reveal?: boolean, big?: boolean, story?: boolean }} [how] `reveal` opens the frame with the viewer's
         *   opening reveal, `big` grows the player to the window, `story` says a story was asked for.
         */
        function show(view, how = {}) {
            if (!iframe && how.reveal) {
                const url = new URL(address.href);
                url.searchParams.set("reveal", "1");
                base = url.href;
            }
            const src = view ? `${base}#${view}` : base;
            if (iframe) {
                if (how.big) {
                    player?.grow.enter();
                }
                if (pending) {
                    if (view) {
                        pending = src;
                    }
                    return;
                }
                // Same page, new hash: the viewer follows it without reloading. With no view, the map
                // is already up: setting its address again would reload it and lose what it was told.
                if (view) {
                    iframe.src = src;
                }
                return;
            }
            build();
            iframe = document.createElement("iframe");
            iframe.className = "atlas__viewer";
            iframe.title = "Code Atlas viewer";
            iframe.setAttribute("allow", "fullscreen");
            listenInside(iframe);
            const screen = loadingScreen();
            screen.show(0, "Fetching the viewer");
            frame?.replaceChildren(iframe, screen.element);
            panel.classList.add("is-open");
            if (hint) {
                hint.textContent = hintFor(talks);
            }
            if (how.big) {
                player?.grow.enter();
            }

            // A browser drawing in software is told before the map loads, once a session; the files load meanwhile.
            /** @type {Promise<void>} */
            let cleared = Promise.resolve();
            if (warnFor(probe().software)) {
                warn();
                let seen = false;
                try {
                    seen = sessionStorage.getItem(SEEN) === "1";
                } catch {
                    // Storage refused: warn every time.
                }
                if (!seen && player) {
                    const layer = player.over;
                    cleared = new Promise((resolve) => {
                        const card = preflight(
                            Boolean(how.story),
                            () => toggleHelp(true),
                            () => {
                                try {
                                    sessionStorage.setItem(SEEN, "1");
                                } catch {
                                    // Storage refused: nothing to remember it in.
                                }
                                card.remove();
                                toggleHelp(false);
                                iframe?.focus();
                                resolve();
                            },
                        );
                        // Over the map with what goes over it, under the steps it opens.
                        layer.append(card);
                        /** @type {HTMLElement | null} */ (card.querySelector("button"))?.focus();
                    });
                }
            }

            pending = src;
            const frameElement = iframe;
            const fetched = preload(files, (got, total) => screen.show((codeShare * got) / Math.max(1, total), "Fetching the viewer", `${kB(got)} of ${kB(total)} kB`));
            Promise.all([fetched, cleared]).then(() => {
                frameElement.src = pending;
                pending = "";
                followViewer(
                    frameElement,
                    (fraction, step) => screen.show(codeShare + (1 - codeShare) * fraction, step || "Starting"),
                    () => screen.done(),
                );
            });
        }

        /**
         * The reading for a story the viewer has been asked to play but has not opened yet: its name and summary from
         * the page, no chapters. Drawn at once, so the player takes the story's shape on the click rather than seconds
         * later when the viewer answers.
         * @param {string} id
         * @returns {Reading | null}
         */
        function opening(id) {
            const story = stories.find((s) => s.id === id);
            return story ? { story: { id, name: story.name, summary: story.summary || null }, chapters: [], chapter: -1, playing: true } : null;
        }

        /**
         * @param {string} story
         * @param {boolean} [big] Grow the player to the window.
         */
        function play(story, big = false) {
            show("", { big, story: true });
            const reading = opening(story);
            if (reading) {
                player?.story.draw(reading);
            }
            send({ type: "open", story, play: true });
        }

        open.addEventListener("click", (event) => {
            if (!runs()) {
                return;
            }
            event.preventDefault();
            show("", { reveal: true });
            iframe?.focus();
        });
        watch?.addEventListener("click", (event) => {
            if (!runs()) {
                return;
            }
            event.preventDefault();
            play(panel.dataset.atlasFeatured || "");
        });
        return { show: (view) => show(view), play: (story) => play(story), runs };
    }
    // #endregion

    // #region Guided links
    const panel = /** @type {HTMLElement | null} */ (document.querySelector("[data-atlas]"));
    const atlas = panel ? setUp(panel) : null;

    document.addEventListener("click", (event) => {
        const link = /** @type {Element | null} */ (event.target instanceof Element ? event.target : null)?.closest(`a[href^="${GUIDE_PREFIX}"]`);
        if (!link || !panel) {
            return;
        }
        event.preventDefault();
        const view = (link.getAttribute("href") || "").slice(GUIDE_PREFIX.length);
        if (atlas?.runs()) {
            if (view.startsWith(STORY_PREFIX)) {
                atlas.play(decodeURIComponent(view.slice(STORY_PREFIX.length)));
            } else {
                atlas.show(view);
            }
            panel.scrollIntoView({ behavior: still() ? "auto" : "smooth", block: "nearest" });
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
