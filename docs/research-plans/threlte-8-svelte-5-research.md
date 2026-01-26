# Threlte 8 + Svelte 5 Research Plan

## Part 1: Research Framework

### 1. Research Question

**How can Threlte 8 be used with Svelte 5 to build a performant, interactive solar system scrollytelling web application?**

---

### 2. Current State & Version Analysis

#### Production Readiness

| Package | Latest Version | Status |
|---------|---------------|--------|
| `@threlte/core` | **8.3.1** | ✅ Production-ready, stable |
| `@threlte/extras` | **9.7.1** | ✅ Production-ready |
| `@threlte/gltf` | CLI tool | ✅ Stable |
| `@threlte/rapier` | **3.2.0** | ✅ Physics engine integration |
| `@threlte/theatre` | **3.1.2** | ✅ Animation timeline support |
| `@threlte/xr` | **1.2.0** | ✅ VR/AR support |
| `@threlte/flex` | **2.1.1** | ✅ Flexbox layouts |
| `@threlte/studio` | **0.2.1** | ⚠️ Early version (0.x) |

**Conclusion**: Threlte 8 is production-ready and stable. The core packages have matured past v8/v9, indicating significant production usage and stability.

---

### 3. Svelte 5 Runes Integration

Threlte 8 is **fully designed for Svelte 5** and uses runes natively:

#### `$state` Usage
```svelte
<script lang="ts">
  import { T, useTask } from '@threlte/core'
  import type { Mesh } from 'three'

  let mesh = $state.raw<Mesh>()  // Use $state.raw for Three.js objects
  let rotation = $state(0)

  useTask((delta) => {
    rotation += delta * 0.5
  })
</script>

<T.Mesh bind:ref={mesh} rotation.y={rotation}>
  <T.BoxGeometry />
  <T.MeshStandardMaterial color="red" />
</T.Mesh>
```

#### `$derived` Usage
```svelte
<script lang="ts">
  import { useGltf } from '@threlte/extras'

  const gltf = useGltf('/model.glb')
  let nodes = $derived($gltf?.nodes)
  let materials = $derived($gltf?.materials)
</script>
```

#### `$effect` Usage
```svelte
<script lang="ts">
  import { useThrelte } from '@threlte/core'

  const { camera, size } = useThrelte()

  $effect(() => {
    // React to camera or size changes
    setupCamera($camera)
  })

  $effect(() => {
    composer.setSize($size.width, $size.height)
  })
</script>
```

**Key Pattern**: Use `$state.raw<T>()` for Three.js objects to avoid deep reactivity overhead.

---

### 4. Key Components & APIs

#### `<Canvas>` - Root Component
```svelte
<Canvas
  renderMode="on-demand"    <!-- 'always' | 'on-demand' | 'manual' -->
  autoRender={true}         <!-- Set false for custom pipelines -->
  shadows={true}            <!-- THREE.PCFSoftShadowMap default -->
  toneMapping={THREE.AgXToneMapping}
  colorSpace="srgb"
  dpr={window.devicePixelRatio}
>
  <Scene />
</Canvas>
```

#### `<T>` - Universal Three.js Component
Two usage patterns:

```svelte
<!-- Dot notation (type-safe, auto-imports from 'three') -->
<T.Mesh position={[0, 1, 0]} rotation.y={Math.PI}>
  <T.SphereGeometry args={[1, 32, 32]} />
  <T.MeshStandardMaterial color="blue" />
</T.Mesh>

<!-- Property 'is' (for custom classes or instances) -->
<script>
  import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
</script>
<T is={OrbitControls} args={[camera, domElement]} />
```

#### `useTask` vs `useFrame`

**There is no `useFrame` in Threlte 8** - it's been replaced by the more powerful `useTask`:

```typescript
import { useTask } from '@threlte/core'

// Basic usage - runs every frame
const { start, stop, started, task } = useTask((delta) => {
  mesh.rotation.y += delta * 0.5
})

// With options
useTask((delta) => {
  // Custom logic
}, {
  autoStart: true,        // Default: true
  autoInvalidate: true,   // Default: true (triggers re-render)
  stage: renderStage,     // Which stage to run in
  after: 'other-task',    // Dependency ordering
  before: 'another-task'
})
```

