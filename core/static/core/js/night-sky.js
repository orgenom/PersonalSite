/**
 * Night sky background for the portfolio.
 *
 * Fills the fixed `.sky` element with three parallax star layers, then spawns
 * comets and satellites at random intervals. Motion effects are skipped when
 * the visitor prefers reduced motion, and spawning pauses while the tab is
 * hidden. Also pauses the footer planet's spin while it is off screen.
 *
 * The parallax uses a CSS scroll-driven animation where the browser supports
 * one (it stays in step with the page); elsewhere this script moves the layers
 * on scroll.
 */
(() => {
    "use strict";

    // #region Configuration
    /**
     * @typedef {Object} LayerConfig
     * @property {number} share Fraction of all stars placed in this layer.
     * @property {number} parallax Scroll speed relative to the page (0 = fixed).
     * @property {[number, number]} size Star diameter range in pixels.
     * @property {[number, number]} opacity Star opacity range.
     * @property {boolean} glow Whether stars in this layer get a soft halo.
     */

    /** @type {LayerConfig[]} */
    const LAYERS = [
        { share: 0.55, parallax: 0.03, size: [0.6, 1.2], opacity: [0.35, 0.7], glow: false },
        { share: 0.30, parallax: 0.08, size: [1.0, 1.8], opacity: [0.5, 0.85], glow: false },
        { share: 0.15, parallax: 0.15, size: [1.6, 2.6], opacity: [0.7, 1.0], glow: true },
    ];

    /** Star tints and how often each appears; weights sum to 1. */
    const STAR_COLORS = [
        { color: "#ffffff", weight: 0.78 },
        { color: "#cfe0ff", weight: 0.10 },
        { color: "#ffe2b0", weight: 0.07 },
        { color: "#ffb3a6", weight: 0.05 },
    ];

    const AREA_PER_STAR = 3500;
    const MIN_STARS = 80;
    const MAX_STARS = 420;
    const TWINKLE_SHARE = 0.6;
    /** Most stars that twinkle at once; each one is its own animated GPU layer. */
    const MAX_TWINKLING = 90;

    const COMET_FIRST_DELAY_MS = 2500;
    const COMET_INTERVAL_MS = [7000, 16000];
    const COMET_SPEED_PX_S = [360, 560];
    const COMET_IGNITE_MS = 350;
    const COMET_EDGE_MARGIN = 12;
    const SATELLITE_FIRST_DELAY_MS = 8000;
    const SATELLITE_INTERVAL_MS = [50000, 75000];
    // #endregion

    // #region Helpers
    /**
     * Returns a random number in [min, max).
     * @param {number} min
     * @param {number} max
     * @returns {number}
     */
    const rand = (min, max) => min + Math.random() * (max - min);

    /**
     * Picks a star color using the weights in STAR_COLORS.
     * @returns {string} A CSS color.
     */
    function pickStarColor() {
        let roll = Math.random();
        for (const { color, weight } of STAR_COLORS) {
            roll -= weight;
            if (roll <= 0) {
                return color;
            }
        }
        return STAR_COLORS[0].color;
    }

    const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");

    /**
     * Whether animated effects should run.
     * @returns {boolean}
     */
    const motionAllowed = () => !motionQuery.matches;

    /** Whether base.css drives the parallax with a scroll timeline. */
    const scrollDriven = window.CSS?.supports?.("animation-timeline", "scroll()") ?? false;
    // #endregion

    // #region Starfield
    /** @type {HTMLElement | null} */
    const sky = document.querySelector(".sky");
    if (!sky) {
        return;
    }

    /** @type {{ el: HTMLElement, parallax: number }[]} */
    let layers = [];
    let builtForWidth = 0;

    /**
     * How far a layer moves over the whole page at its parallax speed (0 without motion).
     * @param {number} parallax
     * @returns {number} Distance in pixels.
     */
    function layerShift(parallax) {
        const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
        return motionAllowed() ? parallax * maxScroll : 0;
    }

    /**
     * Height a layer needs so it still covers the viewport after scrolling to
     * the bottom of the page at its parallax speed.
     * @param {number} parallax
     * @returns {number} Height in pixels.
     */
    function layerHeight(parallax) {
        return Math.ceil(window.innerHeight + layerShift(parallax));
    }

    /**
     * Creates a single star element.
     * @param {LayerConfig} config Layer the star belongs to.
     * @param {number} twinkleChance Probability that this star twinkles.
     * @returns {HTMLElement}
     */
    function createStar(config, twinkleChance) {
        const star = document.createElement("span");
        star.className = config.glow ? "star star--glow" : "star";
        star.style.left = `${rand(0, 100).toFixed(3)}%`;
        star.style.top = `${rand(0, 100).toFixed(3)}%`;
        star.style.setProperty("--size", `${rand(...config.size).toFixed(2)}px`);
        star.style.setProperty("--o", rand(...config.opacity).toFixed(2));
        star.style.setProperty("--color", pickStarColor());

        if (motionAllowed() && Math.random() < twinkleChance) {
            star.classList.add("star--twinkle");
            star.style.setProperty("--duration", `${rand(2.5, 6).toFixed(2)}s`);
            star.style.setProperty("--delay", `${(-rand(0, 6)).toFixed(2)}s`);
        }
        return star;
    }

    /** Rebuilds every star layer for the current viewport size. */
    function buildStarfield() {
        layers.forEach(({ el }) => el.remove());
        layers = [];

        const viewportArea = window.innerWidth * window.innerHeight;
        const total = Math.min(MAX_STARS, Math.max(MIN_STARS, Math.round(viewportArea / AREA_PER_STAR)));

        // Taller layers get proportionally more stars to keep density even.
        const plans = LAYERS.map((config) => {
            const height = layerHeight(config.parallax);
            return { config, height, count: Math.round(total * config.share * (height / window.innerHeight)) };
        });

        // Long pages make for many stars; spread the twinkle budget evenly across them.
        const starCount = plans.reduce((sum, plan) => sum + plan.count, 0);
        const twinkleChance = Math.min(TWINKLE_SHARE, MAX_TWINKLING / Math.max(1, starCount));

        for (const { config, height, count } of plans) {
            const el = document.createElement("div");
            el.className = "sky__layer";
            el.style.height = `${height}px`;

            const fragment = document.createDocumentFragment();
            for (let i = 0; i < count; i++) {
                fragment.appendChild(createStar(config, twinkleChance));
            }
            el.appendChild(fragment);
            sky.appendChild(el);
            layers.push({ el, parallax: config.parallax });
        }

        builtForWidth = window.innerWidth;
        applyParallax();
    }

    /** Resizes layers when the page height changes, without moving stars between layers. */
    function resizeLayers() {
        for (const layer of layers) {
            layer.el.style.height = `${layerHeight(layer.parallax)}px`;
        }
        if (scrollDriven) {
            applyParallax();
        }
    }
    // #endregion

    // #region Parallax
    let parallaxQueued = false;

    /**
     * Shifts each layer up by its share of the current scroll offset. With a scroll
     * timeline it only updates --shift, the distance the CSS animation covers.
     */
    function applyParallax() {
        parallaxQueued = false;
        if (scrollDriven) {
            for (const { el, parallax } of layers) {
                el.style.setProperty("--shift", `${layerShift(parallax).toFixed(2)}px`);
            }
            return;
        }

        const scrollY = motionAllowed() ? window.scrollY : 0;
        for (const { el, parallax } of layers) {
            el.style.transform = `translate3d(0, ${(-scrollY * parallax).toFixed(2)}px, 0)`;
        }
    }

    /** Schedules a parallax update for the next frame. */
    function queueParallax() {
        if (!parallaxQueued) {
            parallaxQueued = true;
            window.requestAnimationFrame(applyParallax);
        }
    }
    // #endregion

    // #region Comets
    /**
     * Distance along a direction from a start point to where it leaves the viewport.
     * @param {number} x Start x in pixels.
     * @param {number} y Start y in pixels.
     * @param {number} dirX Unit direction x.
     * @param {number} dirY Unit direction y.
     * @param {number} width Viewport width in pixels.
     * @param {number} height Viewport height in pixels.
     * @returns {number} Distance in pixels (0 if the point is already past that edge).
     */
    function distanceToEdge(x, y, dirX, dirY, width, height) {
        const toX = dirX > 0 ? (width - x) / dirX : dirX < 0 ? -x / dirX : Infinity;
        const toY = dirY > 0 ? (height - y) / dirY : dirY < 0 ? -y / dirY : Infinity;
        return Math.max(0, Math.min(toX, toY));
    }

    /**
     * Sends one comet across the sky, usually right to left and descending.
     * It fades in where it starts, then flies at a constant speed until its
     * whole tail has left the viewport.
     */
    function spawnComet() {
        if (document.hidden || !motionAllowed()) {
            return;
        }

        const width = window.innerWidth;
        const height = window.innerHeight;
        const scale = Math.min(1, width / 900);
        const length = rand(140, 260) * scale;
        const leftward = Math.random() < 0.7;
        const descent = rand(18, 38);
        const angle = leftward ? 180 - descent : descent;
        const radians = (angle * Math.PI) / 180;
        const dirX = Math.cos(radians);
        const dirY = Math.sin(radians);

        const startX = leftward ? rand(0.35, 1.05) * width : rand(-0.05, 0.65) * width;
        const startY = rand(-0.05, 0.45) * height;

        // The head has to travel one tail length past the edge before the tail end clears it.
        const distance = distanceToEdge(startX, startY, dirX, dirY, width, height) + length + COMET_EDGE_MARGIN;
        const speed = rand(...COMET_SPEED_PX_S) * Math.max(0.55, scale);
        const duration = (distance / speed) * 1000;
        const ignite = Math.min(0.3, COMET_IGNITE_MS / duration);
        const dx = dirX * distance;
        const dy = dirY * distance;

        const comet = document.createElement("span");
        comet.className = "comet";
        comet.style.width = `${length.toFixed(1)}px`;
        comet.style.left = `${(startX - length).toFixed(1)}px`;
        comet.style.top = `${startY.toFixed(1)}px`;
        sky.appendChild(comet);

        const animation = comet.animate(
            [
                { transform: `translate(0px, 0px) rotate(${angle}deg) scaleX(0.35)`, opacity: 0 },
                {
                    transform: `translate(${(dx * ignite).toFixed(1)}px, ${(dy * ignite).toFixed(1)}px) rotate(${angle}deg) scaleX(1)`,
                    opacity: 1,
                    offset: ignite,
                },
                { transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) rotate(${angle}deg) scaleX(1)`, opacity: 1 },
            ],
            { duration, easing: "linear" },
        );
        animation.onfinish = () => comet.remove();
        animation.oncancel = () => comet.remove();
    }

    /** Spawns a comet, then schedules the next one at a random interval. */
    function cometLoop() {
        spawnComet();
        window.setTimeout(cometLoop, rand(...COMET_INTERVAL_MS));
    }
    // #endregion

    // #region Satellites
    /** Drifts a dim satellite with a blinking red light across the sky. */
    function spawnSatellite() {
        if (document.hidden || !motionAllowed()) {
            return;
        }

        const width = window.innerWidth;
        const height = window.innerHeight;
        const leftToRight = Math.random() < 0.5;
        const startY = rand(0.08, 0.5) * height;
        const endY = startY + rand(-0.15, 0.15) * height;
        const startX = leftToRight ? -10 : width + 10;
        const endX = leftToRight ? width + 10 : -10;

        const satellite = document.createElement("span");
        satellite.className = "satellite";
        sky.appendChild(satellite);

        const animation = satellite.animate(
            [
                { transform: `translate(${startX}px, ${startY.toFixed(1)}px)` },
                { transform: `translate(${endX}px, ${endY.toFixed(1)}px)` },
            ],
            { duration: rand(38000, 50000), easing: "linear" },
        );
        animation.onfinish = () => satellite.remove();
        animation.oncancel = () => satellite.remove();
    }

    /** Spawns a satellite, then schedules the next one at a random interval. */
    function satelliteLoop() {
        spawnSatellite();
        window.setTimeout(satelliteLoop, rand(...SATELLITE_INTERVAL_MS));
    }
    // #endregion

    // #region Planet
    const planetSurface = document.querySelector(".planet__surface");
    if (planetSurface && "IntersectionObserver" in window) {
        // The spinning surface is a huge layer; there is no point animating it out of sight.
        new IntersectionObserver(([entry]) => {
            planetSurface.classList.toggle("is-paused", !entry.isIntersecting);
        }).observe(planetSurface.closest(".site-footer") ?? planetSurface);
    }
    // #endregion

    // #region Initialisation
    let resizeTimer = 0;

    /** Rebuilds stars after a width change; height-only changes (mobile toolbars) just resize layers. */
    function handleResize() {
        window.clearTimeout(resizeTimer);
        resizeTimer = window.setTimeout(() => {
            if (window.innerWidth !== builtForWidth) {
                buildStarfield();
            } else {
                resizeLayers();
                queueParallax();
            }
        }, 200);
    }

    buildStarfield();

    if (!scrollDriven) {
        window.addEventListener("scroll", queueParallax, { passive: true });
    }
    window.addEventListener("resize", handleResize);
    window.addEventListener("load", resizeLayers);
    if ("ResizeObserver" in window) {
        new ResizeObserver(resizeLayers).observe(document.body);
    }
    motionQuery.addEventListener("change", buildStarfield);

    window.setTimeout(cometLoop, COMET_FIRST_DELAY_MS);
    window.setTimeout(satelliteLoop, SATELLITE_FIRST_DELAY_MS);
    // #endregion
})();
