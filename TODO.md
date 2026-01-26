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
- [ ] Create loading manifest for async loading
- [x] 📝 Document all asset sources and licenses (see ASSET_SOURCES.md)

---

## Phase 2: Core Infrastructure

### 2.1 Directory Structure Creation
- [ ] Create folder structure:
  ```
  src/lib/components/solar-system/
  src/lib/utils/
  src/lib/stores/
  src/lib/data/
  ```
- [ ] Create placeholder files for each component

### 2.2 TypeScript Types
- [ ] Create `src/lib/types/solar-system.ts`:
  - [ ] `JourneyPhase` enum
  - [ ] `JourneyStop` interface
  - [ ] `KeplerianElements` interface
  - [ ] `MoonData` interface
  - [ ] `CustomDestination` interface
  - [ ] `DeviceProfile` interface
  - [ ] `DestinationType` type

### 2.3 Device Profile Utility
- [ ] Create `src/lib/utils/device-profile.ts`
- [ ] Implement WebGL renderer detection
- [ ] Implement mobile/tablet detection
- [ ] Implement GPU tier detection (low/medium/high)
- [ ] Define quality presets:
  - [ ] Star count per tier
  - [ ] Texture resolution per tier
  - [ ] Effects enabled per tier
- [ ] 🧪 Test on multiple devices/browsers

### 2.4 Journey State Store
- [ ] Create `src/lib/stores/journey.svelte.ts`
- [ ] Implement Svelte 5 runes:
  - [ ] `scrollProgress` ($state)
  - [ ] `phase` ($derived from scrollProgress)
  - [ ] `currentStop` ($derived from scrollProgress)
  - [ ] `rocketHeat` ($derived from phase)
  - [ ] `zoomLevel` ($derived from phase + progress)
  - [ ] `simulationTime` ($state)
- [ ] Implement phase calculation logic
- [ ] Implement multi-stop phase detection
- [ ] 🧪 Unit test phase transitions

### 2.5 Canvas Wrapper
- [ ] Create `src/lib/components/solar-system/Canvas.svelte`
- [ ] Configure Threlte Canvas:
  - [ ] `logarithmicDepthBuffer: true`
  - [ ] Dynamic `antialias` based on device profile
  - [ ] Dynamic `powerPreference` based on device tier
- [ ] Add loading state UI
- [ ] Handle WebGL context loss gracefully
- [ ] 🧪 Test canvas renders

---

## Phase 3: Data Layer

### 3.1 Planetary Data
- [ ] Create `src/lib/data/planets.ts`
- [ ] Embed JPL Keplerian elements for:
  - [ ] Mercury (for completeness)
  - [ ] Venus
  - [ ] Earth
  - [ ] Mars
  - [ ] Jupiter
  - [ ] Saturn
  - [ ] (Optional: Uranus, Neptune)
- [ ] Include rate-of-change values per century
- [ ] Include physical data (radius, color hints)
- [ ] 📝 Document data source (NASA JPL)

### 3.2 Orbital Mechanics
- [ ] Create `src/lib/utils/orbital-mechanics.ts`
- [ ] Implement Julian Date converter:
  - [ ] `dateToJulian(date: Date): number`
- [ ] Implement Kepler equation solver:
  - [ ] Newton-Raphson iteration (3-5 iterations)
  - [ ] `solveKepler(M: number, e: number): number`
- [ ] Implement position calculator:
  - [ ] `getPlanetPosition(planet: string, julianDate: number): Vector3`
  - [ ] Apply all rotations (i, Ω, ω)
- [ ] Implement scale functions:
  - [ ] `scaleDistance(au: number): number` (logarithmic)
  - [ ] `scalePlanetRadius(km: number): number` (artistic)
- [ ] 🧪 Unit test against known positions
- [ ] 🧪 Compare output to online ephemeris

### 3.3 Moon Data
- [ ] Create `src/lib/data/moons.ts`
- [ ] Define moon data for each planet:
  - [ ] Earth: Luna
  - [ ] Mars: Phobos, Deimos
  - [ ] Jupiter: Io, Europa, Ganymede
  - [ ] Saturn: Titan, Enceladus, Mimas
- [ ] Include orbital parameters (radius, period)
- [ ] Implement `getMoonsForPlanet(planet: string): MoonData[]`