#### Task Scheduling System
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   mainStage     │ -> │  renderStage    │ -> │ afterRenderStage│
│                 │    │                 │    │   (custom)      │
│ • User tasks    │    │ • autoRenderTask│    │ • Postprocessing│
│ • Animations    │    │ • Only runs when│    │                 │
│ • Game logic    │    │   invalidated   │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

---

### 5. Performance Profile

#### Render Modes

| Mode | Description | Best For |
|------|-------------|----------|
| `'on-demand'` | Only renders when scene changes (default) | Most apps, scrollytelling |
| `'always'` | Continuous 60fps rendering | Games, real-time physics |
| `'manual'` | Full control via `advance()` | Server rendering, specific frames |

#### Performance Advantages over Raw Three.js

1. **Automatic disposal** - Objects disposed on unmount
2. **On-demand rendering** - No wasted frames when static
3. **Prop diffing** - Only updates changed properties
4. **Context sharing** - Efficient renderer/scene/camera access

#### Compared to React Three Fiber

| Aspect | Threlte 8 | React Three Fiber |
|--------|-----------|-------------------|
| Bundle size | Smaller (Svelte) | Larger (React) |
| Reactivity | Fine-grained (Svelte 5) | Virtual DOM reconciliation |
| Learning curve | Moderate | Moderate-High |
| Ecosystem | Growing | Mature, extensive |
| SSR support | SvelteKit native | Next.js integration |
| TypeScript | Excellent | Excellent |

**Performance Note**: For 60fps animations, both are comparable. Threlte's advantage is in static/scrollytelling scenes with on-demand rendering.

---

### 6. Extras for Solar System App

#### Recommended `@threlte/extras` Components

| Component/Hook | Use Case |
|---------------|----------|
| `<OrbitControls>` | Camera navigation |
| `<Environment>` | HDR skybox/lighting |
| `useGltf` | Load planet models |
| `useTexture` | Planet textures |
| `<Text>` | Labels for planets |
| `interactivity()` | Click/hover on planets |
| `<Float>` | Subtle floating animation |
| `<Trail>` | Orbit path visualization |

---

### 7. Gotchas & Limitations for Solar System Scrollytelling

#### ⚠️ Critical Gotchas

1. **Scale Challenges**
   - Real solar system scales are impossible to render (Sun is 109x Earth diameter)
   - Use logarithmic or artistic scaling
   - Consider separate "detail views" for each planet

2. **No Built-in Scroll Animation**
   - Threlte has no native scroll integration
   - **Solution**: Use Svelte's `Spring` or external libraries like GSAP/Motion One
   - Bind scroll position to scene state manually

3. **Context Boundary**
   - All Threlte hooks (`useTask`, `useThrelte`) must be inside `<Canvas>`
   - Structure: `<Canvas> → <Scene> → (all 3D components)`

4. **SSR Considerations**
   ```javascript
   // vite.config.ts for SvelteKit
   export default {
     ssr: {
       noExternal: ['three', 'postprocessing', 'troika-three-text']
     }
   }
   ```

5. **Object References**
   - Use `$state.raw<T>()` for Three.js objects, not `$state<T>()`
   - Regular `$state` causes performance issues with deep reactivity

