# Threlte 8 / Svelte 5 Texture Loading Bug - Definitive Fix Research

## Date: January 30, 2026

## Research Question
Why do textures for planets, moons, and celestial bodies NOT render on initial page load, but suddenly appear when toggling the "Custom Destinations" checkbox? Why does the Sun texture NEVER load after previous fix attempts?

---

## Part 1: Research Framework

### 1.1 Clear Problem Definition

**Observed Behaviors:**
1. On initial page load: All planets/objects show basic colors - textures aren't loading properly
2. When user unchecks "Custom Destinations" checkbox: All planet textures suddenly load (except Sun)
3. Re-checking Custom Destinations works fine after that initial uncheck
4. Sun component no longer applies its texture even when toggled
5. Previous fixes (removing `invalidate()` calls) did NOT solve the issue

**Expected Behavior:**
All textures should load and render correctly on initial page load without user interaction.

---

### 1.2 Competitive Research: Threlte 8 Texture Loading Patterns

Based on official Threlte 8 documentation, there are **THREE recommended patterns** for texture loading:

#### Pattern 1: `useTexture` from @threlte/extras (RECOMMENDED)
```svelte
<script>
  import { useTexture } from '@threlte/extras'
</script>

{#await useTexture('/assets/texture.png') then texture}
  <T.MeshStandardMaterial map={texture} />
{/await}
```

**Pros:**
- Suspense-ready (works with `<Suspense>` component)
- Returns an AsyncWritable store
- Automatic caching
- Integrates with Threlte's reactive system

**Cons:**
- Requires `{#await}` block syntax
- Less control over loading lifecycle

#### Pattern 2: `useLoader` from @threlte/core
```svelte
<script>
  import { TextureLoader } from 'three'
  import { useLoader } from '@threlte/core'

  const texture = useLoader(TextureLoader).load('/assets/texture.png')
</script>

{#if $texture}
  <T.MeshStandardMaterial map={$texture} />
{/if}
```

**Pros:**
- Returns a Svelte store (`$` prefix access)
- Automatic caching
- Works with any Three.js loader

**Cons:**
- Requires store subscription (`$texture`)
- Not suspense-ready by default

#### Pattern 3: Direct TextureLoader in `$effect` (CURRENT APPROACH - PROBLEMATIC)
```svelte
<script>
  const textureLoader = new TextureLoader();
  let texture = $state<Texture | null>(null);

  $effect(() => {
    textureLoader.load(path, (tex) => {
      texture = tex;  // <-- THIS IS THE PROBLEM
    });
  });
</script>

<T.MeshStandardMaterial map={texture} />
```

**CRITICAL ISSUE:** This pattern has a fundamental flaw - the async callback setting `$state` doesn't properly integrate with Threlte's reactive graph.

---

### 1.3 First Principles Analysis

#### The Core Issue: Async Callbacks + `$state` + Threlte Reactivity

Looking at the current implementation across components:

```svelte
// Current pattern in Planet.svelte, Sun.svelte, Moon.svelte, Skybox.svelte
const textureLoader = new TextureLoader();
let colorTexture = $state<Texture | null>(null);

$effect(() => {
    textureLoader.load(path, (texture) => {
        texture.colorSpace = SRGBColorSpace;
        colorTexture = texture;  // <-- Async state update
    });
});
```

**Why This Fails:**

1. **`$effect` tracks synchronous reads only**: The Svelte 5 docs explicitly state that `$effect` only tracks dependencies that are read *synchronously* during the effect's execution. The async callback runs *later* in a different execution context.

2. **State updates in async callbacks may not trigger Threlte re-renders**: When `colorTexture = texture` runs in the async callback, Svelte's reactivity system correctly marks the state as changed. However, Threlte's `<T.MeshStandardMaterial>` component may not be observing this state change correctly because:
   - The initial render happens with `map={null}`
   - The async update happens outside of Threlte's render cycle
   - With `renderMode='always'`, it SHOULD render, but something is blocking

3. **Component mount order creates a race condition**:
   ```
   Mount Order in test-phase6:
   1. Canvas (creates renderer)
   2. Sun (starts texture load)
   3. Skybox (starts texture load)
   4. Planets (start texture loads)
   5. CustomDestination (simple geometry, no textures)
   
   First Render:
   - All textures still loading
   - All materials rendered with map={null}
   - Basic colors shown instead
   
   Textures Complete:
   - $state updates happen
   - BUT something prevents re-render
   ```

