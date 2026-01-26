# 3D Solar System Scrollytelling — Architecture Skeleton

## Overview

A scroll-driven 3D solar system web app where the user's scroll position deterministically controls a rocket's journey from Earth to another celestial body. Uses theatrical zoom animations for departure/arrival with a "heat up" delay mechanic.

---

## Tech Stack

| Layer | Technology | Version |
|-------|------------|---------|
| Framework | SvelteKit + Svelte 5 | ^5.0.0 |
| 3D Engine | Threlte 8 + Three.js | @threlte/core ^8.3.1, three ^0.170.0 |
| Scroll | Lenis + GSAP ScrollTrigger | lenis ^1.x, gsap ^3.x |
| Animation | GSAP Timelines (code-defined) | gsap ^3.x |
| Data | JPL Approximate Positions (embedded constants) | N/A |

---

## Directory Structure

```
src/
├── lib/
│   ├── components/
│   │   └── solar-system/
│   │       ├── Canvas.svelte          # Threlte <Canvas> wrapper
│   │       ├── Scene.svelte           # Main scene composition
│   │       ├── Planet.svelte          # Reusable planet component
│   │       ├── Rocket.svelte          # Rocket mesh + heat effect
│   │       ├── Starfield.svelte       # InstancedMesh stars
│   │       ├── OrbitPath.svelte       # Visual orbit lines
│   │       └── CameraController.svelte # Scroll-bound camera
│   ├── utils/
│   │   ├── orbital-mechanics.ts       # Kepler math (JPL data)
│   │   ├── scroll-engine.ts           # Lenis + GSAP setup
│   │   └── spline-path.ts             # CatmullRomCurve3 trajectory
│   ├── stores/
│   │   └── journey.svelte.ts          # Svelte 5 runes state
│   └── data/
│       └── planets.ts                 # Keplerian elements (embedded)
└── routes/
    └── +page.svelte                   # Entry point
```

---

## Core Data Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                         SCROLL INPUT                                │
│  window.scrollY → Lenis (smooths) → GSAP ScrollTrigger (scrub)     │
└─────────────────────────────────┬───────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      JOURNEY STATE (Svelte 5 Runes)                 │
│  $state: scrollProgress (0→1), phase, rocketHeat, zoomLevel        │
└─────────────────────────────────┬───────────────────────────────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
┌───────────────────────────────┐   ┌───────────────────────────────┐
│     ORBITAL MECHANICS         │   │      SPLINE TRAJECTORY        │
│  $derived: planetPositions    │   │  $derived: rocketPosition     │
│  (Kepler math from scroll)    │   │  (CatmullRom from progress)   │
└───────────────────┬───────────┘   └───────────────┬───────────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       THRELTE RENDER (useTask)                      │
│  Camera position/zoom → Rocket position → Planet positions         │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Journey Phases

The scroll range (0→1) maps to distinct phases:

| Phase | Progress Range | Camera Behavior | Rocket State |
|-------|---------------|-----------------|--------------|
| **LANDED_ORIGIN** | 0.00 – 0.05 | Close-up Earth | Stationary |
| **HEATING** | 0.05 – 0.15 | Slight shake | Heat VFX ramps up |
| **LIFTOFF** | 0.15 – 0.25 | Theatrical zoomout | Ascending |
| **CRUISE** | 0.25 – 0.75 | Wide system view | Following spline |
| **APPROACH** | 0.75 – 0.90 | Zoom in to destination | Descending |
| **LANDING** | 0.90 – 0.95 | Close-up destination | Final approach |
| **LANDED_DEST** | 0.95 – 1.00 | Locked on destination | Stationary |

---

## Key Components

### 1. `journey.svelte.ts` — State Management

```typescript
// Svelte 5 runes-based state
export const journey = (() => {
  let scrollProgress = $state(0);        // 0 to 1
  let phase = $derived(calculatePhase(scrollProgress));
  let rocketHeat = $derived(calculateHeat(scrollProgress));
  let zoomLevel = $derived(calculateZoom(scrollProgress, phase));
  
  return {
    get scrollProgress() { return scrollProgress; },
    set scrollProgress(v) { scrollProgress = v; },
    get phase() { return phase; },
    get rocketHeat() { return rocketHeat; },
    get zoomLevel() { return zoomLevel; }
  };
})();
```

### 2. `orbital-mechanics.ts` — Kepler Solver

```typescript
// JPL Approximate Positions (embedded, no API)
// Accuracy: <0.1° for inner planets, valid 1800-2050

interface KeplerianElements {
  a: number;   // Semi-major axis (AU)
  e: number;   // Eccentricity
  i: number;   // Inclination (deg)
  L: number;   // Mean longitude (deg)
  wBar: number; // Longitude of perihelion (deg)
  omega: number; // Longitude of ascending node (deg)
  // Rates per century
  aRate: number;
  eRate: number;
  iRate: number;
  LRate: number;
  wBarRate: number;
  omegaRate: number;
}

const PLANETS: Record<string, KeplerianElements> = {
  earth: { a: 1.00000261, e: 0.01671123, /* ... */ },
  mars:  { a: 1.52371034, e: 0.09339410, /* ... */ },
  // ... other planets
};

export function getPlanetPosition(
  planet: string, 
  julianDate: number
): { x: number; y: number; z: number } {
  // 1. Compute current elements at julianDate
  // 2. Calculate Mean Anomaly M
  // 3. Solve Kepler's equation: M = E - e*sin(E) (Newton-Raphson)
  // 4. Compute True Anomaly ν
  // 5. Compute heliocentric distance r
  // 6. Rotate to 3D Cartesian (apply i, Ω, ω)
  // 7. Apply logarithmic scale for visualization
}
```