### 3.4 Journey Route Configuration
- [ ] Create `src/lib/data/journey-route.ts`
- [ ] Define journey stops:
  ```ts
  const JOURNEY_ROUTE: JourneyStop[] = [
    { planet: 'earth', section: 'about', scrollStart: 0, scrollEnd: 0.25 },
    { planet: 'mars', section: 'projects', scrollStart: 0.25, scrollEnd: 0.5 },
    { planet: 'jupiter', section: 'skills', scrollStart: 0.5, scrollEnd: 0.75 },
    { planet: 'saturn', section: 'contact', scrollStart: 0.75, scrollEnd: 1.0 },
  ];
  ```
- [ ] Implement helper functions:
  - [ ] `getStopAtProgress(progress: number): JourneyStop`
  - [ ] `getPhaseWithinStop(progress: number, stop: JourneyStop): JourneyPhase`

### 3.5 Custom Destinations Schema
- [ ] Create `src/lib/data/custom-destinations.ts`
- [ ] Define types for destination types (planet, moon, station, asteroid, portal)
- [ ] Create example custom destinations:
  - [ ] Blog station orbiting Earth
  - [ ] Project asteroid in belt
  - [ ] LinkedIn portal
  - [ ] GitHub portal
- [ ] Implement position calculators for each mode (fixed, orbital, orbits-parent)

### 3.6 Spline Path Generator
- [ ] Create `src/lib/utils/spline-path.ts`
- [ ] Implement `createMultiStopPath(stops: JourneyStop[], simulationDate: number)`
- [ ] Add arc waypoints between stops (above orbital plane)
- [ ] Implement `getRocketTransform(curve, progress)`:
  - [ ] Position from curve
  - [ ] LookAt from tangent
  - [ ] Bank angle (optional)
- [ ] 🧪 Visualize path in debug mode

---

## Phase 4: Scroll Engine

### 4.1 Lenis Setup
- [ ] Create `src/lib/utils/scroll-engine.ts`
- [ ] Initialize Lenis with options:
  - [ ] `lerp: 0.1`
  - [ ] `smoothWheel: true`
  - [ ] `smoothTouch: true`
  - [ ] `touchMultiplier: 2`
- [ ] Sync with GSAP ticker
- [ ] Implement cleanup/destroy function

### 4.2 GSAP ScrollTrigger Integration
- [ ] Register ScrollTrigger plugin
- [ ] Create ScrollTrigger for journey container:
  - [ ] `trigger: '#journey-container'`
  - [ ] `start: 'top top'`
  - [ ] `end: 'bottom bottom'`
  - [ ] `scrub: 1.5` (smooth catch-up)
- [ ] Bind `onUpdate` to journey state
- [ ] 🧪 Test scroll → progress mapping

### 4.3 Multi-Stop Snap Points (Optional Enhancement)
- [ ] Configure snap points at each planet landing
- [ ] Add "sticky" behavior when landing
- [ ] Allow scroll to break away after threshold

### 4.4 Accessibility
- [ ] Detect `prefers-reduced-motion`
- [ ] Implement reduced motion fallback:
  - [ ] Disable Lenis smoothing
  - [ ] Skip heat-up animation
  - [ ] Reduce particle effects
- [ ] Add keyboard navigation (arrow keys)
- [ ] 🧪 Test with screen reader

### 4.5 Mobile Touch Handling
- [ ] Test touch scroll on iOS Safari
- [ ] Test touch scroll on Android Chrome
- [ ] Adjust touch sensitivity if needed
- [ ] Handle edge cases (pull-to-refresh, overscroll)

---

## Phase 5: Space Environment

### 5.1 Skybox Component
- [ ] Create `src/lib/components/solar-system/Skybox.svelte`
- [ ] Load Milky Way texture with `useTexture`
- [ ] Create large sphere with `BackSide` material
- [ ] Set `depthWrite: false` to always render behind
- [ ] Handle texture loading state
- [ ] 🧪 Verify skybox renders correctly

### 5.2 Starfield Component
- [ ] Create `src/lib/components/solar-system/Starfield.svelte`
- [ ] Use `THREE.Points` with BufferGeometry (not InstancedMesh)
- [ ] Generate random star positions in sphere
- [ ] Add star variation:
  - [ ] Random sizes (0.5 - 2.0)
  - [ ] Random colors (white, blue-white, yellow, orange)