4. **The "Toggle Fix" reveals the issue**: When CustomDestination unmounts/remounts:
   - The conditional `{#if showDestinations}` triggers Svelte's reactivity
   - Svelte re-evaluates the entire `{#each}` block containing planets
   - This "kicks" Threlte into noticing the texture state changes
   - Textures suddenly appear

---

### 1.4 Why Previous Fixes Failed

#### Fix Attempt 1: Changed `useTexture` to `TextureLoader` in `$effect`
**Why it failed:** This was the wrong direction. `useTexture` is the CORRECT pattern - the issue was implementation, not the hook itself.

#### Fix Attempt 2: Added `invalidate()` after texture loads
**Why it failed:** With `renderMode='always'`, `invalidate()` is unnecessary and may cause timing issues. Also, calling `invalidate()` in an async callback doesn't guarantee the texture will be applied before the next frame.

#### Fix Attempt 3: Removed ALL `invalidate()` calls
**Why it failed:** This didn't address the root cause - the async texture loading pattern itself is broken.

---

## Part 2: Root Cause Identification

### 2.1 The Actual Root Cause: Pattern Mismatch

The codebase uses **Pattern 3** (direct TextureLoader) but applies it incorrectly. The fundamental issue is:

**Threlte's `<T>` components work best with:**
1. Direct prop values: `<T.MeshStandardMaterial map={texture} />`
2. Store subscriptions: `<T.MeshStandardMaterial map={$texture} />`
3. Reactive state that was set BEFORE mount

**Current code uses:**
- `$state` that's initially `null`
- Async callback that sets state AFTER mount
- Threlte doesn't re-observe the prop when it changes

### 2.2 Evidence: Looking at Working vs Non-Working Components

**Skybox.svelte uses conditional rendering:**
```svelte
{#if textureLoaded && skyboxTexture}
    <T.Mesh>
        <T.MeshBasicMaterial map={skyboxTexture} ... />
    </T.Mesh>
{/if}
```
This pattern WORKS because the entire mesh is mounted AFTER the texture loads. Threlte sees `map={loadedTexture}` from the start.

**Planet.svelte does NOT use conditional rendering:**
```svelte
<T.Mesh>
    <T.MeshStandardMaterial
        map={colorTexture}  // null on mount, texture later
        color={colorTexture ? undefined : fallbackColor}
    />
</T.Mesh>
```
This pattern FAILS because the mesh mounts with `map={null}`, and when `colorTexture` updates, Threlte may not properly update the material.

### 2.3 Three.js Material Update Requirements

Looking at Three.js documentation and behavior:
- When you change a material's `map` property, you MUST set `material.needsUpdate = true`
- Threlte's `<T>` component should handle this automatically when props change
- BUT if the prop change isn't being detected, `needsUpdate` never gets set

---

## Part 3: Recommended Fixes (Priority Order)

### Fix 1: Use `useTexture` with `{#await}` Pattern (HIGHEST PRIORITY)

**Why it will work:**
- `useTexture` returns an AsyncWritable store that Threlte knows how to observe
- The `{#await}` block ensures the component with the texture only renders AFTER load
- This is the officially recommended pattern from Threlte documentation