### 3. `scroll-engine.ts` — Lenis + GSAP Integration

```typescript
import Lenis from 'lenis';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(ScrollTrigger);

export function initScrollEngine(
  onProgress: (progress: number) => void
) {
  // Lenis for smooth scroll normalization
  const lenis = new Lenis({
    lerp: 0.1,           // Smoothing factor
    smoothWheel: true,
  });

  // Sync Lenis with GSAP ticker
  gsap.ticker.add((time) => {
    lenis.raf(time * 1000);
  });
  gsap.ticker.lagSmoothing(0);

  // GSAP ScrollTrigger for progress mapping
  ScrollTrigger.create({
    trigger: '#journey-container',
    start: 'top top',
    end: 'bottom bottom',
    scrub: 1.5,          // 1.5 second smooth catch-up
    onUpdate: (self) => {
      onProgress(self.progress);
    }
  });

  return lenis;
}
```

### 4. `spline-path.ts` — Rocket Trajectory

```typescript
import { CatmullRomCurve3, Vector3 } from 'three';

export function createJourneyPath(
  earthPos: Vector3,
  destPos: Vector3
): CatmullRomCurve3 {
  // Create arc through space (not straight line)
  const midpoint = earthPos.clone().lerp(destPos, 0.5);
  midpoint.y += 50; // Arc above orbital plane
  
  // Additional control points for smooth curve
  const liftoffPoint = earthPos.clone();
  liftoffPoint.y += 10; // Initial ascent
  
  const approachPoint = destPos.clone();
  approachPoint.y += 10; // Descent approach
  
  return new CatmullRomCurve3([
    earthPos,
    liftoffPoint,
    midpoint,
    approachPoint,
    destPos
  ]);
}

export function getRocketTransform(
  curve: CatmullRomCurve3,
  progress: number
): { position: Vector3; lookAt: Vector3 } {
  const position = curve.getPointAt(progress);
  const tangent = curve.getTangentAt(progress);
  const lookAt = position.clone().add(tangent);
  return { position, lookAt };
}
```

### 5. `CameraController.svelte` — Scroll-Bound Camera

```svelte
<script lang="ts">
  import { T, useTask } from '@threlte/core';
  import { journey } from '$lib/stores/journey.svelte';
  import { PerspectiveCamera } from 'three';
  
  let camera = $state.raw<PerspectiveCamera>();
  
  // Camera position derived from phase and zoom
  let cameraState = $derived(calculateCameraState(
    journey.phase,
    journey.zoomLevel,
    journey.scrollProgress
  ));
  
  useTask(() => {
    if (!camera) return;
    camera.position.lerp(cameraState.position, 0.1);
    camera.lookAt(cameraState.lookAt);
  });
</script>

<T.PerspectiveCamera
  bind:ref={camera}
  makeDefault
  fov={50}
  near={0.1}
  far={10000}
/>
```

### 6. `Rocket.svelte` — Heat Effect

```svelte
<script lang="ts">
  import { T } from '@threlte/core';
  import { journey } from '$lib/stores/journey.svelte';
  
  // Heat glow intensity based on phase
  let heatIntensity = $derived(
    journey.phase === 'HEATING' 
      ? (journey.scrollProgress - 0.05) / 0.10  // 0→1 during heating
      : journey.phase === 'LIFTOFF' ? 1.0 
      : 0
  );
  
  let emissiveColor = $derived(
    `rgb(${255}, ${100 + 155 * (1 - heatIntensity)}, ${50})`
  );
</script>

<T.Group position={rocketPosition}>
  <!-- Rocket body -->
  <T.Mesh>
    <T.ConeGeometry args={[0.5, 2, 8]} />
    <T.MeshStandardMaterial 
      color="#silver" 
      emissive={emissiveColor}
      emissiveIntensity={heatIntensity}
    />
  </T.Mesh>
  
  <!-- Engine glow (visible during heat/liftoff) -->
  {#if heatIntensity > 0}
    <T.PointLight 
      position={[0, -1.5, 0]}
      color="#ff4400"
      intensity={heatIntensity * 5}
    />
  {/if}
</T.Group>
```

---

## Scale Strategy (Hybrid)

| Object | Real Scale | Visual Scale | Technique |
|--------|-----------|--------------|-----------|
| **Distances** | 1 AU = 150M km | Logarithmic | `log10(AU + 1) * scaleFactor` |
| **Planet Sizes** | Earth = 12,742 km | Artistic 1000x | `radius * 1000` |
| **Rocket** | ~50m | Visible | Fixed size, doesn't scale |

