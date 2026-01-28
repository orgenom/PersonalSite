# 3D Solar System Scrollytelling — Master TODO

> Complete implementation checklist from zero to production.
> Covers MVP, polish, and future enhancements.

---

## Legend

- `[ ]` — Not started
- `[~]` — In progress
- `[x]` — Complete
- `[!]` — Blocked / needs decision
- `📦` — Manual step (download, install, configure)
- `🧪` — Requires testing
- `📝` — Documentation task

---

## Phase 0: Project Setup & Prerequisites

### 0.1 Environment Setup
- [x] 📦 Ensure Node.js v18+ installed (`node -v`) — v24.11.1
- [x] 📦 Ensure npm installed (`npm -v`) — v11.6.2
- [ ] 📦 Install VS Code extensions:
  - [ ] Svelte for VS Code
  - [ ] Three.js snippets (optional)
  - [ ] ESLint
  - [ ] Prettier

### 0.2 Repository Preparation
- [x] Create new branch for 3D implementation (`git checkout -b feature/3d-solar-system`)
- [x] Review existing SvelteKit project structure
- [x] Identify files to keep vs. replace
- [ ] 📝 Document breaking changes to existing site

### 0.3 Dependency Installation
- [x] Install Threlte packages:
  ```bash
  npm install @threlte/core@^8.3.1 @threlte/extras@^9.7.1 three@^0.170.0
  ```
  Installed: @threlte/core@8.3.1, @threlte/extras@9.7.1, three@0.182.0
- [x] Install types for Three.js:
  ```bash
  npm install -D @types/three
  ```
  Installed: @types/three@0.182.0
- [x] Install scroll libraries:
  ```bash
  npm install gsap lenis
  ```
  Installed: gsap@3.14.2, lenis@1.3.17
- [x] Install post-processing:
  ```bash
  npm install postprocessing
  ```
  Installed: postprocessing@6.38.2
- [x] 🧪 Verify all dependencies install without conflicts
- [x] Update `package.json` with new scripts if needed

### 0.4 SvelteKit Configuration
- [x] Update `svelte.config.js` for SSR compatibility (adapter-static already configured)
- [x] Update `vite.config.ts` with SSR noExternal:
  ```ts
  ssr: {
    noExternal: ['three', 'postprocessing', '@threlte/core', '@threlte/extras']
  }
  ```
- [x] 🧪 Test that dev server starts without errors

---

## Phase 1: Asset Acquisition (Manual Downloads)