**Implementation for Planet.svelte:**
```svelte
<script lang="ts">
    import { T, useTask } from '@threlte/core';
    import { useTexture } from '@threlte/extras';
    import { SRGBColorSpace, LinearSRGBColorSpace, Color } from 'three';
    import type { TextureResolution, Position3D } from '$lib/types/solar-system';
    import { PLANETS } from '$lib/data/planets';
    import { getPlanetRadius } from '$lib/utils/orbital-mechanics';
    import Atmosphere from './Atmosphere.svelte';

    // Props
    interface Props {
        planetId: string;
        position: Position3D;
        radius?: number;
        textureResolution?: TextureResolution;
        showAtmosphere?: boolean;
        animate?: boolean;
        prefersReducedMotion?: boolean;
        segments?: number;
        onClick?: (planetId: string) => void;
        onHover?: (planetId: string, hovering: boolean) => void;
    }

    let {
        planetId,
        position,
        radius,
        textureResolution = '2k',
        showAtmosphere = true,
        animate = true,
        prefersReducedMotion = false,
        segments = 64,
        onClick,
        onHover
    }: Props = $props();

    // Planet Data
    const planet = $derived(PLANETS[planetId]);
    const calculatedRadius = $derived(radius ?? getPlanetRadius(planetId));
    const axialTilt = $derived((planet?.physical.axialTilt ?? 0) * (Math.PI / 180));
    const rotationPeriod = $derived(planet?.physical.rotationPeriod ?? 1);
    const hasAtmosphere = $derived(planet?.physical.hasAtmosphere ?? false);
    const atmosphereColor = $derived(planet?.physical.atmosphereColor ?? '#87CEEB');
    const fallbackColor = $derived(planet?.physical.color ?? '#888888');

    // Texture paths
    const colorTextureName = $derived(planetId === 'venus' ? 'surface.webp' : 'color.webp');
    const texturePath = $derived(`/textures/planets/${planetId}/${textureResolution}/${colorTextureName}`);

    // Load texture using Threlte's useTexture hook
    const texturePromise = $derived(useTexture(texturePath, {
        transform: (tex) => {
            tex.colorSpace = SRGBColorSpace;
            return tex;
        }
    }));

    // Rotation state
    let rotationY = $state(0);
    let isHovered = $state(false);

    // Rotation Animation
    useTask((delta) => {
        if (!animate || prefersReducedMotion) return;
        const rotationSpeed = (2 * Math.PI) / (rotationPeriod * 24 * 60 * 60);
        rotationY += rotationSpeed * delta * 1000;
    });

    // Interaction
    function handleClick() { onClick?.(planetId); }
    function handlePointerEnter() { isHovered = true; onHover?.(planetId, true); }
    function handlePointerLeave() { isHovered = false; onHover?.(planetId, false); }
</script>

<T.Group position={[position.x, position.y, position.z]}>
    {#await texturePromise}
        <!-- Loading state: Show fallback color sphere -->
        <T.Mesh
            rotation.x={axialTilt}
            rotation.y={rotationY}
            onclick={handleClick}
            onpointerenter={handlePointerEnter}
            onpointerleave={handlePointerLeave}
        >
            <T.SphereGeometry args={[calculatedRadius, segments, segments / 2]} />
            <T.MeshStandardMaterial color={fallbackColor} roughness={0.8} metalness={0.0} />
        </T.Mesh>
    {:then colorTexture}
        <!-- Loaded state: Show textured sphere -->
        <T.Mesh
            rotation.x={axialTilt}
            rotation.y={rotationY}
            onclick={handleClick}
            onpointerenter={handlePointerEnter}
            onpointerleave={handlePointerLeave}
        >
            <T.SphereGeometry args={[calculatedRadius, segments, segments / 2]} />
            <T.MeshStandardMaterial map={colorTexture} roughness={0.8} metalness={0.0} />
        </T.Mesh>
    {:catch error}
        <!-- Error state: Show fallback color sphere -->
        <T.Mesh
            rotation.x={axialTilt}
            rotation.y={rotationY}
            onclick={handleClick}
            onpointerenter={handlePointerEnter}
            onpointerleave={handlePointerLeave}
        >
            <T.SphereGeometry args={[calculatedRadius, segments, segments / 2]} />
            <T.MeshStandardMaterial color={fallbackColor} roughness={0.8} metalness={0.0} />
        </T.Mesh>
    {/await}

    <!-- Atmosphere -->
    {#if showAtmosphere && hasAtmosphere}
        <Atmosphere radius={calculatedRadius} color={atmosphereColor} {axialTilt} />
    {/if}
</T.Group>
```

---

### Fix 2: Use `useLoader` with Store Pattern (ALTERNATIVE)