```typescript
// Scale functions
const DISTANCE_SCALE = 50;  // Adjust for viewport

export function scaleDistance(au: number): number {
  return Math.log10(au + 1) * DISTANCE_SCALE;
}

export function scalePlanetRadius(kmRadius: number): number {
  // Artistic scale: make planets visible
  return (kmRadius / 6371) * 2; // Earth = 2 units
}
```

---

## Rendering Optimizations

### 1. Logarithmic Depth Buffer
Required for extreme scale differences (cockpit cm vs planets km).

```svelte
<Canvas rendererParameters={{ logarithmicDepthBuffer: true }}>
```

### 2. On-Demand Rendering
Threlte 8 default — only re-renders when state changes.

### 3. Instanced Starfield
Single draw call for thousands of stars.

```svelte
<T.InstancedMesh args={[undefined, undefined, 5000]}>
  <T.SphereGeometry args={[0.1, 4, 4]} />
  <T.MeshBasicMaterial color="white" />
</T.InstancedMesh>
```

---

## HTML Structure

```html
<!-- Scrollable container (creates scroll length) -->
<div id="journey-container" style="height: 500vh;">
  
  <!-- Fixed WebGL canvas -->
  <div class="fixed inset-0">
    <Canvas>
      <Scene />
    </Canvas>
  </div>
  
  <!-- Fixed UI overlay -->
  <div class="fixed inset-0 pointer-events-none">
    <!-- Phase-dependent content -->
    {#if journey.phase === 'LANDED_ORIGIN'}
      <AboutMeSection />
    {:else if journey.phase === 'LANDED_DEST'}
      <ProjectsSection />
    {/if}
  </div>
  
</div>
```

---

## Dependencies

```json
{
  "dependencies": {
    "@threlte/core": "^8.3.1",
    "@threlte/extras": "^9.7.1",
    "three": "^0.170.0",
    "gsap": "^3.12.0",
    "lenis": "^1.1.0",
    "postprocessing": "^6.35.0"
  }
}
```

---

## Implementation Order

### Phase 1: Foundation
- [ ] Install dependencies
- [ ] Create `Canvas.svelte` with logarithmic depth buffer
- [ ] Create `journey.svelte.ts` state store
- [ ] Set up `device-profile.ts` for responsive scaling

### Phase 2: Data Layer
- [ ] Implement `orbital-mechanics.ts` (Kepler solver)
- [ ] Embed planetary data in `planets.ts`
- [ ] Create `moons.ts` with moon data
- [ ] Create `custom-destinations.ts` schema
- [ ] Create `spline-path.ts` trajectory

### Phase 3: Scroll Engine
- [ ] Set up Lenis smooth scroll
- [ ] Integrate GSAP ScrollTrigger
- [ ] Bind scroll progress to journey state
- [ ] Configure multi-stop phase detection

### Phase 4: Space Environment
- [ ] `Skybox.svelte` (NASA Milky Way)
- [ ] `Starfield.svelte` (instanced, 50K points with twinkle)
- [ ] `Sun.svelte` (emissive mesh + point light)
- [ ] Post-processing: UnrealBloomPass
- [ ] `lens-flare.ts` utility + integration

### Phase 5: Celestial Bodies
- [ ] `Planet.svelte` with textures + atmosphere
- [ ] `Moon.svelte` component
- [ ] `SaturnRings.svelte`
- [ ] `AsteroidBelt.svelte` (instanced, Mars-Jupiter)
- [ ] `CustomDestination.svelte` (portal, station, asteroid types)

### Phase 6: Camera & Navigation
- [ ] `CameraController.svelte` (scroll-bound)
- [ ] Theatrical zoom curves (departure/arrival)
- [ ] Multi-stop spline path

### Phase 7: Rocket & Effects
- [ ] `Rocket.svelte` with heat effect
- [ ] Engine glow particles
- [ ] Launch/landing animations

### Phase 8: Easter Eggs
- [ ] `EasterEggs.svelte`
- [ ] ISS near Earth
- [ ] Voyager in outer system
- [ ] Comet with tail

### Phase 9: UI Integration
- [ ] Phase-dependent HTML overlays
- [ ] Content sections per destination
- [ ] Transitions between phases
- [ ] Custom destination content popups

### Phase 10: Polish & Optimization
- [ ] LOD for distant objects
- [ ] Texture resolution switching per device
- [ ] Reduced motion accessibility
- [ ] Performance profiling

---

## Architectural Decisions (Confirmed)

| Question | Decision |
|----------|----------|
| **Celestial bodies** | Real planets + custom fictional destinations |
| **Journey type** | Multi-stop (Earth → Mars → Jupiter → Saturn + custom) |
| **Browser support** | All modern browsers (Chrome, Firefox, Safari, Edge) |
| **Device support** | Responsive — scales to device specs |
| **Skybox** | Realistic Milky Way (NASA star maps) |
| **Asteroid belt** | Yes, between Mars → Jupiter |
| **Moons** | 2-3 per planet + allow custom destinations |
| **Sun** | Bloom + lens flare (most cinematic) |
| **Saturn rings** | Yes |
| **Easter eggs** | Comet, Voyager probe, ISS near Earth |

---

