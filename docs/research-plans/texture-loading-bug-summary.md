# Texture Loading Bug - Conversation Summary & Next Steps

**Date:** January 30, 2026  
**Issue:** Planet/object textures don't load on initial page load in test-phase6

---

## Problem Description

When the test-phase6 page loads:
1. All planets and objects show **basic/fallback colors** instead of textures
2. Textures are NOT loading on initial render
3. When user **unchecks "Custom Destinations"** checkbox, all planet textures suddenly load (except Sun)
4. Re-checking Custom Destinations works fine after that
5. Sun component **no longer applies its texture** even when toggled (after recent changes)

---

## What Was Tried (Chronological Order)

### Attempt 1: Replace `useTexture` with `TextureLoader`
**Hypothesis:** `useTexture` from `@threlte/extras` was being called inside `$effect` blocks, which is incorrect for hooks.

**Changes Made:**
- Sun.svelte: Changed from `useTexture(path).then(...)` to `textureLoader.load(path, callback)`
- Skybox.svelte: Same change
- Moon.svelte: Same change  
- SaturnRings.svelte: Same change

**Result:** ❌ Did not fix the issue

---

### Attempt 2: Add `invalidate()` Calls
**Hypothesis:** The Threlte render loop wasn't updating after textures loaded asynchronously.

**Changes Made:**
- Added `useThrelte` import and `invalidate()` calls after:
  - Texture load callbacks
  - Glow material creation in Sun.svelte
  - Initial mount in CustomDestination.svelte
  - Initial mount in Starfield.svelte
  - Instance matrix setup in AsteroidBelt.svelte
  - Line distance computation in OrbitPath.svelte

**Result:** ❌ Made things WORSE - Sun texture stopped loading entirely

---

### Attempt 3: Remove ALL `invalidate()` Calls
**Hypothesis:** With `renderMode='always'` set on Canvas, `invalidate()` is unnecessary and causes timing issues.

**Changes Made:**
Removed all `invalidate()` calls and `useThrelte` imports from:
- Sun.svelte
- CustomDestination.svelte
- Starfield.svelte
- AsteroidBelt.svelte
- OrbitPath.svelte
- Skybox.svelte
- Moon.svelte
- SaturnRings.svelte
- Planet.svelte

**Result:** ❌ Issue persists - textures still don't load until Custom Destinations is toggled

---

## Current State of Key Components

### Sun.svelte (BROKEN)
```svelte
$effect(() => {
    textureLoader.load(path, (texture) => {
        sunTexture = texture;  // Async update
    });
});

<!-- Mesh renders immediately with map={null} -->
<T.Mesh>
    <T.MeshBasicMaterial map={sunTexture} color={sunColor} />
</T.Mesh>
```

### Skybox.svelte (WORKS!)
```svelte
$effect(() => {
    textureLoader.load(path, (texture) => {
        skyboxTexture = texture;
        textureLoaded = true;  // Flag for conditional
    });
});

<!-- Mesh only renders AFTER texture loads -->
{#if textureLoaded && skyboxTexture}
    <T.Mesh>
        <T.MeshBasicMaterial map={skyboxTexture} />
    </T.Mesh>
{/if}
```

**KEY INSIGHT:** Skybox uses **conditional rendering** - mesh only mounts after texture is ready!

---

## Root Cause Analysis

The issue is a **pattern mismatch** between async texture loading and Threlte's reactive system:

1. **Current Pattern (Broken):**
   - Mesh mounts immediately with `map={null}`
   - Texture loads asynchronously
   - `$state` updates with texture
   - Threlte's `<T>` component may not observe this change
   - Material's `needsUpdate` flag isn't being set

2. **Why Toggle Fixes It:**
   - Unmounting/remounting CustomDestination triggers Svelte's reactivity
   - This "kicks" Threlte into noticing pending state changes
   - Forces a re-evaluation of all reactive bindings