- [ ] Implement twinkle effect:
  - [ ] Animate opacity with noise function
  - [ ] Use `useTask` for animation loop
- [ ] Scale star count based on device profile
- [ ] 🧪 Test performance with 50K stars

### 5.3 Sun Component
- [ ] Create `src/lib/components/solar-system/Sun.svelte`
- [ ] Create emissive sphere at origin
- [ ] Add glow sprite (billboard)
- [ ] Add PointLight for scene illumination
- [ ] Position at (0, 0, 0) — center of solar system
- [ ] 🧪 Verify sun illuminates planets

### 5.4 Post-Processing: Bloom
- [ ] Create bloom effect in Scene.svelte
- [ ] Set up EffectComposer:
  - [ ] RenderPass
  - [ ] UnrealBloomPass (strength: 0.5, radius: 0.4, threshold: 0.85)
- [ ] Use `useRender` with `autoRender: false`
- [ ] Handle resize events (update composer size)
- [ ] Toggle bloom based on device profile
- [ ] 🧪 Test bloom effect on sun

### 5.5 Lens Flare
- [ ] Create `src/lib/utils/lens-flare.ts`
- [ ] Implement `createSunLensflare()` function
- [ ] Add multiple LensflareElements (main + secondary)
- [ ] Attach to Sun component
- [ ] Make lens flare conditional on camera angle
- [ ] Toggle based on device profile
- [ ] 🧪 Test lens flare visibility

---

## Phase 6: Celestial Bodies

### 6.1 Planet Component
- [ ] Create `src/lib/components/solar-system/Planet.svelte`
- [ ] Props: planet ID, position, radius, textures
- [ ] Load textures based on device profile resolution
- [ ] Create sphere with MeshStandardMaterial:
  - [ ] Color map
  - [ ] Normal map (if high-end)
  - [ ] Specular map (if applicable)
- [ ] Add self-rotation animation (slow)
- [ ] Handle click/hover for interaction (optional)
- [ ] 🧪 Test each planet renders correctly

### 6.2 Atmosphere Component
- [ ] Create `src/lib/components/solar-system/Atmosphere.svelte`
- [ ] Create slightly larger sphere around planet
- [ ] Implement Fresnel glow shader (edge glow)
- [ ] Make atmosphere color planet-specific:
  - [ ] Earth: blue
  - [ ] Mars: red-orange haze
  - [ ] Jupiter: brown bands
  - [ ] Titan: orange
- [ ] Toggle based on device profile
- [ ] 🧪 Test atmosphere effect

### 6.3 Moon Component
- [ ] Create `src/lib/components/solar-system/Moon.svelte`
- [ ] Props: moon data, parent position, simulation time
- [ ] Calculate orbital position (circular approximation)
- [ ] Render textured sphere
- [ ] Scale appropriately relative to parent
- [ ] 🧪 Test moons orbit parents

### 6.4 Saturn Rings Component
- [ ] Create `src/lib/components/solar-system/SaturnRings.svelte`
- [ ] Use RingGeometry with inner/outer radius
- [ ] Load ring color + alpha textures
- [ ] Set `DoubleSide` rendering
- [ ] Set `transparent: true`
- [ ] Rotate to match Saturn's axial tilt
- [ ] 🧪 Test rings render correctly

### 6.5 Asteroid Belt Component
- [ ] Create `src/lib/components/solar-system/AsteroidBelt.svelte`
- [ ] Use InstancedMesh for performance (3000+ asteroids)
- [ ] Generate random positions between Mars-Jupiter (2.1-3.3 AU)
- [ ] Add random rotations and scales
- [ ] Implement slow belt rotation
- [ ] Scale count based on device profile
- [ ] 🧪 Test performance with 5000 asteroids

### 6.6 Orbit Path Component (Visual Lines)
- [ ] Create `src/lib/components/solar-system/OrbitPath.svelte`
- [ ] Generate ellipse points from Keplerian elements
- [ ] Use `LineLoop` or `Line` geometry
- [ ] Subtle dashed line style
- [ ] Toggle visibility option
- [ ] 🧪 Test orbit lines are accurate