## Multi-Stop Journey Architecture

### Route Definition

```typescript
// Each stop represents a page/section of the portfolio
interface JourneyStop {
  planet: 'earth' | 'mars' | 'jupiter' | 'saturn' | 'moon';
  section: string;        // 'about' | 'projects' | 'skills' | 'contact'
  scrollStart: number;    // 0-1 progress where this stop begins
  scrollEnd: number;      // 0-1 progress where this stop ends
}

const JOURNEY_ROUTE: JourneyStop[] = [
  { planet: 'earth',   section: 'about',    scrollStart: 0.00, scrollEnd: 0.25 },
  { planet: 'mars',    section: 'projects', scrollStart: 0.25, scrollEnd: 0.50 },
  { planet: 'jupiter', section: 'skills',   scrollStart: 0.50, scrollEnd: 0.75 },
  { planet: 'saturn',  section: 'contact',  scrollStart: 0.75, scrollEnd: 1.00 },
];
```

### Per-Stop Phases

Each stop has its own micro-phases within its scroll range:

```
[scrollStart]──────────────────────────────────[scrollEnd]
     │                                              │
     ├─ 0-10%  LANDED (content visible)             │
     ├─ 10-20% HEATING (pre-launch)                 │
     ├─ 20-30% LIFTOFF (zoom out)                   │
     ├─ 30-70% CRUISE (travel to next)              │
     ├─ 70-90% APPROACH (zoom in)                   │
     └─ 90-100% LANDING → next stop's LANDED        │
```

### Spline Path (Multi-Segment)

```typescript
function createMultiStopPath(stops: JourneyStop[]): CatmullRomCurve3 {
  const waypoints: Vector3[] = [];
  
  for (const stop of stops) {
    const pos = getPlanetPosition(stop.planet, simulationDate);
    waypoints.push(pos);
    
    // Add arc point between stops (except last)
    if (stop !== stops.at(-1)) {
      const nextPos = getPlanetPosition(stops[stops.indexOf(stop) + 1].planet, simulationDate);
      const mid = pos.clone().lerp(nextPos, 0.5);
      mid.y += 30; // Arc above orbital plane
      waypoints.push(mid);
    }
  }
  
  return new CatmullRomCurve3(waypoints);
}
```

---

## Responsive Performance Scaling

### Device Detection

```typescript
interface DeviceProfile {
  tier: 'low' | 'medium' | 'high';
  starCount: number;
  textureResolution: '1k' | '2k' | '4k';
  shadowsEnabled: boolean;
  atmosphereEnabled: boolean;
  antialiasing: boolean;
}

function detectDeviceProfile(): DeviceProfile {
  const gl = document.createElement('canvas').getContext('webgl');
  const debugInfo = gl?.getExtension('WEBGL_debug_renderer_info');
  const renderer = gl?.getParameter(debugInfo?.UNMASKED_RENDERER_WEBGL ?? 0) ?? '';
  
  const isMobile = /Mobi|Android/i.test(navigator.userAgent);
  const isLowEnd = /Mali|Adreno [34]/i.test(renderer) || isMobile;
  const isHighEnd = /RTX|Radeon RX|Apple M[2-9]/i.test(renderer);
  
  if (isLowEnd) {
    return {
      tier: 'low',
      starCount: 500,
      textureResolution: '1k',
      shadowsEnabled: false,
      atmosphereEnabled: false,
      antialiasing: false,
    };
  }
  
  if (isHighEnd) {
    return {
      tier: 'high',
      starCount: 10000,
      textureResolution: '4k',
      shadowsEnabled: true,
      atmosphereEnabled: true,
      antialiasing: true,
    };
  }
  
  return {
    tier: 'medium',
    starCount: 3000,
    textureResolution: '2k',
    shadowsEnabled: true,
    atmosphereEnabled: true,
    antialiasing: false,
  };
}
```

### Canvas Configuration

```svelte
<script>
  const profile = detectDeviceProfile();
</script>

<Canvas
  rendererParameters={{
    logarithmicDepthBuffer: true,
    antialias: profile.antialiasing,
    powerPreference: profile.tier === 'low' ? 'low-power' : 'high-performance',
  }}
>
  <Scene {profile} />
</Canvas>
```

### Texture Loading Strategy

```typescript
// Load appropriate resolution based on device
async function loadPlanetTextures(planet: string, profile: DeviceProfile) {
  const res = profile.textureResolution;
  return {
    map: await useTexture(`/textures/${planet}/${res}/color.webp`),
    normalMap: profile.tier !== 'low' 
      ? await useTexture(`/textures/${planet}/${res}/normal.webp`)
      : undefined,
  };
}
```

---

## Browser Compatibility

### Required Polyfills/Fallbacks

| Feature | Fallback |
|---------|----------|
| `ResizeObserver` | Polyfill for older Safari |
| `IntersectionObserver` | Polyfill for IE11 (if needed) |
| WebGL 2.0 | Graceful degradation to WebGL 1.0 |
| `scroll-behavior: smooth` | Lenis handles this |

### Touch Scroll (Mobile)

Lenis handles touch natively. Additional config:

```typescript
const lenis = new Lenis({
  lerp: 0.1,
  smoothWheel: true,
  smoothTouch: true,        // Enable for mobile
  touchMultiplier: 2,       // Adjust scroll sensitivity
});
```

### Reduced Motion (Accessibility)

```typescript
const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

if (prefersReducedMotion) {
  // Disable smooth scroll, use instant jumps
  lenis.options.lerp = 1;
  // Skip heat-up animation
  // Reduce particle effects
}
```

---

## Updated Directory Structure

```
src/
├── lib/
│   ├── components/
│   │   └── solar-system/
│   │       ├── Canvas.svelte
│   │       ├── Scene.svelte
│   │       ├── Planet.svelte
│   │       ├── Moon.svelte             # Reusable moon component
│   │       ├── Rocket.svelte
│   │       ├── Starfield.svelte
│   │       ├── OrbitPath.svelte
│   │       ├── CameraController.svelte
│   │       ├── Atmosphere.svelte       # Planet glow effect
│   │       ├── Sun.svelte              # Sun with bloom + lens flare
│   │       ├── AsteroidBelt.svelte     # Instanced asteroid field
│   │       ├── SaturnRings.svelte      # Ring geometry
│   │       ├── Skybox.svelte           # Milky Way background
│   │       ├── CustomDestination.svelte # Fictional/custom bodies
│   │       └── EasterEggs.svelte       # Comet, Voyager, ISS
│   ├── utils/
│   │   ├── orbital-mechanics.ts
│   │   ├── scroll-engine.ts
│   │   ├── spline-path.ts
│   │   └── device-profile.ts
│   ├── stores/
│   │   └── journey.svelte.ts
│   └── data/
│       ├── planets.ts                  # Keplerian elements
│       ├── moons.ts                    # Moon data per planet
│       ├── custom-destinations.ts      # User-defined bodies
│       └── journey-route.ts            # Multi-stop config
├── routes/
│   └── +page.svelte
└── static/
    └── textures/
        ├── skybox/
        │   └── milky-way-4k.webp       # NASA SVS
        ├── earth/
        │   ├── 1k/
        │   ├── 2k/
        │   └── 4k/
        ├── mars/
        ├── jupiter/
        ├── saturn/
        │   └── rings/
        ├── moons/
        │   ├── luna/
        │   ├── europa/
        │   ├── titan/
        │   └── ...
        ├── sun/
        │   └── lensflare/
        ├── asteroids/
        └── easter-eggs/
            ├── voyager/
            ├── iss/
            └── comet/
```

---

## Space Environment Architecture

### Skybox (Milky Way)

```svelte
<!-- Skybox.svelte -->
<script lang="ts">
  import { T, useTexture } from '@threlte/core';
  import { BackSide } from 'three';
  
  const texture = useTexture('/textures/skybox/milky-way-4k.webp');
</script>

<T.Mesh>
  <T.SphereGeometry args={[9000, 64, 64]} />
  <T.MeshBasicMaterial 
    map={$texture} 
    side={BackSide}
    depthWrite={false}
  />
</T.Mesh>
```

### Sun with Bloom + Lens Flare

```svelte
<!-- Sun.svelte -->
<script lang="ts">
  import { T, useThrelte } from '@threlte/core';
  import { EffectComposer, RenderPass, UnrealBloomPass } from 'three/examples/jsm/postprocessing';
  import { Lensflare, LensflareElement } from 'three/addons/objects/Lensflare.js';
  
  interface Props {
    position?: [number, number, number];
    intensity?: number;
  }
  
  let { position = [0, 0, 0], intensity = 2 } = $props();
  
  // Bloom is applied scene-wide via EffectComposer
  // Lens flare is per-object
</script>

<T.Group {position}>
  <!-- Sun sphere (emissive, no shadows) -->
  <T.Mesh>
    <T.SphereGeometry args={[5, 32, 32]} />
    <T.MeshBasicMaterial color="#FFF5E0" />
  </T.Mesh>
  
  <!-- Glow sprite -->
  <T.Sprite scale={[30, 30, 1]}>
    <T.SpriteMaterial 
      map={useTexture('/textures/sun/glow.webp')} 
      transparent 
      opacity={0.6}
      depthWrite={false}
    />
  </T.Sprite>
  
  <!-- Point light for scene illumination -->
  <T.PointLight 
    color="#FFF5E0" 
    intensity={intensity} 
    distance={500}
    decay={0.5}
  />
</T.Group>
```

### Post-Processing (Bloom)

```svelte
<!-- Scene.svelte (excerpt) -->
<script>
  import { useRender, useThrelte } from '@threlte/core';
  import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
  import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
  import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
  
  const { scene, camera, renderer, size } = useThrelte();
  
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera.current));
  composer.addPass(new UnrealBloomPass(
    { x: size.current.width, y: size.current.height },
    0.5,  // strength
    0.4,  // radius
    0.85  // threshold
  ));
  
  useRender(() => {
    composer.render();
  }, { autoRender: false });
</script>
```

### Lens Flare (Cinematic Sun)

