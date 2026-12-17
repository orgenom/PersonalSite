/**
 * Background: the parts of the backdrop that need script (see backdrop.html and content/backdrop.json).
 *
 *   - Stars: one canvas, seeded so the sky is the same on every page; twinkle, drift, parallax with the pointer and
 *     scroll, a Milky Way band and the odd shooting star. Drawn only when something moves, at most 30 fps.
 *   - Real map: Natural Earth 1:50m land and borders (public domain, via the world-atlas package), fetched after the
 *     page has loaded and projected around the south pole into SVG paths.
 *   - Aurora: curtains along the limb on a 40% canvas the browser scales up (that is the softening), shown now and
 *     then or always; nothing is drawn between auroras.
 *   - Positions that depend on the window's size: the day/night line, the sun, the satellite's orbit.
 *
 * Phones and low-power devices ("lite": narrow screens, Save-Data, four or fewer cores) skip the costly SVG noise
 * (terrain texture, city lights, clouds) and draw fewer stars. Reduced motion draws a still frame and no aurora.
 * While the atlas player covers the sky (`html.bd-hold`, set by atlas.js) nothing is drawn and the CSS motion pauses.
 */
(() => {
    "use strict";

    const root = document.querySelector("[data-backdrop]");
    const data = document.getElementById("backdrop-settings");
    if (!root || !data) {
        return;
    }

    // #region Settings and environment
    /** @type {Record<string, any>} */
    const S = JSON.parse(data.textContent || "{}");
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const lite = matchMedia("(max-width: 720px)").matches
        || Boolean(navigator.connection && navigator.connection.saveData)
        || (navigator.hardwareConcurrency || 8) <= 4;
    root.classList.toggle("bd-lite", lite);
    /** The atlas player covers the sky (atlas.js holdBackdrop): draw nothing until it lets go. */
    const held = () => document.documentElement.classList.contains("bd-hold");

    const earth = root.querySelector("[data-bd-earth]");
    const $ = (selector) => root.querySelector(selector);
    const setVar = (name, value) => root.style.setProperty(name, value);
    let W = 0;
    let H = 0;
    // #endregion

    // #region Colours
    /** @param {string} hex */
    const toRgb = (hex) => {
        const n = parseInt(hex.slice(1), 16);
        return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
    };
    /** @param {string} hex @param {number} alpha */
    const rgba = (hex, alpha) => {
        const [r, g, b] = toRgb(hex);
        return `rgba(${r},${g},${b},${Math.max(0, Math.min(1, alpha)).toFixed(3)})`;
    };
    // #endregion

    // #region Noise surface colours
    /** Land colour = landColor x (0.55 .. 0.95) across the noise; cover moves the alpha threshold. */
    function noiseColours() {
        const [r, g, b] = toRgb(S.landColor).map((x) => x / 255);
        const k = (9.1 - 2 * S.landCover).toFixed(3);
        const row = (c) => `0 ${(1.6 * c).toFixed(3)} 0 0 ${(-0.25 * c).toFixed(3)}`;
        const set = (name, values) => root.querySelectorAll(`[data-bd-matrix="${name}"]`).forEach((el) => el.setAttribute("values", values));
        set("land", `${row(r)}  ${row(g)}  ${row(b)}  16 0 0 0 -${k}`);
        set("lmask", `0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  16 0 0 0 -${k}`);
        set("cloud", `0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  8 0 0 0 -${(4.6 - 0.8 * S.cloudCover).toFixed(3)}`);
    }
    // #endregion

    // #region Real map
    const BIOMES = [[-90, "#e6ecf0"], [-62, "#dfe6ea"], [-55, "#7d8467"], [-45, "#4c7a3c"], [-33, "#8c8a55"], [-26, "#c2a266"],
        [-16, "#80843f"], [-6, "#2d6a2c"], [8, "#2c6629"], [15, "#7f8541"], [22, "#c9a768"], [30, "#b39a63"], [38, "#6f7f45"],
        [46, "#4b7637"], [55, "#2f5a33"], [63, "#5f6b4f"], [70, "#dfe6ea"]];
    const use = (name) => root.querySelector(`[data-bd-use="${name}"]`);

    /**
     * Decode delta-coded lon/lat lists (degrees x 20) and write the land, border and grid paths.
     * Radius grows from the south pole (centre) to limbLat (the rim); fore blends a true orthographic squeeze
     * near the rim with an even spacing.
     * @param {{land: number[][], borders: number[][]}} geo
     */
    function drawMap(geo) {
        const C = 90 + S.limbLat;
        const rad = Math.PI / 180;
        const rf = (lat) => {
            const u = Math.max(0, Math.min(1.004, (90 + lat) / C));
            return 1000 * (S.fore * Math.sin(u * Math.PI / 2) + (1 - S.fore) * u);
        };
        const point = (lon, lat) => {
            const r = rf(lat);
            return `${(1000 + r * Math.sin(lon * rad)).toFixed(1)} ${(1000 - r * Math.cos(lon * rad)).toFixed(1)}`;
        };
        const path = (lists, close) => lists.map((a) => {
            let x = 0;
            let y = 0;
            const pts = [];
            for (let i = 0; i < a.length; i += 2) {
                x += a[i];
                y += a[i + 1];
                pts.push(point(x / 20, y / 20));
            }
            return `M${pts.join("L")}${close ? "Z" : ""}`;
        }).join("");
        $("#bd-landpath").setAttribute("d", path(geo.land, true));
        $("#bd-bordpath").setAttribute("d", path(geo.borders, false));
        let grid = "";
        for (let lat = -75; lat < S.limbLat; lat += 15) {
            const r = rf(lat);
            grid += `M${1000 - r} 1000a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;
        }
        const r0 = rf(-75);
        for (let lon = 0; lon < 360; lon += 15) {
            const s = Math.sin(lon * rad);
            const c = Math.cos(lon * rad);
            grid += `M${(1000 + r0 * s).toFixed(1)} ${(1000 - r0 * c).toFixed(1)}L${(1000 + 1000 * s).toFixed(1)} ${(1000 - 1000 * c).toFixed(1)}`;
        }
        $("#bd-gratpath").setAttribute("d", grid);
        $("#bd-biome").innerHTML = BIOMES.map(([lat, c]) => `<stop offset="${Math.min(1, rf(lat) / 1000).toFixed(4)}" stop-color="${c}"/>`).join("");
    }

    /** Paint, lines and filters for the map's layers (no geometry). */
    function mapLook() {
        const land = use("land");
        land.setAttribute("fill", S.landPaint === "biome" ? "url(#bd-biome)" : S.landColor);
        land.setAttribute("opacity", S.land);
        if (S.terrain > 0 && !lite) {
            const k = root.querySelector("[data-bd-terrain]");
            k.setAttribute("k1", (1.6 * S.terrain).toFixed(3));
            k.setAttribute("k2", (1 - 0.8 * S.terrain).toFixed(3));
            land.setAttribute("filter", "url(#bd-f-terrain)");
        }
        const show = (el, on) => { el.style.display = on ? "" : "none"; };
        const shal = use("shal");
        if (S.shallows > 0) {
            shal.setAttribute("filter", "url(#bd-f-shal)");
            shal.setAttribute("opacity", (S.shallows * 0.55).toFixed(3));
        }
        show(shal, S.shallows > 0);
        const coast = use("coast");
        coast.setAttribute("stroke", S.coastColor);
        coast.setAttribute("opacity", S.coast);
        show(coast, S.coast > 0);
        for (const [name, amount] of [["bord", S.borders], ["grat", S.graticule]]) {
            const el = use(name);
            el.setAttribute("stroke", S.lineColor);
            el.setAttribute("opacity", amount);
            show(el, amount > 0);
        }
        const lights = use("lights");
        if (S.lights > 0 && S.night > 0 && !lite) {
            lights.setAttribute("filter", "url(#bd-f-mlights)");
        }
    }

    /** Fetch the map once the page has loaded, so it never competes with the page's own content. */
    function loadMap() {
        if (S.surface !== "map") {
            return;
        }
        mapLook();
        const start = () => fetch(root.dataset.geo)
            .then((response) => (response.ok ? response.json() : Promise.reject(response.status)))
            .then((geo) => {
                drawMap(geo);
                geometry();
                syncSoon();
            })
            .catch(() => { /* No land: the ocean disc and its glow still show. */ });
        const idle = () => ("requestIdleCallback" in window ? requestIdleCallback(start, {timeout: 1500}) : setTimeout(start, 200));
        if (document.readyState === "complete") {
            idle();
        } else {
            addEventListener("load", idle, {once: true});
        }
    }
    // #endregion

    // #region Positions that depend on the window's size
    function geometry() {
        const R = earth.offsetWidth / 2;
        if (!R || !W) {
            return;
        }
        const cx = (S.earthX / 100) * W;
        const peek = H - earth.offsetTop;
        const deg = 180 / Math.PI;
        setVar("--nx", `${(S.term * W - (cx - R)).toFixed(1)}px`);
        setVar("--cyc", `${(-0.22 * W).toFixed(0)}px`);
        setVar("--sun-a", `${(Math.asin(Math.max(-0.99, Math.min(0.99, (S.sunX * W - cx) / R))) * deg).toFixed(2)}deg`);
        const r = R + S.satAlt;
        const visible = Math.acos(Math.max(-1, Math.min(1, (R - peek + 8) / r))) * deg;
        const a0 = Math.min(Math.asin(Math.min(0.99, (cx + 30) / r)) * deg, visible);
        const a1 = Math.min(Math.asin(Math.min(0.99, (W - cx + 30) / r)) * deg, visible);
        setVar("--sat-r", `${r.toFixed(0)}px`);
        setVar("--sat-a0", `${(-a0).toFixed(2)}deg`);
        setVar("--sat-a1", `${a1.toFixed(2)}deg`);
        const unit = 1000 / R;
        use("coast").setAttribute("stroke-width", (S.coastWidth * unit).toFixed(2));
        use("bord").setAttribute("stroke-width", (0.8 * unit).toFixed(2));
        use("grat").setAttribute("stroke-width", (0.9 * unit).toFixed(2));
    }

    // Layers that must move together (land and its lights, the night and its window) are put back in step.
    let syncFrame = 0;
    function syncSoon() {
        cancelAnimationFrame(syncFrame);
        syncFrame = requestAnimationFrame(() => {
            if (!root.getAnimations) {
                return;
            }
            const all = root.getAnimations({subtree: true});
            for (const names of [["bd-slide"], ["bd-turn"], ["bd-sweep", "bd-unsweep"]]) {
                const group = all.filter((a) => names.includes(a.animationName));
                const lead = group[0];
                for (const a of group) {
                    if (a !== lead && a.effect.getTiming().duration === lead.effect.getTiming().duration) {
                        a.currentTime = lead.currentTime;
                    }
                }
            }
        });
    }
    // #endregion

    // #region Stars
    const stars = (() => {
        const canvas = $("[data-bd-stars]");
        const ctx = canvas.getContext("2d");
        const par = {x: 0, y: 0};
        const target = {x: 0, y: 0};
        let list = [];
        let shots = [];
        let drift = 0;
        let dirty = true;
        let dpr = 1;
        let lastScroll = scrollY;

        /** Seeded random numbers (mulberry32). @param {number} seed */
        const rng = (seed) => () => {
            seed |= 0;
            seed = (seed + 0x6d2b79f5) | 0;
            let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
            t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
            return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
        };

        function regen() {
            list = [];
            const r = rng(7);
            const n = Math.min(1800, Math.round((S.density * (lite ? 0.6 : 1) * W * H) / 1e5));
            for (let i = 0; i < n; i++) {
                let x = r();
                let y = r();
                if (r() < S.milky * 0.55) {
                    const t = (r() - 0.5) * 1.7;
                    const g = (r() + r() + r() - 1.5) * 0.16;
                    x = 0.5 + t * 0.951 + (g * 0.309 * H) / W;
                    y = 0.37 - (t * 0.309 * W) / H + g * 0.951;
                    x -= Math.floor(x);
                    y -= Math.floor(y);
                }
                const q = r();
                const d = q < 0.62 ? 0.25 : q < 0.9 ? 0.55 : 1;
                const tc = r();
                const c = tc < S.tint * 0.3 ? "#ffd9cf" : tc < S.tint * 0.6 ? "#cfd6ff" : "#ffffff";
                list.push({x, y, d, c, s: (0.55 + d * 0.95) * S.starSize * (0.7 + r() * 0.6), b: 0.3 + 0.7 * (d * 0.55 + r() * 0.45), sp: 0.6 + r() * 2.2, ph: r() * 6.28});
            }
            list.sort((a, b) => (a.c < b.c ? -1 : a.c > b.c ? 1 : 0)); // one fillStyle change per colour while drawing
            dirty = true;
        }

        function draw(t) {
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, W, H);
            const ox = par.x * S.parallax;
            const oy = par.y * S.parallax - scrollY * 0.06 * (S.parallax / 20);
            let colour = "";
            for (const s of list) {
                const x = (((s.x * W + (ox - drift) * s.d) % W) + W) % W;
                const y = (((s.y * H + oy * s.d) % H) + H) % H;
                ctx.globalAlpha = s.b * (1 - S.twinkle * 0.7 * (0.5 + 0.5 * Math.sin(t * s.sp + s.ph)));
                if (s.c !== colour) {
                    colour = s.c;
                    ctx.fillStyle = colour;
                }
                if (s.s < 1.3) {
                    ctx.fillRect(x - s.s / 2, y - s.s / 2, s.s, s.s);
                } else {
                    ctx.beginPath();
                    ctx.arc(x, y, s.s / 2, 0, 6.283);
                    ctx.fill();
                }
            }
            ctx.lineWidth = 1.4;
            for (const m of shots) {
                const hx = m.x + m.vx * m.age;
                const hy = m.y + m.vy * m.age;
                const g = ctx.createLinearGradient(hx, hy, hx - m.vx * 0.14, hy - m.vy * 0.14);
                g.addColorStop(0, "rgba(255,255,255,1)");
                g.addColorStop(1, "rgba(255,255,255,0)");
                ctx.globalAlpha = Math.sin(Math.PI * (m.age / m.life));
                ctx.strokeStyle = g;
                ctx.beginPath();
                ctx.moveTo(hx, hy);
                ctx.lineTo(hx - m.vx * 0.14, hy - m.vy * 0.14);
                ctx.stroke();
            }
            ctx.globalAlpha = 1;
        }

        let last = 0;
        let lastDraw = 0;
        function frame(t) {
            requestAnimationFrame(frame);
            if (held()) {
                // Redraw once the hold lifts, in case the window changed under it.
                dirty = true;
                last = t;
                return;
            }
            const dt = Math.min(0.1, (t - last) / 1000 || 0);
            last = t;
            if (reduce) {
                if (dirty) {
                    draw(0);
                    dirty = false;
                }
                return;
            }
            const ease = Math.min(1, dt * 3);
            par.x += (target.x - par.x) * ease;
            par.y += (target.y - par.y) * ease;
            const moving = S.parallax > 0 && Math.abs(target.x - par.x) + Math.abs(target.y - par.y) > 0.002;
            if (scrollY !== lastScroll) {
                lastScroll = scrollY;
                dirty = dirty || S.parallax > 0;
            }
            drift += dt * S.drift * 10;
            if (S.shooting > 0 && Math.random() < dt * S.shooting * 0.3) {
                shots.push({x: W * (0.25 + Math.random() * 0.8), y: H * Math.random() * 0.45, vx: -(600 + Math.random() * 400), vy: 220 + Math.random() * 180, age: 0, life: 0.55 + Math.random() * 0.45});
            }
            for (const m of shots) {
                m.age += dt;
            }
            shots = shots.filter((m) => m.age < m.life);
            const live = S.twinkle > 0 || S.drift > 0;
            if (moving || shots.length > 0 || dirty || (live && t - lastDraw >= 33)) {
                draw(t / 1000);
                lastDraw = t;
                dirty = false;
            }
        }

        addEventListener("pointermove", (event) => {
            if (event.pointerType === "mouse") {
                target.x = (event.clientX / W) * 2 - 1;
                target.y = (event.clientY / H) * 2 - 1;
            }
        }, {passive: true});
        document.documentElement.addEventListener("pointerleave", () => {
            target.x = 0;
            target.y = 0;
        });
        requestAnimationFrame(frame);

        return {
            resize() {
                dpr = Math.min(2, devicePixelRatio || 1);
                canvas.width = Math.round(W * dpr);
                canvas.height = Math.round(H * dpr);
                regen();
            },
        };
    })();
    // #endregion

    // #region Aurora
    const aurora = (() => {
        const canvas = $("[data-bd-aurora]");
        const ctx = canvas.getContext("2d");
        const Q = 0.4;
        let w = 1;
        let h = 1;
        let cx = 0;
        let cy = 0;
        let R = 0;
        let event = null;
        let nextAt = 0;
        let lastDraw = 0;
        let pending = true;
        let wasOn = false;
        let seed = 1;

        const hash = (i) => {
            const x = Math.sin(i * 127.1 + seed * 311.7) * 43758.5453;
            return x - Math.floor(x);
        };
        const noise = (x) => {
            const i = Math.floor(x);
            const f = x - i;
            const u = f * f * (3 - 2 * f);
            return hash(i) * (1 - u) + hash(i + 1) * u;
        };
        const smooth = (a, b, x) => {
            const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
            return t * t * (3 - 2 * t);
        };

        const schedule = (t, soon) => {
            nextAt = t + (soon ? 8000 + Math.random() * 12000 : S.auroraEvery * 60000 * (0.5 + Math.random()));
        };
        const trigger = (t) => {
            seed = 1 + Math.random() * 50;
            event = {start: t, len: S.auroraLength * 1000, x: Math.min(0.92, Math.max(0.08, S.auroraX + (Math.random() - 0.5) * 0.4))};
        };
        const level = (t) => {
            if (S.auroraMode === "always") {
                return 1;
            }
            if (!event) {
                return 0;
            }
            const p = (t - event.start) / event.len;
            if (p >= 1) {
                event = null;
                schedule(t, false);
                return 0;
            }
            return smooth(0, 0.22, p) * (1 - smooth(0.62, 1, p));
        };

        function draw(t, lv) {
            ctx.globalCompositeOperation = "source-over";
            ctx.clearRect(0, 0, w, h);
            if (lv <= 0.003 || !R) {
                return;
            }
            ctx.globalCompositeOperation = "lighter";
            const sec = (t / 1000) * S.auroraSpeed;
            const xc = (event && S.auroraMode === "events" ? event.x : S.auroraX) * W * Q;
            const span = S.auroraWidth * W * Q;
            const A = span / R;
            const ac = Math.asin(Math.max(-0.99, Math.min(0.99, (xc - cx) / R)));
            const HH = S.auroraHeight * Q;
            const lift = S.auroraLift * Q;
            const k = lv * S.aurora;
            // A faint diffuse glow under the curtains
            const glow = ctx.createRadialGradient(cx, cy, R + lift - 4 * Q, cx, cy, R + lift + HH * 1.2);
            glow.addColorStop(0, rgba(S.auroraColor, 0));
            glow.addColorStop(0.08, rgba(S.auroraColor, 0.22 * k));
            glow.addColorStop(0.5, rgba(S.auroraTop, 0.06 * k));
            glow.addColorStop(1, rgba(S.auroraTop, 0));
            ctx.fillStyle = glow;
            ctx.beginPath();
            const a0 = ac - A / 2 - Math.PI / 2;
            const a1 = ac + A / 2 - Math.PI / 2;
            ctx.arc(cx, cy, R + lift + HH * 1.2, a0, a1);
            ctx.arc(cx, cy, R + lift - 4 * Q, a1, a0, true);
            ctx.closePath();
            ctx.fill();
            // Curtains: thin slices along the limb; folds move slowly, rays shimmer, the lower edge waves.
            const n = Math.min(420, Math.ceil(span / 1.4));
            const step = A / n;
            const sharp = 1 + S.auroraRays * 4;
            for (let i = 0; i < n; i++) {
                const u = (i + 0.5) / n;
                const a = ac + (u - 0.5) * A;
                const ends = Math.pow(Math.sin(Math.PI * u), 0.7);
                const folds = 0.25 + 0.75 * smooth(0.25, 0.8, noise(u * 7 + sec * 0.05));
                const rays = Math.pow(0.35 + 0.65 * noise(u * 90 - sec * 0.35), sharp) * S.auroraRays + (1 - S.auroraRays) * 0.6;
                const b = k * ends * folds * rays;
                if (b < 0.008) {
                    continue;
                }
                const base = R + lift + (noise(u * 5 + sec * 0.04 + 9) - 0.5) * 26 * Q + (noise(u * 23 + sec * 0.2) - 0.5) * 6 * Q;
                const top = base + HH * (0.4 + 0.6 * noise(u * 11 + sec * 0.07 + 30));
                const dx = Math.sin(a);
                const dy = -Math.cos(a);
                const px = Math.cos(a);
                const py = Math.sin(a);
                const half = (R * step) / 2 + 0.35;
                const r0 = base - 3 * Q;
                const g = ctx.createLinearGradient(cx + dx * r0, cy + dy * r0, cx + dx * top, cy + dy * top);
                g.addColorStop(0, rgba(S.auroraColor, 0));
                g.addColorStop(0.05, rgba(S.auroraColor, b));
                g.addColorStop(0.22, rgba(S.auroraColor, b * 0.55));
                g.addColorStop(0.6, rgba(S.auroraTop, b * 0.28));
                g.addColorStop(1, rgba(S.auroraTop, 0));
                ctx.fillStyle = g;
                ctx.beginPath();
                ctx.moveTo(cx + dx * r0 - px * half, cy + dy * r0 - py * half);
                ctx.lineTo(cx + dx * r0 + px * half, cy + dy * r0 + py * half);
                ctx.lineTo(cx + dx * top + px * half, cy + dy * top + py * half);
                ctx.lineTo(cx + dx * top - px * half, cy + dy * top - py * half);
                ctx.fill();
            }
        }

        function frame(t) {
            requestAnimationFrame(frame);
            if (held()) {
                return;
            }
            if (S.auroraMode === "events" && !event) {
                if (!nextAt) {
                    schedule(t, true);
                }
                if (t >= nextAt) {
                    trigger(t);
                }
            }
            const lv = level(t);
            const on = lv > 0.003;
            if ((on && t - lastDraw >= 33) || pending || on !== wasOn) {
                draw(t, lv);
                lastDraw = t;
                pending = false;
                wasOn = on;
            }
        }

        const enabled = S.aurora > 0 && !(reduce && S.auroraMode === "events");
        if (enabled) {
            requestAnimationFrame(frame);
        }

        return {
            resize() {
                w = Math.max(1, Math.round(W * Q));
                h = Math.max(1, Math.round(H * Q));
                canvas.width = w;
                canvas.height = h;
                const Rr = earth.offsetWidth / 2;
                R = Rr * Q;
                cx = (S.earthX / 100) * W * Q;
                cy = (earth.offsetTop + Rr) * Q;
                pending = true;
                if (enabled && reduce) {
                    draw(0, 1);
                }
            },
        };
    })();
    // #endregion

    // #region Start
    function resize() {
        W = root.clientWidth;
        H = root.clientHeight;
        stars.resize();
        aurora.resize();
        geometry();
    }
    noiseColours();
    loadMap();
    resize();
    syncSoon();
    new ResizeObserver(resize).observe(root);
    // #endregion
})();