### 1.1 Skybox / Milky Way
- [x] 📦 Download NASA Deep Star Maps from [NASA SVS](https://svs.gsfc.nasa.gov/4851)
  - [x] Choose resolution: 4K (recommended) or 8K (high-end)
  - [x] Download equirectangular projection
- [x] Convert to WebP format (if not already):
  ```bash
  cwebp milky-way.jpg -o milky-way-4k.webp -q 85
  ```
- [x] Place in `static/textures/skybox/milky-way-4k.webp`

### 1.2 Planet Textures
- [x] 📦 Download from [SolarSystemScope](https://www.solarsystemscope.com/textures/)
  - [x] **Earth:** color (1k-8k), normal (1k-8k), specular (1k-8k), clouds (1k-8k), night (1k-8k)
  - [x] **Mars:** color (1k-8k)
  - [x] **Jupiter:** color (1k-8k)
  - [x] **Saturn:** color (1k-8k), ring color, ring alpha (1k-8k)
  - [x] **Mercury:** color (1k-8k)
  - [x] **Venus:** atmosphere (1k-4k), surface (1k-8k)
  - [x] **Uranus:** color (1k-4k)
  - [x] **Neptune:** color (1k-2k)
- [x] Create resolution variants for each planet (1k, 2k, 4k, 8k where available)
- [x] Convert all to WebP format for compression

### 1.3 Moon Textures
- [x] 📦 Download moon textures from SolarSystemScope or NASA:
  - [x] **Luna** (Earth) — 1k-8k
  - [x] **Phobos** (Mars) — 1k
  - [x] **Deimos** (Mars) — 1k-4k
  - [x] **Io** (Jupiter) — 1k-8k
  - [x] **Europa** (Jupiter) — 1k-8k
  - [x] **Ganymede** (Jupiter) — 1k-8k
  - [x] **Callisto** (Jupiter) — 1k-8k
  - [x] **Titan** (Saturn) — 1k-8k
  - [x] **Enceladus** (Saturn) — 1k-8k
  - [x] **Mimas** (Saturn) — 1k-8k
  - [x] **Dione** (Saturn) — 1k-8k
  - [x] **Rhea** (Saturn) — 1k-8k
  - [x] **Iapetus** (Saturn) — 1k-8k
  - [x] **Tethys** (Saturn) — 1k-8k
  - [x] **Triton** (Neptune) — 1k-8k
  - [x] **Charon** (Pluto) — 1k-4k
- [x] Place in `static/textures/moons/{moon-name}/color.webp`
- [x] Create 1k versions for low-end devices

### 1.4 Sun Assets
- [x] 📦 Download sun color texture (1k-8k)
- [x] 📦 Download lens flare textures from Three.js examples:
  - [x] `lensflare0.webp` (main flare)
  - [x] `lensflare0_alpha.webp`
  - [x] `lensflare1.webp`
  - [x] `lensflare2.webp`
  - [x] `lensflare3.webp`
- [x] Convert to WebP and place in `static/textures/sun/lensflare/`

### 1.5 Saturn Rings
- [x] 📦 Download Saturn ring textures:
  - [x] Color texture (radial gradient)
  - [x] Alpha/transparency texture (1k-8k)
- [x] Place in `static/textures/planets/saturn/rings/`

### 1.6 Easter Egg Assets (Optional)
- [ ] 📦 Find or create ISS model/texture
- [ ] 📦 Find or create Voyager probe model/texture
- [ ] 📦 Create comet nucleus + tail textures
- [ ] Place in `static/textures/easter-eggs/`

### 1.7 Asset Verification
- [x] 🧪 Verify all textures load correctly (no 404s) — 177 assets total
- [x] 🧪 Check total asset size — ~147MB (all resolutions, WebP optimized)
- [x] Create loading manifest for async loading (see texture-manifest.ts, texture-types.ts)
- [x] 📝 Document all asset sources and licenses (see ASSET_SOURCES.md)

---

## Phase 2: Core Infrastructure

### 2.1 Directory Structure Creation
- [x] Create folder structure:
  ```
  src/lib/components/solar-system/
  src/lib/utils/
  src/lib/stores/
  src/lib/data/
  src/lib/types/
  ```
- [x] Create placeholder files for each component

### 2.2 TypeScript Types
- [x] Create `src/lib/types/solar-system.ts`:
  - [x] `JourneyPhase` type (union type instead of enum for better tree-shaking)
  - [x] `JourneyStop` interface
  - [x] `KeplerianElements` interface
  - [x] `MoonData` interface
  - [x] `CustomDestination` interface
  - [x] `DeviceProfile` interface
  - [x] `DestinationType` type
  - [x] Additional types: `Position3D`, `CameraState`, `RocketTransform`, `RocketHeatState`, etc.

### 2.3 Device Profile Utility
- [x] Create `src/lib/utils/device-profile.ts` (standalone utility with getDeviceProfile())
- [x] Implement WebGL renderer detection
- [x] Implement mobile/tablet detection
- [x] Implement GPU tier detection (low/medium/high)
- [x] Define quality presets:
  - [x] Star count per tier (500/2000/8000)
  - [x] Texture resolution per tier (1k/2k/4k)
  - [x] Effects enabled per tier (bloom, lensflare, shadows, atmosphere)
- [ ] 🧪 Test on multiple devices/browsers

### 2.4 Journey State Store
- [x] Create `src/lib/stores/journey.svelte.ts`
- [x] Implement Svelte 5 runes:
  - [x] `scrollProgress` ($state)
  - [x] `phase` ($derived from scrollProgress)
  - [x] `currentStop` ($derived from scrollProgress)
  - [x] `rocketHeat` ($derived from phase)
  - [x] `zoomLevel` ($derived from phase + progress)
  - [x] `simulationTime` ($state)
- [x] Implement phase calculation logic
- [x] Implement multi-stop phase detection
- [ ] 🧪 Unit test phase transitions

### 2.5 Canvas Wrapper
- [x] Create `src/lib/components/solar-system/Canvas.svelte`
- [x] Configure Threlte Canvas:
  - [x] `logarithmicDepthBuffer: true`
  - [x] Dynamic `antialias` based on device profile
  - [x] Dynamic `powerPreference` based on device tier
- [x] Add loading state UI
- [x] Handle WebGL context loss gracefully
- [ ] 🧪 Test canvas renders

---

## Phase 3: Data Layer

### 3.1 Planetary Data
- [x] Create `src/lib/data/planets.ts`
- [x] Embed JPL Keplerian elements for:
  - [x] Mercury (for completeness)
  - [x] Venus
  - [x] Earth
  - [x] Mars
  - [x] Jupiter
  - [x] Saturn
  - [x] (Optional: Uranus, Neptune)
- [x] Include rate-of-change values per century
- [x] Include physical data (radius, color hints)
- [x] 📝 Document data source (NASA JPL)

### 3.2 Orbital Mechanics
- [x] Create `src/lib/utils/orbital-mechanics.ts`
- [x] Implement Julian Date converter:
  - [x] `dateToJulian(date: Date): number`
- [x] Implement Kepler equation solver:
  - [x] Newton-Raphson iteration (3-5 iterations)
  - [x] `solveKepler(M: number, e: number): number`
- [x] Implement position calculator:
  - [x] `getPlanetPosition(planet: string, julianDate: number): Vector3`
  - [x] Apply all rotations (i, Ω, ω)
- [x] Implement scale functions:
  - [x] `scaleDistance(au: number): number` (logarithmic)
  - [x] `scalePlanetRadius(km: number): number` (artistic)
- [ ] 🧪 Unit test against known positions
- [ ] 🧪 Compare output to online ephemeris

### 3.3 Moon Data
- [x] Create `src/lib/data/moons.ts`
- [x] Define moon data for each planet:
  - [x] Earth: Luna
  - [x] Mars: Phobos, Deimos
  - [x] Jupiter: Io, Europa, Ganymede, Callisto
  - [x] Saturn: Titan, Enceladus, Mimas, Dione, Rhea, Iapetus, Tethys
  - [x] Neptune: Triton
- [x] Include orbital parameters (radius, period)
- [x] Implement `getMoonsForPlanet(planet: string): MoonData[]`

### 3.4 Journey Route Configuration
- [x] Create `src/lib/data/journey-route.ts`
- [x] Define journey stops:
  ```ts
  const JOURNEY_ROUTE: JourneyStop[] = [
    { planet: 'earth', section: 'about', scrollStart: 0, scrollEnd: 0.25 },
    { planet: 'mars', section: 'projects', scrollStart: 0.25, scrollEnd: 0.5 },
    { planet: 'jupiter', section: 'skills', scrollStart: 0.5, scrollEnd: 0.75 },
    { planet: 'saturn', section: 'contact', scrollStart: 0.75, scrollEnd: 1.0 },
  ];
  ```
- [x] Implement helper functions:
  - [x] `getStopAtProgress(progress: number): JourneyStop`
  - [x] `getPhaseWithinStop(progress: number, stop: JourneyStop): JourneyPhase`

### 3.5 Custom Destinations Schema
- [x] Create `src/lib/data/custom-destinations.ts`
- [x] Define types for destination types (planet, moon, station, asteroid, portal)
- [x] Create example custom destinations:
  - [x] Blog station orbiting Earth
  - [x] Project asteroid in belt
  - [x] LinkedIn portal
  - [x] GitHub portal
- [x] Implement position calculators for each mode (fixed, orbital, orbits-parent)

### 3.6 Spline Path Generator
- [x] Create `src/lib/utils/spline-path.ts`
- [x] Implement `createMultiStopPath(stops: JourneyStop[], simulationDate: number)`
- [x] Add arc waypoints between stops (above orbital plane)
- [x] Implement `getRocketTransform(curve, progress)`:
  - [x] Position from curve
  - [x] LookAt from tangent
  - [x] Bank angle (optional)
- [x] 🧪 Visualize path in debug mode (DebugPath.svelte component)

---

## Phase 4: Scroll Engine

### 4.1 Lenis Setup
- [x] Create `src/lib/utils/scroll-engine.ts`
- [x] Initialize Lenis with options:
  - [x] `lerp: 0.1`
  - [x] `smoothWheel: true`
  - [x] `smoothTouch: true`
  - [x] `touchMultiplier: 2`
- [x] Sync with GSAP ticker
- [x] Implement cleanup/destroy function

### 4.2 GSAP ScrollTrigger Integration
- [x] Register ScrollTrigger plugin
- [x] Create ScrollTrigger for journey container:
  - [x] `trigger: '#journey-container'`
  - [x] `start: 'top top'`
  - [x] `end: 'bottom bottom'`
  - [x] `scrub: 1.5` (smooth catch-up)
- [x] Bind `onUpdate` to journey state
- [ ] 🧪 Test scroll → progress mapping

### 4.3 Multi-Stop Snap Points (Optional Enhancement)
- [x] Configure snap points at each planet landing
- [x] Add "sticky" behavior when landing
- [x] Allow scroll to break away after threshold

### 4.4 Accessibility
- [x] Detect `prefers-reduced-motion`
- [x] Implement reduced motion fallback:
  - [x] Disable Lenis smoothing
  - [x] Skip heat-up animation (Rocket.svelte respects prefersReducedMotion)
  - [x] Reduce particle effects (Rocket exhaust reduced for reduced motion)
- [x] Add keyboard navigation (arrow keys)
- [ ] 🧪 Test with screen reader

### 4.5 Mobile Touch Handling
- [ ] 🧪 Test touch scroll on iOS Safari
- [ ] 🧪 Test touch scroll on Android Chrome
- [x] Adjust touch sensitivity if needed
- [x] Handle edge cases (pull-to-refresh, overscroll)

---

## Phase 5: Space Environment

### 5.1 Skybox Component
- [x] Create `src/lib/components/solar-system/Skybox.svelte`
- [x] Load Milky Way texture with `useTexture`
- [x] Create large sphere with `BackSide` material
- [x] Set `depthWrite: false` to always render behind
- [x] Handle texture loading state
- [ ] 🧪 Verify skybox renders correctly

### 5.2 Starfield Component
- [x] Create `src/lib/components/solar-system/Starfield.svelte`
- [x] Use `THREE.Points` with BufferGeometry (not InstancedMesh)
- [x] Generate random star positions in sphere
- [x] Add star variation:
  - [x] Random sizes (0.5 - 2.0)
  - [x] Random colors (white, blue-white, yellow, orange)
- [x] Implement twinkle effect:
  - [x] Animate opacity with noise function
  - [x] Use `useTask` for animation loop
- [x] Scale star count based on device profile
- [ ] 🧪 Test performance with 50K stars

### 5.3 Sun Component
- [x] Create `src/lib/components/solar-system/Sun.svelte`
- [x] Create emissive sphere at origin
- [x] Add glow sprite (billboard)
- [x] Add PointLight for scene illumination
- [x] Position at (0, 0, 0) — center of solar system
- [ ] 🧪 Verify sun illuminates planets

### 5.4 Post-Processing: Bloom
- [x] Create bloom effect in Scene.svelte
- [x] Set up EffectComposer:
  - [x] RenderPass
  - [x] BloomEffect (using postprocessing library instead of UnrealBloomPass)
- [x] Use `useTask` with `autoRender: false`
- [x] Handle resize events (update composer size)
- [x] Toggle bloom based on device profile
- [ ] 🧪 Test bloom effect on sun

### 5.5 Lens Flare
- [x] Create `src/lib/utils/lens-flare.ts`
- [x] Implement `createSunLensflare()` function
- [x] Add multiple LensflareElements (main + secondary)
- [x] Attach to Sun component (integrated via showLensflare prop)
- [x] Make lens flare conditional on camera angle
- [x] Toggle based on device profile
- [ ] 🧪 Test lens flare visibility

---

## Phase 6: Celestial Bodies

### 6.1 Planet Component
- [x] Create `src/lib/components/solar-system/Planet.svelte`
- [x] Props: planet ID, position, radius, textures
- [x] Load textures based on device profile resolution
- [x] Create sphere with MeshStandardMaterial:
  - [x] Color map
  - [x] Normal map (if high-end)
  - [x] Specular map (if applicable)
- [x] Add self-rotation animation (slow)
- [x] Handle click/hover for interaction (optional)
- [ ] 🧪 Test each planet renders correctly

### 6.2 Atmosphere Component
- [x] Create `src/lib/components/solar-system/Atmosphere.svelte`
- [x] Create slightly larger sphere around planet
- [x] Implement Fresnel glow shader (edge glow)
- [x] Make atmosphere color planet-specific:
  - [x] Earth: blue
  - [x] Mars: red-orange haze
  - [x] Jupiter: brown bands
  - [x] Titan: orange
- [x] Toggle based on device profile
- [ ] 🧪 Test atmosphere effect

### 6.3 Moon Component
- [x] Create `src/lib/components/solar-system/Moon.svelte`
- [x] Props: moon data, parent position, simulation time
- [x] Calculate orbital position (circular approximation)
- [x] Render textured sphere
- [x] Scale appropriately relative to parent
- [ ] 🧪 Test moons orbit parents

### 6.4 Saturn Rings Component
- [x] Create `src/lib/components/solar-system/SaturnRings.svelte`
- [x] Use RingGeometry with inner/outer radius
- [x] Load ring color + alpha textures
- [x] Set `DoubleSide` rendering
- [x] Set `transparent: true`
- [x] Rotate to match Saturn's axial tilt
- [ ] 🧪 Test rings render correctly

### 6.5 Asteroid Belt Component
- [x] Create `src/lib/components/solar-system/AsteroidBelt.svelte`
- [x] Use InstancedMesh for performance (3000+ asteroids)
- [x] Generate random positions between Mars-Jupiter (2.1-3.3 AU)
- [x] Add random rotations and scales
- [x] Implement slow belt rotation
- [x] Scale count based on device profile
- [ ] 🧪 Test performance with 5000 asteroids

### 6.6 Orbit Path Component (Visual Lines)
- [x] Create `src/lib/components/solar-system/OrbitPath.svelte`
- [x] Generate ellipse points from Keplerian elements
- [x] Use `LineLoop` or `Line` geometry
- [x] Subtle dashed line style
- [x] Toggle visibility option
- [ ] 🧪 Test orbit lines are accurate

### 6.7 Custom Destination Component
- [x] Create `src/lib/components/solar-system/CustomDestination.svelte`
- [x] Render based on destination type:
  - [x] Portal: Torus with glow + PointLight
  - [x] Station: Cylinder + solar panel boxes
  - [x] Asteroid: Low-poly rock sphere
  - [x] Planet/Moon: Standard sphere
- [x] Calculate position based on positioning mode
- [x] Add content tooltip/popup on interaction
- [ ] 🧪 Test each destination type

---

## Phase 7: Camera & Navigation

### 7.1 Camera Controller Component
- [x] Create `src/lib/components/solar-system/CameraController.svelte`
- [x] Bind camera position to spline path via progress
- [x] Implement phase-based behavior:
  - [x] LANDED: Close-up, slow orbit around planet
  - [x] HEATING: Slight shake effect
  - [x] LIFTOFF: Zoom out dramatically
  - [x] CRUISE: Wide view, follow rocket
  - [x] APPROACH: Zoom in to destination
  - [x] LANDING: Close-up destination
- [x] Use `camera.lookAt()` with smooth interpolation
- [x] Use `useTask` for frame-by-frame updates
- [ ] 🧪 Test camera follows rocket smoothly

### 7.2 Theatrical Zoom Curves
- [x] Define easing functions for zoom:
  - [x] Slow start (ease-in-out-cubic)
  - [x] Dramatic pullback on liftoff (ease-out-expo)
  - [x] Smooth approach on landing (ease-out-back)
- [x] Implement zoom level calculator per phase
- [ ] 🧪 Test zoom feels "cinematic"

### 7.3 Camera Shake (Heating Phase)
- [x] Add subtle camera shake during HEATING phase
- [x] Use Perlin noise or simplex noise
- [x] Intensity ramps up with heat
- [x] Stops at liftoff
- [ ] 🧪 Test shake feels natural

---

## Phase 8: Rocket & Effects

### 8.1 Rocket Component
- [x] Create `src/lib/components/solar-system/Rocket.svelte`
- [x] Design rocket geometry:
  - [x] Cone for nose
  - [x] Cylinder for body
  - [x] Fins (4 evenly spaced)
- [x] Position on spline path via progress
- [x] Orient to face travel direction (tangent)
- [ ] 🧪 Test rocket follows path

### 8.2 Heat Effect
- [x] Calculate heat intensity from phase (HEATING: 0→1)
- [x] Apply emissive material to rocket body
- [x] Change emissive color (cool → hot):
  - [x] Silver → Orange → Red → White-hot
- [x] Add glow PointLight under rocket
- [ ] 🧪 Test heat effect ramps up visually

### 8.3 Engine Glow / Exhaust
- [x] Add particle system for engine exhaust (optional)
- [x] Alternative: Sprite-based flame (3-layer: outer glow, main flame, inner core)
- [x] Intensity tied to phase:
  - [x] Off during LANDED
  - [x] Flickering during HEATING
  - [x] Full during LIFTOFF/CRUISE
  - [x] Reducing during APPROACH/LANDING
- [ ] 🧪 Test exhaust effect

### 8.4 Launch/Landing Animations
- [x] Animate rocket during liftoff:
  - [x] Ascend from planet surface
  - [x] Tilt toward travel direction
- [x] Animate during landing:
  - [x] Level out
  - [x] Descend to surface
  - [x] Engine cutoff
- [x] Use phase-based position interpolation (Svelte reactivity)

---

## Phase 9: Easter Eggs

### 9.1 Easter Eggs Component
- [x] Create `src/lib/components/solar-system/EasterEggs.svelte`
- [x] Container for all easter eggs
- [x] Visibility based on journey progress

### 9.2 ISS Near Earth
- [x] Create ISS model (simplified boxes):
  - [x] Main truss
  - [x] Solar panel arrays
  - [x] Modules
- [x] Position in low Earth orbit
- [x] Visible only when LANDED on Earth
- [x] Add slow orbital motion
- [ ] 🧪 Test ISS visibility

### 9.3 Voyager Probe
- [x] Create Voyager model:
  - [x] Main body (box)
  - [x] High-gain antenna (circle)
  - [x] Boom arms
- [x] Position beyond Jupiter
- [x] Visible during Jupiter-Saturn cruise
- [ ] 🧪 Test Voyager visibility

### 9.4 Comet
- [x] Create comet:
  - [x] Nucleus (small rock)
  - [x] Coma (glow)
  - [x] Tail (sprite or particles, pointing away from sun)
- [x] Position on random path
- [x] Random visibility (sometimes appears)
- [ ] 🧪 Test comet effect

### 9.5 Additional Easter Eggs (Future)
- [ ] Asteroid with your face
- [ ] Hidden dwarf planets (Pluto, Ceres)
- [ ] Pioneer plaque
- [ ] Space whale (because why not)

---

## Phase 10: Scene Composition

### 10.1 Scene Component
- [x] Create `src/lib/components/solar-system/Scene.svelte`
- [x] Compose all elements:
  - [x] Skybox
  - [x] Starfield
  - [x] Sun (with bloom + lens flare)
  - [x] All planets with atmospheres
  - [x] Moons for each planet
  - [x] Saturn rings
  - [x] Asteroid belt
  - [x] Orbit paths (toggleable)
  - [x] Custom destinations
  - [x] Easter eggs
  - [x] Rocket
  - [x] Camera controller
- [x] Pass device profile to all components
- [x] Handle loading states
- [ ] 🧪 Full scene render test

### 10.2 Lighting Setup
- [x] Sun as primary PointLight (in Sun.svelte)
- [x] Subtle ambient light (very low intensity, 0.03)
- [x] Subtle hemisphere light (0.02 intensity)
- [x] Ensure space feels dark
- [x] Shadows conditionally enabled based on device profile (effectiveShadowsEnabled)
- [ ] 🧪 Test lighting looks realistic

### 10.3 Performance Profiling
- [x] Created FpsCounter UI component for monitoring
- [x] Integrated PerformanceTracker component with PerformanceMonitor
- [x] On-demand rendering via custom render loop when bloom enabled
- [ ] 🧪 Use Chrome DevTools Performance tab
- [ ] 🧪 Monitor frame rate (target 60fps)
- [ ] 🧪 Check draw call count
- [ ] 🧪 Profile memory usage
- [ ] 📝 Document performance findings

---

## Phase 11: UI Integration

### 11.1 Page Structure
- [x] Update `src/routes/(standalone)/+page.svelte`
- [x] Create scrollable container (height: 500vh+)
- [x] Fixed WebGL canvas layer
- [x] Fixed UI overlay layer
- [x] Pass journey state to UI components

### 11.2 Phase-Dependent Content
- [x] Create content components:
  - [x] `AboutSection.svelte` (Earth)
  - [x] `ProjectsSection.svelte` (Mars)
  - [x] `SkillsSection.svelte` (Jupiter)
  - [x] `ContactSection.svelte` (Saturn)
- [x] Show/hide based on journey phase
- [x] Fade transitions between sections

### 11.3 Content Design
- [x] Design each section's layout
- [x] Ensure text is readable over 3D background
- [x] Add subtle backdrop blur or darkening
- [x] Mobile-responsive layouts
- [ ] 🧪 Test readability

### 11.4 Navigation UI
- [x] Add planet indicators (progress dots)
- [x] Show current location label
- [x] Add scroll hint animation (first load)
- [x] Optional: Skip to section buttons
- [ ] 🧪 Test navigation works

### 11.5 Loading Screen
- [x] Create loading screen component
- [x] Show progress for texture loading
- [x] Animated spacecraft or planet icon
- [x] Fade out when ready
- [ ] 🧪 Test loading experience

### 11.6 Custom Destination Popups
- [x] Create popup component for custom destinations
- [x] Show title, description, link
- [x] Position near celestial body (via backdrop)
- [x] Close on click-away
- [ ] 🧪 Test popup interaction

---

## Phase 12: Polish & Optimization

### 12.1 Texture Optimization
- [ ] Compress all textures to WebP (quality 80-85)
- [ ] Create multiple resolutions (1k, 2k, 4k)
- [ ] Implement lazy loading for distant planets
- [ ] Use KTX2 for GPU compression (optional)
- [ ] 🧪 Test load times

### 12.2 Level of Detail (LOD)
- [ ] Reduce geometry detail for distant objects
- [ ] Lower planet segment count when far
- [ ] Hide moons when zoomed out
- [ ] 🧪 Test LOD transitions

### 12.3 Rendering Optimizations
- [ ] Verify on-demand rendering is working
- [ ] Frustum culling (automatic in Three.js)
- [ ] Object pooling for asteroids (if needed)
- [ ] 🧪 Test performance on low-end device

### 12.4 Code Splitting
- [ ] Lazy load 3D components
- [ ] Separate chunks for heavy libraries
- [ ] Preload critical assets
- [ ] 🧪 Test initial bundle size

### 12.5 Accessibility Audit
- [ ] Add skip-to-content link
- [ ] Ensure keyboard navigation
- [ ] Add ARIA labels where needed
- [ ] Test with screen reader
- [ ] Respect `prefers-reduced-motion`
- [ ] Add high contrast mode (optional)
- [ ] 📝 Document accessibility features

### 12.6 Browser Testing
- [ ] 🧪 Chrome (Windows, Mac)
- [ ] 🧪 Firefox
- [ ] 🧪 Safari (Mac, iOS)
- [ ] 🧪 Edge
- [ ] 🧪 Samsung Internet (Android)
- [ ] 🧪 iOS Safari (iPhone, iPad)
- [ ] Document any browser-specific issues

### 12.7 Device Testing
- [ ] 🧪 High-end desktop (RTX GPU)
- [ ] 🧪 Mid-range laptop
- [ ] 🧪 Low-end laptop / Chromebook
- [ ] 🧪 iPhone (recent)
- [ ] 🧪 iPhone (older, e.g., iPhone 8)
- [ ] 🧪 Android flagship
- [ ] 🧪 Android budget phone
- [ ] 🧪 iPad
- [ ] 🧪 Android tablet

---

## Phase 13: Content & Copy

### 13.1 About Section (Earth)
- [x] Write bio / introduction — `src/lib/data/content/about.ts`
- [x] Add profile photo — referenced existing `/images/meanddad_crop.jpg`
- [x] List key highlights — 5 highlights with icons
- [ ] Design layout

### 13.2 Projects Section (Mars)
- [x] Curate project list — `src/lib/data/content/projects.ts`
- [x] Write project descriptions — 5 featured projects
- [x] Add screenshots/thumbnails — placeholder paths defined
- [x] Link to live demos / repos — GitHub/demo links included

### 13.3 Skills Section (Jupiter)
- [x] List technical skills — `src/lib/data/content/skills.ts`
- [x] Add skill icons — icon references for each skill
- [x] Organize by category — 5 categories (Languages, Frontend, Backend, Tools, Design)
- [x] Add experience levels (optional) — proficiency levels included

### 13.4 Contact Section (Saturn)
- [x] Add contact form or email link — `src/lib/data/content/contact.ts`
- [x] Add social links (LinkedIn, GitHub, Twitter) — all configured
- [x] Add resume/CV download link — `/resume.pdf` path
- [x] Design CTA — CTA text and subtext included

### 13.5 Custom Destinations Content
- [ ] Create blog posts (if any)
- [x] Link external profiles — Updated LinkedIn, GitHub, email portals
- [x] Add project deep-dives — Featured project asteroid added

---

## Phase 14: Deployment

### 14.1 Build Configuration
- [ ] Set up production environment variables
- [ ] Configure adapter (static, Vercel, Netlify, etc.)
- [ ] Test production build locally:
  ```bash
  npm run build && npm run preview
  ```
- [ ] 🧪 Verify build works

### 14.2 Performance Budget
- [ ] Initial JS bundle < 300KB (gzipped)
- [ ] Total asset size < 20MB (with lazy loading)
- [ ] First Contentful Paint < 2s
- [ ] Largest Contentful Paint < 4s
- [ ] 🧪 Test with Lighthouse

### 14.3 CDN & Caching
- [ ] Configure asset caching headers
- [ ] Use CDN for textures (optional)
- [ ] Set cache-control for immutable assets
- [ ] 🧪 Test caching works

### 14.4 Deployment
- [ ] Deploy to hosting platform
- [ ] Configure custom domain (if any)
- [ ] Set up SSL
- [ ] 🧪 Test production site

### 14.5 Monitoring
- [ ] Set up error tracking (Sentry, etc.)
- [ ] Set up analytics (Plausible, Fathom, etc.)
- [ ] Set up performance monitoring
- [ ] 📝 Document deployment process

---

## Phase 15: Future Enhancements (Post-MVP)

### 15.1 Visual Enhancements
- [ ] Volumetric nebula clouds
- [ ] Dynamic star brightness based on distance
- [ ] Planet surface detail (bump mapping)
- [ ] Cloud layer animation (Earth)
- [ ] Aurora effects (Earth, Jupiter poles)
- [ ] Ring shadows on Saturn

### 15.2 Interactivity
- [ ] Click on planets to get info popup
- [ ] Hover effects on celestial bodies
- [ ] Mini-map showing current position
- [ ] Time slider to show planet positions at different dates
- [ ] VR mode (WebXR)

### 15.3 Additional Bodies
- [ ] Inner planets (Mercury, Venus)
- [ ] Outer planets (Uranus, Neptune)
- [ ] Dwarf planets (Pluto, Ceres, Eris)
- [ ] Kuiper Belt visualization
- [ ] Oort Cloud hint

### 15.4 Audio
- [ ] Ambient space soundtrack
- [ ] Rocket engine sounds (on launch)
- [ ] UI interaction sounds
- [ ] Mute toggle
- [ ] `prefers-reduced-motion` respect

### 15.5 Social Features
- [ ] Share current position link
- [ ] Embed mode for other sites
- [ ] Screenshot feature

### 15.6 CMS Integration
- [ ] Connect blog to headless CMS
- [ ] Dynamic custom destinations from CMS
- [ ] Project data from API

### 15.7 Internationalization
- [ ] Multi-language support
- [ ] RTL support (if needed)

---

## Documentation

### 📝 Code Documentation
- [ ] JSDoc comments on all public functions
- [ ] Component prop documentation
- [ ] README.md with setup instructions
- [ ] Contributing guidelines (if open source)

### 📝 Architecture Documentation
- [ ] Keep `3dApp-Skeleton.md` updated
- [ ] Document data flow diagrams
- [ ] Document state management
- [ ] Document asset pipeline

### 📝 User Documentation
- [ ] Add "How it works" section
- [ ] Add keyboard shortcuts reference
- [ ] Add accessibility statement

---

## Maintenance

### Regular Tasks
- [ ] Update dependencies quarterly
- [ ] Review and fix console errors
- [ ] Monitor performance metrics
- [ ] Update content as needed
- [ ] Backup source code

### Dependency Updates
- [ ] Check for Threlte updates
- [ ] Check for Three.js updates
- [ ] Check for GSAP updates
- [ ] Check for Svelte/SvelteKit updates
- [ ] Test after major updates

---

## Notes & Decisions Log

> Use this section to document key decisions made during implementation.

| Date | Decision | Rationale |
|------|----------|-----------|
| 2026-01-26 | Use JPL Approximate Positions | No API dependency, works offline, accurate enough |
| 2026-01-26 | Lenis + GSAP for scroll | Both free, best smoothness + features |
| 2026-01-26 | GSAP for animations (not Theatre.js) | Theatre.js has no Svelte support |
| 2026-01-26 | Hybrid scale (log distance + enlarged planets) | Balance between accuracy and aesthetics |
| | | |

---

## Resources & References

### Official Documentation
- [Threlte](https://threlte.xyz)
- [Three.js](https://threejs.org/docs/)
- [Svelte 5](https://svelte.dev)
- [GSAP ScrollTrigger](https://gsap.com/docs/v3/Plugins/ScrollTrigger/)
- [Lenis](https://lenis.darkroom.engineering/)

### Tutorials & Courses
- [Three.js Journey](https://threejs-journey.com/)
- [Bruno Simon's Portfolio](https://bruno-simon.com/)

### Asset Sources
- [NASA SVS](https://svs.gsfc.nasa.gov/)
- [SolarSystemScope Textures](https://www.solarsystemscope.com/textures/)
- [ESA/Hubble](https://esahubble.org/images/)
- [NASA 3D Resources](https://github.com/nasa/NASA-3D-Resources)

### Inspiration
- [Eyes on the Solar System (NASA)](https://eyes.nasa.gov/apps/solar-system/)
- [Solar System Scope](https://www.solarsystemscope.com/)
- [The Solar System](https://www.thesolar.dev/)