### 6.7 Custom Destination Component
- [ ] Create `src/lib/components/solar-system/CustomDestination.svelte`
- [ ] Render based on destination type:
  - [ ] Portal: Torus with glow + PointLight
  - [ ] Station: Cylinder + solar panel boxes
  - [ ] Asteroid: Low-poly rock sphere
  - [ ] Planet/Moon: Standard sphere
- [ ] Calculate position based on positioning mode
- [ ] Add content tooltip/popup on interaction
- [ ] 🧪 Test each destination type

---

## Phase 7: Camera & Navigation

### 7.1 Camera Controller Component
- [ ] Create `src/lib/components/solar-system/CameraController.svelte`
- [ ] Bind camera position to spline path via progress
- [ ] Implement phase-based behavior:
  - [ ] LANDED: Close-up, slow orbit around planet
  - [ ] HEATING: Slight shake effect
  - [ ] LIFTOFF: Zoom out dramatically
  - [ ] CRUISE: Wide view, follow rocket
  - [ ] APPROACH: Zoom in to destination
  - [ ] LANDING: Close-up destination
- [ ] Use `camera.lookAt()` with smooth interpolation
- [ ] Use `useTask` for frame-by-frame updates
- [ ] 🧪 Test camera follows rocket smoothly

### 7.2 Theatrical Zoom Curves
- [ ] Define easing functions for zoom:
  - [ ] Slow start (ease-in-out-cubic)
  - [ ] Dramatic pullback on liftoff
  - [ ] Smooth approach on landing
- [ ] Implement zoom level calculator per phase
- [ ] Test zoom feels "cinematic"

### 7.3 Camera Shake (Heating Phase)
- [ ] Add subtle camera shake during HEATING phase
- [ ] Use Perlin noise or simplex noise
- [ ] Intensity ramps up with heat
- [ ] Stops at liftoff
- [ ] 🧪 Test shake feels natural

---

## Phase 8: Rocket & Effects

### 8.1 Rocket Component
- [ ] Create `src/lib/components/solar-system/Rocket.svelte`
- [ ] Design rocket geometry:
  - [ ] Cone for nose
  - [ ] Cylinder for body
  - [ ] Fins (optional)
- [ ] Position on spline path via progress
- [ ] Orient to face travel direction (tangent)
- [ ] 🧪 Test rocket follows path

### 8.2 Heat Effect
- [ ] Calculate heat intensity from phase (HEATING: 0→1)
- [ ] Apply emissive material to rocket body
- [ ] Change emissive color (cool → hot):
  - [ ] Silver → Orange → Red → White
- [ ] Add glow PointLight under rocket
- [ ] 🧪 Test heat effect ramps up visually

### 8.3 Engine Glow / Exhaust
- [ ] Add particle system for engine exhaust (optional)
- [ ] Alternative: Sprite-based flame
- [ ] Intensity tied to phase:
  - [ ] Off during LANDED
  - [ ] Flickering during HEATING
  - [ ] Full during LIFTOFF/CRUISE
  - [ ] Reducing during APPROACH/LANDING
- [ ] 🧪 Test exhaust effect

### 8.4 Launch/Landing Animations
- [ ] Animate rocket during liftoff:
  - [ ] Ascend from planet surface
  - [ ] Tilt toward travel direction
- [ ] Animate during landing:
  - [ ] Level out
  - [ ] Descend to surface
  - [ ] Engine cutoff
- [ ] Use GSAP timelines or Svelte transitions

---

## Phase 9: Easter Eggs

### 9.1 Easter Eggs Component
- [ ] Create `src/lib/components/solar-system/EasterEggs.svelte`
- [ ] Container for all easter eggs
- [ ] Visibility based on journey progress

### 9.2 ISS Near Earth
- [ ] Create ISS model (simplified boxes):
  - [ ] Main truss
  - [ ] Solar panel arrays
  - [ ] Modules
- [ ] Position in low Earth orbit
- [ ] Visible only when LANDED on Earth
- [ ] Add slow orbital motion
- [ ] 🧪 Test ISS visibility

### 9.3 Voyager Probe
- [ ] Create Voyager model:
  - [ ] Main body (box)
  - [ ] High-gain antenna (circle)
  - [ ] Boom arms
- [ ] Position beyond Jupiter
- [ ] Visible during Jupiter-Saturn cruise
- [ ] 🧪 Test Voyager visibility