3. **Why Skybox Works:**
   - Uses `{#if textureLoaded}` conditional
   - Mesh only mounts AFTER texture is ready
   - Threlte sees the texture from creation - no async update needed

---

## Recommended Next Steps (Priority Order)

### Step 1: Apply Conditional Rendering to Sun.svelte ⭐ HIGHEST PRIORITY
**Why:** This mirrors the working Skybox pattern.

```svelte
<!-- Add textureLoaded state -->
let textureLoaded = $state(false);

$effect(() => {
    textureLoader.load(path, (texture) => {
        sunTexture = texture;
        textureLoaded = true;
    });
});

<!-- Conditional rendering -->
{#if textureLoaded && sunTexture}
    <T.Mesh scale={[sphereScale, sphereScale, sphereScale]}>
        <T.MeshBasicMaterial map={sunTexture} color={sunColor} toneMapped={false} />
    </T.Mesh>
{:else}
    <T.Mesh scale={[sphereScale, sphereScale, sphereScale]}>
        <T.MeshBasicMaterial color={sunColor} toneMapped={false} />
    </T.Mesh>
{/if}
```

### Step 2: Apply Conditional Rendering to Planet.svelte
Same pattern as above.

### Step 3: Apply Conditional Rendering to Moon.svelte
Same pattern as above.

### Step 4: Force Material Update via meshRef (Backup)
If conditional rendering causes visual popping:

```svelte
let meshRef = $state<Mesh | undefined>(undefined);

$effect(() => {
    textureLoader.load(path, (texture) => {
        colorTexture = texture;
        if (meshRef?.material) {
            meshRef.material.map = texture;
            meshRef.material.needsUpdate = true;
        }
    });
});

<T.Mesh bind:ref={meshRef}>
```

### Step 5: Use `{#key}` Block for Material Recreation
Force Svelte to recreate the material when texture changes:

```svelte
{#key colorTexture}
    <T.MeshStandardMaterial 
        map={colorTexture} 
        color={colorTexture ? undefined : fallbackColor} 
    />
{/key}
```

### Step 6: Migrate to `useTexture` with `{#await}` Pattern
The officially recommended Threlte approach:

```svelte
{#await useTexture('/textures/planet.webp') then texture}
    <T.MeshStandardMaterial map={texture} />
{/await}
```

### Step 7: Investigate Component Mount Order
Check if CustomDestination mounting before other components causes issues by reordering in test-phase6.

---

## Files Changed in This Session

| File | Changes |
|------|---------|
| `Sun.svelte` | useTexture → TextureLoader, removed invalidate |
| `Skybox.svelte` | useTexture → TextureLoader, removed invalidate |
| `Moon.svelte` | useTexture → TextureLoader, removed invalidate |
| `SaturnRings.svelte` | useTexture → TextureLoader, removed invalidate |
| `Planet.svelte` | Removed invalidate calls |
| `CustomDestination.svelte` | Removed invalidate effect |
| `Starfield.svelte` | Removed invalidate effect |
| `AsteroidBelt.svelte` | Removed invalidate call |
| `OrbitPath.svelte` | Removed invalidate call |

---

## Implementation Priority

| Priority | Component | Fix | Time Est. |
|----------|-----------|-----|-----------|
| 1 | Sun.svelte | Conditional rendering | 15 min |
| 2 | Planet.svelte | Conditional rendering | 20 min |
| 3 | Moon.svelte | Conditional rendering | 10 min |
| 4 | SaturnRings.svelte | Conditional rendering | 10 min |
| 5 | All (if needed) | meshRef + needsUpdate | 30 min |

---

## Key Insight

**The Skybox component already works correctly** because it uses conditional rendering. The fix is to apply the same pattern to all other texture-loading components. This is the most reliable approach because:

1. It's already proven to work in this codebase
2. It ensures the mesh never mounts with `map={null}`
3. It doesn't rely on Threlte/Three.js internals
4. It's idiomatic Svelte (conditional blocks are well-understood)