If `useTexture` causes issues (it's from `@threlte/extras`), use `useLoader` from `@threlte/core`:

**Implementation:**
```svelte
<script lang="ts">
    import { T, useLoader } from '@threlte/core';
    import { TextureLoader, SRGBColorSpace } from 'three';

    const texturePath = $derived(`/textures/planets/${planetId}/${textureResolution}/${colorTextureName}`);
    
    // useLoader returns a store-like object
    const { load } = useLoader(TextureLoader);
    const textureStore = $derived(load(texturePath, {
        transform: (tex) => {
            tex.colorSpace = SRGBColorSpace;
            return tex;
        }
    }));
</script>

{#if $textureStore}
    <T.MeshStandardMaterial map={$textureStore} />
{:else}
    <T.MeshStandardMaterial color={fallbackColor} />
{/if}
```

---

### Fix 3: Force Material Update with `$effect` (FALLBACK)

If Patterns 1 & 2 don't work due to project constraints, add explicit material update:

**Implementation:**
```svelte
<script lang="ts">
    import { T } from '@threlte/core';
    import { TextureLoader, SRGBColorSpace, type Mesh, type MeshStandardMaterial } from 'three';

    const textureLoader = new TextureLoader();
    let colorTexture = $state<Texture | null>(null);
    let meshRef = $state<Mesh | undefined>(undefined);

    $effect(() => {
        const currentPath = texturePath;
        textureLoader.load(currentPath, (texture) => {
            texture.colorSpace = SRGBColorSpace;
            colorTexture = texture;
            
            // CRITICAL: Force material update
            if (meshRef?.material) {
                const mat = meshRef.material as MeshStandardMaterial;
                mat.map = texture;
                mat.needsUpdate = true;
            }
        });
    });
</script>

<T.Mesh bind:ref={meshRef}>
    <T.SphereGeometry args={[calculatedRadius, segments, segments / 2]} />
    <T.MeshStandardMaterial
        map={colorTexture}
        color={colorTexture ? undefined : fallbackColor}
        roughness={0.8}
        metalness={0.0}
    />
</T.Mesh>
```

**Why this works:**
- By directly accessing `meshRef.material` and setting `map` + `needsUpdate = true`, we bypass Threlte's prop system
- This ensures Three.js knows the material has changed

---

### Fix 4: Conditional Rendering Pattern (SIMPLEST)

The simplest fix is to use conditional rendering like Skybox.svelte does:

**Implementation:**
```svelte
<script lang="ts">
    let colorTexture = $state<Texture | null>(null);
    let textureLoaded = $state(false);

    $effect(() => {
        textureLoader.load(texturePath, (texture) => {
            texture.colorSpace = SRGBColorSpace;
            colorTexture = texture;
            textureLoaded = true;
        });
    });
</script>

<T.Group position={[position.x, position.y, position.z]}>
    {#if textureLoaded && colorTexture}
        <T.Mesh rotation.x={axialTilt} rotation.y={rotationY}>
            <T.SphereGeometry args={[calculatedRadius, segments, segments / 2]} />
            <T.MeshStandardMaterial map={colorTexture} roughness={0.8} metalness={0.0} />
        </T.Mesh>
    {:else}
        <!-- Fallback while loading -->
        <T.Mesh rotation.x={axialTilt} rotation.y={rotationY}>
            <T.SphereGeometry args={[calculatedRadius, segments, segments / 2]} />
            <T.MeshStandardMaterial color={fallbackColor} roughness={0.8} metalness={0.0} />
        </T.Mesh>
    {/if}

    {#if showAtmosphere && hasAtmosphere}
        <Atmosphere radius={calculatedRadius} color={atmosphereColor} {axialTilt} />
    {/if}
</T.Group>
```

**Why this works:**
- When `textureLoaded` becomes `true`, Svelte destroys the fallback mesh and creates a new mesh
- The new mesh is created with `map={colorTexture}` already set
- Threlte sees the texture from the mesh's creation, no prop update needed

---

### Fix 5: Add `{#key}` Block to Force Re-mount (NUCLEAR OPTION)

If nothing else works, force Svelte to recreate the component when texture changes:

```svelte
{#key colorTexture}
    <T.MeshStandardMaterial
        map={colorTexture}
        color={colorTexture ? undefined : fallbackColor}
    />
{/key}
```

**Why this works:**
- `{#key}` destroys and recreates its contents when the key value changes
- When `colorTexture` goes from `null` to a `Texture`, the entire material is recreated
- New material is created with the texture already applied

**Downside:**
- Less efficient (recreates Three.js objects)
- May cause visual flicker

---

## Part 4: Sun.svelte Specific Issue

The Sun texture NEVER loads because of an additional issue:

### Analysis of Sun.svelte

```svelte
// Current code
$effect(() => {
    const currentPath = texturePath;  // captures the path
    textureLoader.load(
        currentPath,
        (texture) => {
            texture.colorSpace = SRGBColorSpace;
            sunTexture = texture;
        },
        undefined,
        (error) => {
            console.error('Failed to load sun texture:', error);
        }
    );
});
```

**The issue:**
1. `texturePath` is a `$derived` value that depends on `textureResolution`
2. When `textureResolution` changes, the `$effect` re-runs
3. BUT there's no cleanup - old loads aren't cancelled
4. Multiple concurrent loads may be setting `sunTexture` in unpredictable order

**Additionally, the Sun mesh never conditionally renders:**
```svelte
<T.Mesh scale={[sphereScale, sphereScale, sphereScale]}>
    <T.SphereGeometry args={[radius, 64, 32]} />
    <T.MeshBasicMaterial
        map={sunTexture}  // null on initial render
        color={sunColor}
        toneMapped={false}
    />
</T.Mesh>
```

### Sun.svelte Fix

Apply Fix 4 (Conditional Rendering):

```svelte
<script lang="ts">
    let sunTexture = $state<Texture | null>(null);
    let textureLoaded = $state(false);

    $effect(() => {
        const currentPath = texturePath;
        textureLoaded = false;  // Reset on path change
        
        textureLoader.load(
            currentPath,
            (texture) => {
                texture.colorSpace = SRGBColorSpace;
                sunTexture = texture;
                textureLoaded = true;
            },
            undefined,
            (error) => {
                console.error('Failed to load sun texture:', error);
            }
        );
    });
</script>

<!-- Sun group at origin -->
<T.Group position={[0, 0, 0]}>
    <!-- Main sun sphere -->
    {#if textureLoaded && sunTexture}
        <T.Mesh scale={[sphereScale, sphereScale, sphereScale]}>
            <T.SphereGeometry args={[radius, 64, 32]} />
            <T.MeshBasicMaterial
                map={sunTexture}
                color={sunColor}
                toneMapped={false}
            />
        </T.Mesh>
    {:else}
        <!-- Fallback: colored sun without texture -->
        <T.Mesh scale={[sphereScale, sphereScale, sphereScale]}>
            <T.SphereGeometry args={[radius, 64, 32]} />
            <T.MeshBasicMaterial
                color={sunColor}
                toneMapped={false}
            />
        </T.Mesh>
    {/if}

    <!-- Glow sprite -->
    {#if showGlow && glowMaterial}
        <T.Sprite material={glowMaterial} scale={[glowSpriteScale, glowSpriteScale, 1]} />
    {/if}

    <!-- Point light -->
    <T.PointLight bind:ref={pointLightRef} ... />
</T.Group>
```

---

## Part 5: Implementation Priority & Plan

### Priority 1: Fix Sun.svelte (Quick Win)
- Apply conditional rendering pattern
- Test that Sun texture now loads
- Time estimate: 15 minutes

### Priority 2: Fix Planet.svelte with Conditional Rendering
- Apply conditional rendering pattern
- Test that all planet textures load on initial page load
- Time estimate: 20 minutes

### Priority 3: Fix Moon.svelte
- Apply same pattern
- Time estimate: 10 minutes

### Priority 4: (Optional) Refactor to useTexture
- If conditional rendering works, consider migrating to `useTexture` for cleaner code
- Add `@threlte/extras` if not already installed
- Time estimate: 1 hour

---

## Part 6: Summary of Actionable Steps

### Immediate Fixes (Do These First):

1. **Sun.svelte**: Wrap the textured mesh in `{#if textureLoaded && sunTexture}` with a fallback mesh

2. **Planet.svelte**: Wrap the textured mesh in `{#if texturesLoaded && colorTexture}` with a fallback mesh

3. **Moon.svelte**: Apply same conditional rendering pattern

4. **SaturnRings.svelte**: Verify it uses conditional rendering (check current code)

5. **CustomDestination.svelte**: No changes needed (doesn't use textures)

### Testing Protocol:

1. Build and run: `npm run dev`
2. Open test-phase6 in browser
3. Verify:
   - [ ] Sun shows texture on initial load
   - [ ] All planets show textures on initial load
   - [ ] Moons show textures on initial load
   - [ ] No need to toggle checkboxes
4. Test toggle functionality still works

### If Conditional Rendering Doesn't Work:

1. Try Fix 3 (Force Material Update via meshRef)
2. Try Fix 5 ({#key} block)
3. Consider migrating to `useTexture` from `@threlte/extras`

---

## Approval Request

This research plan identifies the root cause as **pattern mismatch between async texture loading and Threlte's reactive prop system**. The recommended fix is to use **conditional rendering** to ensure textures are only passed to materials AFTER they've loaded.

Do you approve proceeding with these fixes?

Reply with:
- "APPROVED" to proceed with all fixes
- "APPROVED - SUN ONLY" to start with just Sun.svelte
- "NEED MORE INFO" if you have questions