```typescript
// utils/lens-flare.ts
import { Lensflare, LensflareElement } from 'three/addons/objects/Lensflare.js';
import { TextureLoader } from 'three';

export function createSunLensflare(): Lensflare {
  const loader = new TextureLoader();
  const lensflare = new Lensflare();
  
  // Main flare
  lensflare.addElement(new LensflareElement(
    loader.load('/textures/sun/lensflare/flare0.webp'),
    700, 0, new Color('#FFF5E0')
  ));
  
  // Secondary flares
  lensflare.addElement(new LensflareElement(
    loader.load('/textures/sun/lensflare/flare1.webp'),
    60, 0.6
  ));
  lensflare.addElement(new LensflareElement(
    loader.load('/textures/sun/lensflare/flare2.webp'),
    70, 0.7
  ));
  lensflare.addElement(new LensflareElement(
    loader.load('/textures/sun/lensflare/flare3.webp'),
    120, 0.9
  ));
  
  return lensflare;
}
```

---

## Moons Architecture

### Moon Data Structure

```typescript
// data/moons.ts
interface MoonData {
  id: string;
  name: string;
  parent: 'earth' | 'mars' | 'jupiter' | 'saturn';
  radius: number;           // km
  orbitalRadius: number;    // km from parent
  orbitalPeriod: number;    // days
  texture: string;
  description?: string;
}

export const MOONS: MoonData[] = [
  // Earth
  { id: 'luna', name: 'Luna', parent: 'earth', radius: 1737, orbitalRadius: 384400, orbitalPeriod: 27.3, texture: 'luna' },
  
  // Mars
  { id: 'phobos', name: 'Phobos', parent: 'mars', radius: 11, orbitalRadius: 9376, orbitalPeriod: 0.32, texture: 'phobos' },
  { id: 'deimos', name: 'Deimos', parent: 'mars', radius: 6, orbitalRadius: 23458, orbitalPeriod: 1.26, texture: 'deimos' },
  
  // Jupiter
  { id: 'io', name: 'Io', parent: 'jupiter', radius: 1822, orbitalRadius: 421700, orbitalPeriod: 1.77, texture: 'io' },
  { id: 'europa', name: 'Europa', parent: 'jupiter', radius: 1561, orbitalRadius: 671034, orbitalPeriod: 3.55, texture: 'europa' },
  { id: 'ganymede', name: 'Ganymede', parent: 'jupiter', radius: 2634, orbitalRadius: 1070400, orbitalPeriod: 7.15, texture: 'ganymede' },
  
  // Saturn
  { id: 'titan', name: 'Titan', parent: 'saturn', radius: 2575, orbitalRadius: 1221870, orbitalPeriod: 15.95, texture: 'titan' },
  { id: 'enceladus', name: 'Enceladus', parent: 'saturn', radius: 252, orbitalRadius: 237948, orbitalPeriod: 1.37, texture: 'enceladus' },
  { id: 'mimas', name: 'Mimas', parent: 'saturn', radius: 198, orbitalRadius: 185520, orbitalPeriod: 0.94, texture: 'mimas' },
];

export function getMoonsForPlanet(planet: string): MoonData[] {
  return MOONS.filter(m => m.parent === planet);
}
```

### Moon Component

```svelte
<!-- Moon.svelte -->
<script lang="ts">
  import { T } from '@threlte/core';
  import type { MoonData } from '$lib/data/moons';
  import { scalePlanetRadius, scaleDistance } from '$lib/utils/orbital-mechanics';
  
  interface Props {
    moon: MoonData;
    parentPosition: [number, number, number];
    simulationTime: number;
  }
  
  let { moon, parentPosition, simulationTime } = $props();
  
  // Calculate moon position (simplified circular orbit)
  let angle = $derived((simulationTime / moon.orbitalPeriod) * Math.PI * 2);
  let scaledOrbitalRadius = $derived(scaleDistance(moon.orbitalRadius / 149597870.7)); // km to AU
  
  let position = $derived<[number, number, number]>([
    parentPosition[0] + Math.cos(angle) * scaledOrbitalRadius,
    parentPosition[1],
    parentPosition[2] + Math.sin(angle) * scaledOrbitalRadius,
  ]);
</script>

<T.Mesh {position}>
  <T.SphereGeometry args={[scalePlanetRadius(moon.radius), 16, 16]} />
  <T.MeshStandardMaterial map={useTexture(`/textures/moons/${moon.texture}/color.webp`)} />
</T.Mesh>
```

---

## Custom Destinations Architecture

Allows creating fictional/custom bodies for blogs, projects, links, etc.