### 9.4 Comet
- [ ] Create comet:
  - [ ] Nucleus (small rock)
  - [ ] Coma (glow)
  - [ ] Tail (sprite or particles, pointing away from sun)
- [ ] Position on random path
- [ ] Random visibility (sometimes appears)
- [ ] 🧪 Test comet effect

### 9.5 Additional Easter Eggs (Future)
- [ ] Asteroid with your face
- [ ] Hidden dwarf planets (Pluto, Ceres)
- [ ] Pioneer plaque
- [ ] Space whale (because why not)

---

## Phase 10: Scene Composition

### 10.1 Scene Component
- [ ] Create `src/lib/components/solar-system/Scene.svelte`
- [ ] Compose all elements:
  - [ ] Skybox
  - [ ] Starfield
  - [ ] Sun (with bloom + lens flare)
  - [ ] All planets with atmospheres
  - [ ] Moons for each planet
  - [ ] Saturn rings
  - [ ] Asteroid belt
  - [ ] Orbit paths (toggleable)
  - [ ] Custom destinations
  - [ ] Easter eggs
  - [ ] Rocket
  - [ ] Camera controller
- [ ] Pass device profile to all components
- [ ] Handle loading states
- [ ] 🧪 Full scene render test

### 10.2 Lighting Setup
- [ ] Sun as primary PointLight
- [ ] Subtle ambient light (very low intensity)
- [ ] Ensure space feels dark
- [ ] Planets cast shadows (optional, high-end only)
- [ ] 🧪 Test lighting looks realistic

### 10.3 Performance Profiling
- [ ] Use Chrome DevTools Performance tab
- [ ] Monitor frame rate (target 60fps)
- [ ] Check draw call count
- [ ] Profile memory usage
- [ ] Identify bottlenecks
- [ ] 📝 Document performance findings

---

## Phase 11: UI Integration

### 11.1 Page Structure
- [ ] Update `src/routes/+page.svelte`
- [ ] Create scrollable container (height: 500vh+)
- [ ] Fixed WebGL canvas layer
- [ ] Fixed UI overlay layer
- [ ] Pass journey state to UI components

### 11.2 Phase-Dependent Content
- [ ] Create content components:
  - [ ] `AboutSection.svelte` (Earth)
  - [ ] `ProjectsSection.svelte` (Mars)
  - [ ] `SkillsSection.svelte` (Jupiter)
  - [ ] `ContactSection.svelte` (Saturn)
- [ ] Show/hide based on journey phase
- [ ] Fade transitions between sections

### 11.3 Content Design
- [ ] Design each section's layout
- [ ] Ensure text is readable over 3D background
- [ ] Add subtle backdrop blur or darkening
- [ ] Mobile-responsive layouts
- [ ] 🧪 Test readability

### 11.4 Navigation UI
- [ ] Add planet indicators (progress dots)
- [ ] Show current location label
- [ ] Add scroll hint animation (first load)
- [ ] Optional: Skip to section buttons
- [ ] 🧪 Test navigation works

### 11.5 Loading Screen
- [ ] Create loading screen component
- [ ] Show progress for texture loading
- [ ] Animated spacecraft or planet icon
- [ ] Fade out when ready
- [ ] 🧪 Test loading experience

### 11.6 Custom Destination Popups
- [ ] Create popup component for custom destinations
- [ ] Show title, description, link
- [ ] Position near celestial body
- [ ] Close on click-away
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
- [ ] Write bio / introduction
- [ ] Add profile photo
- [ ] List key highlights
- [ ] Design layout

### 13.2 Projects Section (Mars)
- [ ] Curate project list
- [ ] Write project descriptions
- [ ] Add screenshots/thumbnails
- [ ] Link to live demos / repos

### 13.3 Skills Section (Jupiter)
- [ ] List technical skills
- [ ] Add skill icons
- [ ] Organize by category
- [ ] Add experience levels (optional)

### 13.4 Contact Section (Saturn)
- [ ] Add contact form or email link
- [ ] Add social links (LinkedIn, GitHub, Twitter)
- [ ] Add resume/CV download link
- [ ] Design CTA

### 13.5 Custom Destinations Content
- [ ] Create blog posts (if any)
- [ ] Link external profiles
- [ ] Add project deep-dives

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
