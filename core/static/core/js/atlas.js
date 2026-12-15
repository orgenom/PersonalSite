/**
 * Click-to-load Code Atlas panel, its story log, and links in the write-up that steer it.
 *
 * The project page shows a still image of the atlas with an "open atlas" link. The 3D viewer is a
 * Three.js app of a few megabytes, so it is only fetched when the visitor asks for it: clicking the link
 * (or pressing "a") swaps the still for an iframe of the shared viewer in embed mode (the map alone), which opens
 * with the viewer's reveal: the map starts closed and unfolds to its deepest level as the camera flies in.
 * Browsers without WebGL keep the default behaviour, which opens the full-screen viewer in a new tab. That is
 * checked on the first click, not on load: making a WebGL context starts the graphics process, which held a
 * phone's main thread for about a second before the page could settle.
 *
 * While it loads, a loading screen over the frame shows how far along it is. The page first fetches the
 * viewer's own files itself (listed with their sizes in `data-atlas-preload`), counting the bytes as they
 * arrive, because the viewer cannot show any progress until they are all in; the frame then opens the viewer
 * from the cache, and the screen follows the viewer's own loading steps until the map is drawn. The story log
 * beside the frame shows as soon as the frame opens, so nothing on the page moves when the map arrives.
 *
 * An atlas with stories leads with its first one ("watch the story"), and once open lists them in a log
 * beside the frame. The viewer is opened with `stories=page`: it plays a story on the map exactly as the
 * full viewer does, leaves its own story dock out, and talks to this page with postMessage. It says which
 * chapter it is on (`{source: "codeatlas", type: "story", ...}`) and takes `{target: "codeatlas", type:
 * "open" | "play" | "pause" | "next" | "back" | "chapter" | "close"}` (CodeAtlas docs/viewer.md, "Stories on
 * the page"). It is also opened with `corner=page`: a bar at the top of the log, not the frame's corners, shows how
 * far the map is opened (its `view` message) with arrows to open it less or further (`depth`), and switches its
 * layout (`layout`).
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
    const STORY_HINT = "click a chapter to jump to it · drag to move · scroll to zoom · double-click to expand";
    /** On a touch screen one finger scrolls the page and two move the map (the viewer's embed touch choice "two"). */
    const TOUCH_HINT = "two fingers to move, pinch or turn the map · tap a part to read it";
    const TOUCH_STORY_HINT = `tap a chapter to jump to it · ${TOUCH_HINT}`;

    /**
     * The line under the open map, in touch words on a touch screen.
     * @param {boolean} stories Whether the log beside the map lists stories.
     * @returns {string}
     */
    function hintFor(stories) {
        if (matchMedia("(pointer: coarse)").matches) {
            return stories ? TOUCH_STORY_HINT : TOUCH_HINT;
        }
        return stories ? STORY_HINT : HINT;
    }

    // #region Helpers
    /** @type {boolean | null} Whether WebGL works here; null until something first asks. */
    let webgl = null;

    /**
     * Whether this browser can create a WebGL context, which the viewer needs. Asked only when the visitor opens
     * the map, never on load (see the top of this file), and answered once; the test context is let go at once.
     * @returns {boolean}
     */
    function hasWebGL() {
        if (webgl === null) {
            try {
                const canvas = document.createElement("canvas");
                const context = canvas.getContext("webgl2") || canvas.getContext("webgl");
                context?.getExtension("WEBGL_lose_context")?.loseContext();
                webgl = Boolean(context);
            } catch {
                webgl = false;
            }
        }
        return webgl;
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
     * Make an element of " · "-joined pieces that each stay on one line, so a narrow log wraps between them.
     * @param {string} tag
     * @param {string} className
     * @param {string[]} parts
     * @returns {HTMLElement}
     */
    function pieces(tag, className, parts) {
        const element = make(tag, className);
        parts.forEach((part, i) => {
            if (i) {
                element.append(" · ");
            }
            element.append(make("span", "atlas__piece", part));
        });
        return element;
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

    // #region Story log
    /**
     * @typedef {{ label: string, kind: string, pass: string | null }} Chapter
     * @typedef {{ to: string, from: string | null, text: string, written: boolean }} Reason
     *   Why the story came to this stop, as the map shows it while it travels there.
     * @typedef {{ ways: { when: string, what: string, why: string | null, chapters: number }[], taken: number,
     *   waiting: boolean }} Fork
     *   At a decision: the ways out, which one is taken, and whether the map stopped to ask.
     * @typedef {{ to: string, why: string | null, when: string }} Ask
     *   Before a step that does not always happen: the map asks whether to go there.
     * @typedef {{ story: { id: string, name: string, summary: string | null } | null, chapters?: Chapter[],
     *   chapter?: number, caption?: string, reason?: Reason | null, fork?: Fork | null, ask?: Ask | null,
     *   playing?: boolean, seconds?: number }} Reading
     */

    /**
     * What the map is asking, said in the log: the map itself has the card with the choices.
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
     * The log beside the frame: the list of stories, or the one open as its chapters.
     * @param {HTMLElement} log The `[data-atlas-log]` element.
     * @param {(command: Record<string, unknown>) => void} send Sends a command to the viewer.
     * @param {(id: string | null) => void} onStory Told which story is open, or null.
     * @returns {(reading: Reading) => void} Draws the viewer's latest reading.
     */
    function storyLog(log, send, onStory) {
        const list = /** @type {HTMLElement} */ (log.querySelector("[data-atlas-log-list]"));
        const view = /** @type {HTMLElement} */ (log.querySelector("[data-atlas-log-story]"));
        const ids = [...log.querySelectorAll("[data-atlas-story]")].map((button) => button.getAttribute("data-atlas-story"));
        /** Which story (and which chapters) the log is drawn for, so a step only updates it. */
        let shown = "";
        /** @type {HTMLElement[]} */
        let rows = [];
        /** @type {HTMLButtonElement | null} */
        let play = null;
        /** @type {HTMLElement | null} */
        let summary = null;
        /** The chapter being read, said once: what a compact log (a phone) shows instead of the whole list. */
        const now = make("div", "atlas__now");
        /**
         * Show or hide the whole list in a compact log, where it opens over the map.
         * @param {boolean} [open]
         */
        function toggleList(open) {
            const on = open ?? !log.classList.contains("is-list");
            log.classList.toggle("is-list", on);
            log.querySelectorAll("[data-atlas-list-toggle]").forEach((button) => button.setAttribute("aria-expanded", String(on)));
        }
        const pick = make("button", "atlas__log-pick", `◆ ${ids.length} stor${ids.length === 1 ? "y" : "ies"} · pick one ▾`);
        pick.setAttribute("type", "button");
        pick.setAttribute("data-atlas-list-toggle", "");
        pick.addEventListener("click", () => toggleList());
        list.prepend(pick);
        list.querySelectorAll("[data-atlas-story]").forEach((button) => button.addEventListener("click", () => toggleList(false)));

        /**
         * A control button at the foot of the log.
         * @param {string} text
         * @param {string} label
         * @param {() => void} run
         * @returns {HTMLButtonElement}
         */
        function control(text, label, run) {
            const button = /** @type {HTMLButtonElement} */ (make("button", "atlas__log-control", text));
            button.type = "button";
            button.setAttribute("aria-label", label);
            button.addEventListener("click", run);
            return button;
        }

        /**
         * Draw a newly opened story: its title, its chapters and the controls.
         * @param {Reading} reading
         */
        function build(reading) {
            const story = /** @type {NonNullable<Reading["story"]>} */ (reading.story);
            const chapters = reading.chapters || [];
            const index = ids.indexOf(story.id);
            const minutes = Math.max(1, Math.round((reading.seconds || 0) / 60));
            const top = make("div", "atlas__log-top");
            top.append(
                pieces("p", "atlas__log-head", [
                    ...(index >= 0 ? [`◆ story ${index + 1} of ${ids.length}`] : []),
                    // Left out until the viewer has said them (see `opening` in setUp).
                    ...(chapters.length ? [`${chapters.length} chapters`, `about ${minutes} min`] : []),
                ]),
                make("p", "atlas__log-title", story.name),
            );
            summary = make("p", "atlas__log-summary", story.summary || "");
            top.append(summary);

            const ol = make("ol", "atlas__chapters");
            rows = chapters.map((chapter, i) => {
                const item = make("li", "atlas__chapter");
                const button = make("button", "atlas__chapter-button");
                button.setAttribute("type", "button");
                button.addEventListener("click", () => {
                    send({ type: "chapter", chapter: i });
                    toggleList(false);
                });
                const text = make("span", "atlas__chapter-text");
                text.append(make("span", "atlas__chapter-label", chapter.label));
                if (chapter.pass) {
                    text.append(pieces("span", "atlas__chapter-pass", `↻ ${chapter.pass}`.split(" · ")));
                }
                text.append(make("span", "atlas__chapter-caption"));
                button.append(make("span", "atlas__chapter-mark"), make("span", "atlas__chapter-number", String(i + 1).padStart(2, "0")), text);
                item.append(button);
                ol.append(item);
                return item;
            });

            const controls = make("div", "atlas__log-controls");
            play = control("▶ start", "Play the story", () => send({ type: play?.dataset.playing === "1" ? "pause" : "play" }));
            const chapterList = control(`☰ ${chapters.length}`, "All the chapters", () => toggleList());
            chapterList.classList.add("atlas__log-control--list");
            chapterList.setAttribute("data-atlas-list-toggle", "");
            controls.append(
                play,
                control("‹", "The chapter before", () => send({ type: "back" })),
                control("›", "The next chapter", () => send({ type: "next" })),
                chapterList,
                control("all stories", "Back to all stories", () => {
                    toggleList(false);
                    send({ type: "close" });
                }),
            );
            view.replaceChildren(top, now, ol, controls);
        }

        /**
         * Keep the chapter being read in sight inside the log, without moving the page.
         * @param {HTMLElement | undefined} row
         */
        function keepInSight(row) {
            const scroller = row?.parentElement;
            if (!row || !scroller) {
                return;
            }
            const top = row.offsetTop - scroller.offsetTop;
            if (top < scroller.scrollTop || top + row.offsetHeight > scroller.scrollTop + scroller.clientHeight) {
                scroller.scrollTop = Math.max(0, top - scroller.clientHeight / 3);
            }
        }

        return (reading) => {
            if (!reading.story) {
                shown = "";
                view.hidden = true;
                list.hidden = false;
                onStory(null);
                return;
            }
            const key = `${reading.story.id}|${(reading.chapters || []).map((chapter) => chapter.label).join("|")}`;
            if (key !== shown) {
                shown = key;
                build(reading);
            }
            list.hidden = true;
            view.hidden = false;
            onStory(reading.story.id);
            const at = reading.chapter ?? -1;
            if (summary) {
                summary.hidden = at >= 0;
            }
            const chapter = reading.chapters?.[at];
            now.replaceChildren(
                make("span", "atlas__now-number", at >= 0 ? `${String(at + 1).padStart(2, "0")} / ${String(reading.chapters?.length ?? 0).padStart(2, "0")}` : "the whole route"),
                make("span", "atlas__now-label", chapter ? chapter.label : reading.story.name),
                make("span", "atlas__now-why", chapter && reading.reason?.written && !reading.ask ? `→ ${reading.reason.text}` : ""),
                make("span", "atlas__now-ask", chapter ? askedOf(reading) : ""),
                make("span", "atlas__now-caption", chapter && reading.caption && reading.caption !== chapter.label ? reading.caption : at < 0 ? reading.story.summary || "" : ""),
            );
            rows.forEach((row, i) => {
                row.classList.toggle("is-done", i < at);
                row.classList.toggle("is-now", i === at);
                const mark = row.querySelector(".atlas__chapter-mark");
                const caption = row.querySelector(".atlas__chapter-caption");
                const button = row.querySelector("button");
                if (mark) {
                    mark.textContent = i < at ? "✓" : i === at ? "▸" : "";
                }
                if (caption) {
                    const label = reading.chapters?.[i]?.label;
                    const asked = i === at ? askedOf(reading) : "";
                    caption.textContent = asked || (i === at && reading.caption && reading.caption !== label ? reading.caption : "");
                    caption.classList.toggle("is-asked", Boolean(asked));
                }
                if (i === at) {
                    button?.setAttribute("aria-current", "step");
                } else {
                    button?.removeAttribute("aria-current");
                }
            });
            if (play) {
                play.dataset.playing = reading.playing ? "1" : "0";
                play.textContent = reading.playing ? "❚❚ pause" : at < 0 ? "▶ start" : "▶ play";
                play.setAttribute("aria-label", reading.playing ? "Pause the story" : "Play the story");
            }
            keepInSight(rows[at]);
        };
    }
    // #endregion

    // #region View bar
    /** Icons for the layouts this site knows; any other layout the viewer offers is a button with its name. */
    const LAYOUT_ICONS = {
        circuit:
            '<svg class="atlas__icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="1.5" pathLength="1"/><path d="M9.5 3.5v3.5M12 3.5v3.5M14.5 3.5v3.5M9.5 17v3.5M12 17v3.5M14.5 17v3.5M3.5 9.5H7M3.5 12H7M3.5 14.5H7M17 9.5h3.5M17 12h3.5M17 14.5h3.5" pathLength="1"/><rect class="atlas__icon-life" x="9.5" y="9.5" width="5" height="5" rx=".6"/></svg>',
        factory:
            '<svg class="atlas__icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 20.5V11l4.5 3v-3l4.5 3v-3l4.5 3V4.5h3.5v16Z" pathLength="1"/><path d="M6 17.5h2M10.5 17.5h2" pathLength="1"/><circle class="atlas__icon-life atlas__icon-smoke" cx="18.2" cy="2.6" r="1.3"/><circle class="atlas__icon-life atlas__icon-smoke" cx="19.6" cy="1.2" r="1"/></svg>',
    };
    /** Past this many levels the name is followed by "4/12" instead of a dot per level. */
    const MAX_PIPS = 8;
    /** How long a layout icon takes to draw itself after a switch (base.css `atlas-draw`, with its delay). */
    const DRAW_MS = 900;

    /**
     * @typedef {object} View What the viewer says about the map, as its `view` message (CodeAtlas story/host.ts).
     * @property {{ label: string, count: number }[]} levels How far the map can be opened, closed first.
     * @property {number} level How far it is opened now.
     * @property {{ name: string, label: string }[]} layouts The layouts it can draw.
     * @property {string} layout The one it draws now.
     */

    /**
     * The bar at the top of the story log: the level the map is opened to, with arrows to open it less or further,
     * and a switch between its layouts. The viewer leaves both out of the frame's corners (`corner=page`) and tells
     * this page about them; until it does, the bar holds its place with the arrows off, so nothing moves when it does.
     * @param {HTMLElement} bar The `[data-atlas-view]` element.
     * @param {(message: Record<string, unknown>) => void} send Posts a command to the viewer.
     * @returns {(view: View) => void} Draws what the viewer said.
     */
    function viewBar(bar, send) {
        /** @type {View | null} */
        let shown = null;
        /** The level drawn, which may run ahead of the viewer's answer for a moment after a click. */
        let level = 0;
        /** The timer that ends the new layout icon's drawing. */
        let drawing = 0;

        const depth = make("div", "atlas__depth");
        depth.setAttribute("role", "group");
        depth.setAttribute("aria-label", "Depth");
        const name = make("span", "atlas__depth-name");
        name.setAttribute("aria-live", "polite");
        name.title = "How far the map is opened";
        const word = make("span", "atlas__depth-word");
        const pips = make("span", "atlas__pips");
        pips.setAttribute("aria-hidden", "true");
        name.append(word, pips);

        /**
         * @param {string} text
         * @param {string} label
         * @param {number} step
         * @returns {HTMLButtonElement}
         */
        function arrow(text, label, step) {
            const button = /** @type {HTMLButtonElement} */ (make("button", "atlas__view-step", text));
            button.type = "button";
            button.setAttribute("aria-label", label);
            button.title = label;
            button.disabled = true;
            button.addEventListener("click", () => go(level + step));
            return button;
        }
        const less = arrow("‹", "Open the map less", -1);
        const more = arrow("›", "Open the map further", 1);
        depth.append(name, less, more);

        const layouts = make("div", "atlas__layouts");
        layouts.setAttribute("role", "group");
        layouts.setAttribute("aria-label", "Layout");
        bar.append(depth, layouts);

        /**
         * Put the level's name in, the old one sliding out the way the map went and the new one in after it.
         * @param {number} at
         * @param {number} way -1 opened less, 1 further, 0 no motion.
         */
        function drawLevel(at, way) {
            const levels = shown?.levels || [];
            const text = levels[at]?.label || "";
            if (way && word.textContent && word.textContent !== text && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
                const old = /** @type {HTMLElement} */ (word.cloneNode(true));
                old.classList.add("atlas__depth-word--old", way > 0 ? "is-out-left" : "is-out-right");
                old.setAttribute("aria-hidden", "true");
                old.addEventListener("animationend", () => old.remove());
                name.prepend(old);
                word.classList.remove("is-in-left", "is-in-right");
                void word.offsetWidth;
                word.classList.add(way > 0 ? "is-in-right" : "is-in-left");
            }
            word.textContent = text;
            if (levels.length > MAX_PIPS) {
                pips.textContent = `${at + 1}/${levels.length}`;
            } else {
                pips.replaceChildren(...levels.map((_, i) => make("i", i <= at ? "is-on" : "")));
            }
            less.disabled = at <= 0;
            more.disabled = at >= levels.length - 1;
            depth.hidden = levels.length < 2;
        }

        /** @param {number} at */
        function go(at) {
            const levels = shown?.levels || [];
            if (at < 0 || at >= levels.length || at === level) {
                return;
            }
            const way = Math.sign(at - level);
            level = at;
            drawLevel(at, way);
            send({ type: "depth", level: at });
        }

        /**
         * Mark the layout drawn; `animate` plays the thumb's spring and the new icon drawing itself.
         * @param {string} on
         * @param {boolean} animate
         */
        function drawLayout(on, animate) {
            const buttons = [...layouts.querySelectorAll("button")];
            const index = Math.max(0, buttons.findIndex((button) => button.dataset.layout === on));
            layouts.style.setProperty("--at", String(index));
            buttons.forEach((button, i) => {
                button.setAttribute("aria-pressed", String(i === index));
                button.classList.toggle("is-on", i === index);
            });
            if (animate) {
                layouts.classList.remove("is-drawing");
                void layouts.offsetWidth;
                layouts.classList.add("is-drawing");
                window.clearTimeout(drawing);
                drawing = window.setTimeout(() => layouts.classList.remove("is-drawing"), DRAW_MS);
            }
        }

        /** @param {View} view */
        function buildLayouts(view) {
            const thumb = make("span", "atlas__layouts-thumb");
            layouts.replaceChildren(thumb);
            layouts.style.setProperty("--count", String(view.layouts.length));
            // Circuit first, then factory, as the site lists them; any other layout after them, in the viewer's order.
            const known = Object.keys(LAYOUT_ICONS);
            const rank = (/** @type {string} */ key) => (known.includes(key) ? known.indexOf(key) : known.length);
            [...view.layouts].sort((a, b) => rank(a.name) - rank(b.name)).forEach(({ name: key, label }) => {
                const button = /** @type {HTMLButtonElement} */ (make("button", "atlas__layout"));
                button.type = "button";
                button.dataset.layout = key;
                button.setAttribute("aria-label", `${label} layout`);
                button.title = label;
                const icon = Object.prototype.hasOwnProperty.call(LAYOUT_ICONS, key) ? LAYOUT_ICONS[/** @type {keyof typeof LAYOUT_ICONS} */ (key)] : "";
                if (icon) {
                    button.innerHTML = icon;
                } else {
                    button.textContent = label;
                    button.classList.add("atlas__layout--word");
                }
                button.addEventListener("click", () => {
                    if (shown && shown.layout !== key) {
                        shown = { ...shown, layout: key };
                        drawLayout(key, true);
                        send({ type: "layout", layout: key });
                    }
                });
                layouts.append(button);
            });
            layouts.hidden = view.layouts.length < 2;
        }

        return (view) => {
            if (!view || !Array.isArray(view.levels) || !Array.isArray(view.layouts)) {
                return;
            }
            const first = !shown;
            const names = (/** @type {View} */ v) => v.layouts.map((l) => `${l.name}:${l.label}`).join("|");
            const sameLayouts = shown && names(shown) === names(view);
            const way = first ? 0 : Math.sign(view.level - level);
            const layoutChanged = !first && view.layout !== shown?.layout;
            shown = view;
            level = view.level;
            drawLevel(view.level, way);
            if (!sameLayouts) {
                buildLayouts(view);
            }
            drawLayout(view.layout, layoutChanged);
            bar.classList.add("is-ready");
        };
    }
    // #endregion


    // #region Panel
    /**
     * Wire up one atlas panel.
     * @param {HTMLElement} panel Element carrying data-atlas and data-atlas-embed.
     * @returns {{ show: (view: string) => void, play: (story: string) => void, runs: () => boolean } | null} Opens the
     *   frame at a view (a viewer hash, "" for the default) or playing a story; `runs` says whether the viewer can
     *   run here, and must be true before the other two are called. Null when the panel is incomplete.
     */
    function setUp(panel) {
        const frame = panel.querySelector("[data-atlas-frame]");
        const open = /** @type {HTMLAnchorElement | null} */ (panel.querySelector("[data-atlas-open]"));
        const watch = panel.querySelector("[data-atlas-watch]");
        const hint = panel.querySelector("[data-atlas-hint]");
        const command = panel.querySelector("[data-atlas-command]");
        const log = /** @type {HTMLElement | null} */ (panel.querySelector("[data-atlas-log]"));
        let embed = panel.dataset.atlasEmbed;
        if (!frame || !open || !embed) {
            return null;
        }
        const bar = /** @type {HTMLElement | null} */ (log?.querySelector("[data-atlas-view]") || null);
        if (bar) {
            // The log's bar draws the depth control and the layout switch, so the frame leaves them out of its corners.
            const url = new URL(embed, location.href);
            url.searchParams.set("corner", "page");
            embed = url.href;
        }

        /**
         * Whether the viewer can run in the frame. When it cannot, the hint says so and the links keep their default:
         * the full-screen viewer in a new tab.
         * @returns {boolean}
         */
        function runs() {
            if (hasWebGL()) {
                return true;
            }
            if (hint) {
                hint.textContent = "This browser can't run the 3D viewer here; open it full screen to try.";
            }
            return false;
        }

        const origin = new URL(embed, location.href).origin;
        const opened = command?.textContent || "";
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

        const draw = log
            ? storyLog(log, send, (id) => {
                  if (command) {
                      command.textContent = id ? `atlas play ${panel.dataset.atlasSlug} --story ${id}` : opened;
                  }
              })
            : null;

        const drawView = bar ? viewBar(bar, send) : null;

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
                if (log) {
                    log.hidden = false;
                }
                const queued = waiting;
                waiting = [];
                queued.forEach(send);
            } else if (data.type === "story" && draw) {
                draw(data);
            } else if (data.type === "view" && drawView) {
                drawView(data);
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
        let base = embed;

        /**
         * @param {string} view
         * @param {boolean} [reveal] Open the frame with the viewer's opening reveal.
         */
        function show(view, reveal = false) {
            if (!iframe && reveal) {
                const url = new URL(embed, location.href);
                url.searchParams.set("reveal", "1");
                base = url.href;
            }
            const src = view ? `${base}#${view}` : base;
            if (iframe) {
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
            iframe = document.createElement("iframe");
            iframe.className = "atlas__viewer";
            iframe.title = "Code Atlas viewer";
            iframe.setAttribute("allow", "fullscreen");
            const screen = loadingScreen();
            screen.show(0, "Fetching the viewer");
            frame.replaceChildren(iframe, screen.element);
            panel.classList.add("is-open");
            // The log takes its place now, while the map loads, rather than pushing the page down when it is up.
            if (log) {
                log.hidden = false;
            }
            if (hint) {
                hint.textContent = hintFor(Boolean(log));
            }
            pending = src;
            const frameElement = iframe;
            preload(files, (got, total) => screen.show((codeShare * got) / Math.max(1, total), "Fetching the viewer", `${kB(got)} of ${kB(total)} kB`)).then(() => {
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
         * The log's reading for a story the viewer has been asked to play but has not opened yet: its name and
         * summary from the page, no chapters. Drawn at once, so the log takes the story's shape on the click
         * rather than seconds later when the viewer answers, which would push the page down.
         * @param {string} story
         * @returns {Reading | null}
         */
        function opening(story) {
            const button = log?.querySelector(`[data-atlas-story="${CSS.escape(story)}"]`);
            if (!button) {
                return null;
            }
            return {
                story: {
                    id: story,
                    name: button.querySelector(".atlas__story-name")?.textContent || story,
                    summary: button.querySelector(".atlas__story-summary")?.textContent || null,
                },
                chapters: [],
                chapter: -1,
                playing: true,
            };
        }

        /** @param {string} story */
        function play(story) {
            show("");
            const reading = opening(story);
            if (draw && reading) {
                draw(reading);
            }
            send({ type: "open", story, play: true });
        }

        open.addEventListener("click", (event) => {
            if (!runs()) {
                return;
            }
            event.preventDefault();
            show("", true);
            iframe?.focus();
        });
        watch?.addEventListener("click", (event) => {
            if (!runs()) {
                return;
            }
            event.preventDefault();
            play(panel.dataset.atlasFeatured || "");
        });
        log?.querySelectorAll("[data-atlas-story]").forEach((button) => {
            button.addEventListener("click", () => play(button.getAttribute("data-atlas-story") || ""));
        });
        return { show, play, runs };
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