```typescript
// data/custom-destinations.ts

export type DestinationType = 
  | 'planet'      // Full planet-like body
  | 'moon'        // Orbits a real planet
  | 'station'     // Space station (orbits Sun or planet)
  | 'asteroid'    // Small rock with content
  | 'portal';     // Abstract destination (wormhole, etc.)

interface CustomDestination {
  id: string;
  name: string;
  type: DestinationType;
  
  // Visual
  radius: number;
  texture?: string;           // Custom texture path
  color?: string;             // Fallback color if no texture
  emissive?: boolean;         // Glowing (for portals)
  
  // Position (choose one)
  position?: {
    mode: 'fixed';
    coords: [number, number, number];  // Manual placement
  } | {
    mode: 'orbital';
    semiMajorAxis: number;    // AU
    eccentricity?: number;
    inclination?: number;
  } | {
    mode: 'orbits';
    parent: string;           // Planet/moon ID
    orbitalRadius: number;    // km
  };
  
  // Content link
  content: {
    type: 'blog' | 'project' | 'link' | 'section';
    title: string;
    description?: string;
    url?: string;             // External link
    route?: string;           // Internal route
  };
  
  // Journey integration
  journeyStop?: {
    scrollStart: number;
    scrollEnd: number;
  };
}

// Example usage
export const CUSTOM_DESTINATIONS: CustomDestination[] = [
  {
    id: 'blog-station',
    name: 'Blog Station Alpha',
    type: 'station',
    radius: 0.5,
    texture: 'custom/space-station',
    position: {
      mode: 'orbits',
      parent: 'earth',
      orbitalRadius: 500000,  // Beyond Luna
    },
    content: {
      type: 'blog',
      title: 'Engineering Blog',
      description: 'Deep dives into software architecture',
      route: '/blog',
    },
  },
  {
    id: 'project-asteroid',
    name: 'Project X-42',
    type: 'asteroid',
    radius: 0.3,
    color: '#8B4513',
    position: {
      mode: 'orbital',
      semiMajorAxis: 2.5,  // In asteroid belt
      eccentricity: 0.1,
    },
    content: {
      type: 'project',
      title: 'Open Source Tool',
      url: 'https://github.com/...',
    },
  },
  {
    id: 'linkedin-portal',
    name: 'Professional Wormhole',
    type: 'portal',
    radius: 1,
    emissive: true,
    color: '#0077B5',
    position: {
      mode: 'fixed',
      coords: [100, 20, -50],
    },
    content: {
      type: 'link',
      title: 'LinkedIn',
      url: 'https://linkedin.com/in/...',
    },
  },
];
```

### Custom Destination Component

```svelte
<!-- CustomDestination.svelte -->
<script lang="ts">
  import { T } from '@threlte/core';
  import type { CustomDestination } from '$lib/data/custom-destinations';
  
  interface Props {
    destination: CustomDestination;
  }
  
  let { destination } = $props();
  
  let position = $derived(calculateDestinationPosition(destination));
</script>

{#if destination.type === 'portal'}
  <!-- Glowing ring portal -->
  <T.Group {position}>
    <T.Mesh rotation={[Math.PI / 2, 0, 0]}>
      <T.TorusGeometry args={[destination.radius, 0.1, 16, 32]} />
      <T.MeshBasicMaterial 
        color={destination.color} 
        transparent 
        opacity={0.8}
      />
    </T.Mesh>
    <T.PointLight color={destination.color} intensity={2} />
  </T.Group>
  
{:else if destination.type === 'station'}
  <!-- Space station model -->
  <T.Group {position}>
    <!-- Simplified station geometry -->
    <T.Mesh>
      <T.CylinderGeometry args={[0.2, 0.2, 1, 8]} />
      <T.MeshStandardMaterial color="#888" metalness={0.8} />
    </T.Mesh>
    <!-- Solar panels -->
    <T.Mesh position={[0.5, 0, 0]} rotation={[0, 0, Math.PI / 2]}>
      <T.BoxGeometry args={[0.8, 0.02, 0.3]} />
      <T.MeshStandardMaterial color="#1a237e" />
    </T.Mesh>
  </T.Group>
  
{:else}
  <!-- Default sphere -->
  <T.Mesh {position}>
    <T.SphereGeometry args={[destination.radius, 16, 16]} />
    <T.MeshStandardMaterial 
      color={destination.color ?? '#888'}
      emissive={destination.emissive ? destination.color : undefined}
      emissiveIntensity={destination.emissive ? 0.5 : 0}
    />
  </T.Mesh>
{/if}
```

---

## Asteroid Belt

```svelte
<!-- AsteroidBelt.svelte -->
<script lang="ts">
  import { T, useTask } from '@threlte/core';
  import { InstancedMesh, Object3D, MathUtils } from 'three';
  import { journey } from '$lib/stores/journey.svelte';
  
  interface Props {
    count?: number;
    innerRadius?: number;  // AU
    outerRadius?: number;  // AU
  }
  
  let { count = 3000, innerRadius = 2.1, outerRadius = 3.3 } = $props();
  
  let mesh = $state.raw<InstancedMesh>();
  const dummy = new Object3D();
  
  // Initialize asteroid positions
  $effect(() => {
    if (!mesh) return;
    
    for (let i = 0; i < count; i++) {
      // Random position in belt
      const radius = MathUtils.lerp(innerRadius, outerRadius, Math.random());
      const angle = Math.random() * Math.PI * 2;
      const y = (Math.random() - 0.5) * 0.5; // Slight vertical spread
      
      dummy.position.set(
        Math.cos(angle) * radius * 50,  // Scale factor
        y,
        Math.sin(angle) * radius * 50
      );
      
      // Random rotation
      dummy.rotation.set(
        Math.random() * Math.PI,
        Math.random() * Math.PI,
        Math.random() * Math.PI
      );
      
      // Random scale (0.02 - 0.1)
      const scale = 0.02 + Math.random() * 0.08;
      dummy.scale.setScalar(scale);
      
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
  });
  
  // Slow rotation of entire belt
  useTask((delta) => {
    if (!mesh) return;
    mesh.rotation.y += delta * 0.001;
  });
</script>

<T.InstancedMesh bind:ref={mesh} args={[undefined, undefined, count]}>
  <T.IcosahedronGeometry args={[1, 0]} />
  <T.MeshStandardMaterial color="#6B5B4F" roughness={0.9} />
</T.InstancedMesh>
```