6. **Prop Type Consistency**
   - Prop types must stay constant (can't switch array to number)
   - Use pierced props for single values: `position.y={1}`

#### ⚠️ Scroll + 3D Integration Pattern
```svelte
<script>
  import { Spring } from 'svelte/motion'
  
  let scrollY = $state(0)
  let cameraZ = new Spring(100)
  
  // Bind scroll to camera position
  $effect(() => {
    const progress = scrollY / (document.body.scrollHeight - window.innerHeight)
    cameraZ.set(100 - progress * 90)  // Zoom from 100 to 10
  })
</script>

<svelte:window bind:scrollY />

<Canvas>
  <T.PerspectiveCamera position.z={cameraZ.current} makeDefault />
  <!-- Solar system -->
</Canvas>
```

---

### 8. Recommended Architecture for Solar System App

```
src/
├── lib/
│   ├── components/
│   │   └── solar-system/
│   │       ├── SolarSystem.svelte    # Main 3D scene
│   │       ├── Planet.svelte         # Reusable planet component
│   │       ├── Sun.svelte            # Sun with glow effect
│   │       ├── OrbitRing.svelte      # Orbital path visualization
│   │       └── PlanetLabel.svelte    # Text labels
│   ├── data/
│   │   └── planets.json              # Planet data (size, orbit, textures)
│   └── utils/
│       └── scroll-controller.ts       # Scroll-to-3D bindings
└── routes/
    └── solar-system/
        └── +page.svelte               # Scrollytelling page
```

---

### 9. Quick Start Code

```svelte
<!-- +page.svelte -->
<script lang="ts">
  import { Canvas } from '@threlte/core'
  import SolarSystem from '$lib/components/solar-system/SolarSystem.svelte'
  
  let scrollY = $state(0)
</script>

<svelte:window bind:scrollY />

<div class="scroll-container">
  <section>Introduction to the Solar System</section>
  <section>Mercury - The Swift Planet</section>
  <!-- More sections -->
</div>

<div class="canvas-container">
  <Canvas renderMode="on-demand">
    <SolarSystem scrollProgress={scrollY / 5000} />
  </Canvas>
</div>

<style>
  .canvas-container {
    position: fixed;
    inset: 0;
    z-index: -1;
  }
  .scroll-container {
    position: relative;
    z-index: 1;
  }
  section {
    height: 100vh;
  }
</style>
```

```svelte
<!-- SolarSystem.svelte -->
<script lang="ts">
  import { T, useTask } from '@threlte/core'
  import { OrbitControls, Environment } from '@threlte/extras'
  import { Spring } from 'svelte/motion'
  import Planet from './Planet.svelte'
  
  interface Props {
    scrollProgress: number
  }
  let { scrollProgress }: Props = $props()
  
  const cameraZ = new Spring(50)
  
  $effect(() => {
    cameraZ.set(50 - scrollProgress * 40)
  })
</script>

<T.PerspectiveCamera makeDefault position={[0, 10, cameraZ.current]} fov={60}>
  <OrbitControls enableZoom={false} />
</T.PerspectiveCamera>

<Environment url="/textures/space.hdr" />

<T.AmbientLight intensity={0.1} />
<T.PointLight position={[0, 0, 0]} intensity={2} color="#FDB813" />

<!-- Sun -->
<T.Mesh>
  <T.SphereGeometry args={[5, 64, 64]} />
  <T.MeshBasicMaterial color="#FDB813" />
</T.Mesh>

<!-- Planets -->
<Planet name="Mercury" distance={10} size={0.4} color="#8C7853" />
<Planet name="Venus" distance={15} size={0.9} color="#FFC649" />
<Planet name="Earth" distance={20} size={1} color="#6B93D6" />
<!-- ... more planets -->
```

---

### 10. Summary & Recommendations

#### ✅ Threlte 8 is Recommended For This Project

| Requirement | Threlte 8 Support |
|-------------|------------------|
| Production stability | ✅ v8.3.1 stable |
| Svelte 5 runes | ✅ Native support |
| On-demand rendering | ✅ Perfect for scrollytelling |
| GLTF/texture loading | ✅ Excellent hooks |
| TypeScript | ✅ First-class support |
| Postprocessing | ✅ Well documented |

#### Key Version Requirements
```json
{
  "@threlte/core": "^8.3.1",
  "@threlte/extras": "^9.7.1",
  "three": "^0.170.0",
  "svelte": "^5.0.0"
}
```

#### Next Steps
1. ✅ Install Threlte packages
2. ✅ Set up basic Canvas with on-demand rendering
3. Create scroll-to-camera binding utility
4. Design planet data structure
5. Implement planet components with proper scaling
6. Add scroll sections with content
7. Integrate postprocessing for glow effects (Sun, atmosphere)

---

## Approval Required

**Please confirm this research plan is satisfactory before proceeding to Part 2: Roadmap.**

Questions to consider:
1. Is this level of technical detail sufficient?
2. Any specific features you want explored deeper?
3. Should we compare with alternative approaches (pure Three.js, Babylon.js)?