---

## Saturn Rings

```svelte
<!-- SaturnRings.svelte -->
<script lang="ts">
  import { T } from '@threlte/core';
  import { useTexture } from '@threlte/extras';
  import { DoubleSide } from 'three';
  
  interface Props {
    innerRadius?: number;
    outerRadius?: number;
  }
  
  let { innerRadius = 3, outerRadius = 6 } = $props();
  
  const ringTexture = useTexture('/textures/saturn/rings/color.webp');
  const alphaTexture = useTexture('/textures/saturn/rings/alpha.webp');
</script>

<T.Mesh rotation={[Math.PI / 2, 0, 0]}>
  <T.RingGeometry args={[innerRadius, outerRadius, 64]} />
  <T.MeshStandardMaterial 
    map={$ringTexture}
    alphaMap={$alphaTexture}
    transparent
    side={DoubleSide}
    opacity={0.9}
  />
</T.Mesh>
```

---

## Easter Eggs

```svelte
<!-- EasterEggs.svelte -->
<script lang="ts">
  import { T } from '@threlte/core';
  import { journey } from '$lib/stores/journey.svelte';
  
  // ISS near Earth (visible when landed on Earth)
  let issVisible = $derived(
    journey.currentStop?.planet === 'earth' && 
    journey.phase === 'LANDED'
  );
  
  // Voyager 1 in outer solar system (visible during Jupiter-Saturn cruise)
  let voyagerVisible = $derived(
    journey.scrollProgress > 0.5 && journey.scrollProgress < 0.8
  );
  
  // Comet (random appearance, crosses path occasionally)
  let cometProgress = $state(Math.random());
</script>

<!-- ISS -->
{#if issVisible}
  <T.Group position={[/* near Earth */]}>
    <T.Mesh>
      <T.BoxGeometry args={[0.1, 0.02, 0.05]} />
      <T.MeshStandardMaterial color="#CCC" metalness={0.9} />
    </T.Mesh>
    <!-- Solar panels -->
    <T.Mesh position={[0.08, 0, 0]}>
      <T.BoxGeometry args={[0.15, 0.002, 0.04]} />
      <T.MeshStandardMaterial color="#1a237e" />
    </T.Mesh>
  </T.Group>
{/if}

<!-- Voyager -->
{#if voyagerVisible}
  <T.Group position={[/* deep space */]}>
    <T.Mesh>
      <T.BoxGeometry args={[0.05, 0.02, 0.02]} />
      <T.MeshStandardMaterial color="#B8860B" />
    </T.Mesh>
    <!-- Dish -->
    <T.Mesh position={[0, 0.03, 0]} rotation={[Math.PI / 2, 0, 0]}>
      <T.CircleGeometry args={[0.03, 16]} />
      <T.MeshStandardMaterial color="#CCC" />
    </T.Mesh>
  </T.Group>
{/if}

<!-- Comet -->
<T.Group position={[/* calculated from cometProgress */]}>
  <!-- Nucleus -->
  <T.Mesh>
    <T.SphereGeometry args={[0.1, 8, 8]} />
    <T.MeshStandardMaterial color="#666" />
  </T.Mesh>
  <!-- Tail (sprite or particles) -->
  <T.Sprite position={[-0.5, 0, 0]} scale={[2, 0.3, 1]}>
    <T.SpriteMaterial 
      color="#88CCFF" 
      transparent 
      opacity={0.4}
      depthWrite={false}
    />
  </T.Sprite>
</T.Group>
```

---

## Asset Sources (Free)

| Asset | Source | License |
|-------|--------|---------|
| **Milky Way 4K-64K** | [NASA SVS Deep Star Maps](https://svs.gsfc.nasa.gov/4851) | Public Domain |
| **Planet Textures** | [SolarSystemScope](https://www.solarsystemscope.com/textures/) | CC BY 4.0 |
| **Moon Textures** | [SolarSystemScope](https://www.solarsystemscope.com/textures/) | CC BY 4.0 |
| **Saturn Rings** | [NASA PDS Rings Node](https://pds-rings.seti.org/) | Public Domain |
| **Nebula Images** | [ESA/Hubble Archive](https://esahubble.org/images/) | CC BY 4.0 |
| **Lens Flare Textures** | [Three.js Examples](https://github.com/mrdoob/three.js/tree/dev/examples/textures/lensflare) | MIT |
| **Asteroid Models** | [NASA 3D Resources](https://github.com/nasa/NASA-3D-Resources) | Public Domain |
        │   └── 4k/
        ├── mars/
        ├── jupiter/
        └── saturn/
```
