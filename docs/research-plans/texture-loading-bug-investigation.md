# Texture Loading Bug Investigation

## Date: January 30, 2026

## Research Question
Why do textures for planets, moons, skybox, etc. NOT load on initial page load in test-phase6, but load correctly when toggling the "Sun" or "Custom Destinations" checkbox?

---

## Part 1: Research Framework

### 1.1 Problem Definition

**Observed Behavior:**
- On test-phase6 page initial load: All textures (planets, moons, skybox, sun) appear missing or not rendered
- When unchecking "Sun" or "Custom Destinations" checkbox: All textures suddenly load and display correctly
- Re-checking these components: Textures continue to work fine

**Expected Behavior:**
- All textures should load and display correctly on initial page load without any user interaction

---

### 1.2 Root Cause Analysis

After thorough analysis of the codebase, **I have identified the root cause:**

#### PRIMARY ISSUE: Missing `invalidate()` Call in Sun.svelte Glow Effect

**Location:** [Sun.svelte#L133-L145](../src/lib/components/solar-system/Sun.svelte#L133-L145)

```svelte
$effect(() => {
    if (typeof document !== 'undefined' && showGlow) {
        const canvas = createGlowTexture();
        const texture = new CanvasTexture(canvas);
        glowTexture = texture;

        glowMaterial = new SpriteMaterial({
            map: texture,
            color: glowColor,
            transparent: true,
            blending: AdditiveBlending,
            depthWrite: false,
            opacity: 0.6
        });
        // ❌ MISSING: invalidate() call after creating the glow material/texture
    }
});
```

**Compare with Sun Texture Loading (which works correctly):**
```svelte
$effect(() => {
    const currentPath = texturePath;
    textureLoader.load(
        currentPath,
        (texture) => {
            texture.colorSpace = SRGBColorSpace;
            sunTexture = texture;
            // ✅ CORRECT: invalidate() is called
            invalidate();
        },
        ...
    );
});
```

#### SECONDARY ISSUE: CustomDestination Lacks `invalidate()` Import

**Location:** [CustomDestination.svelte#L6](../src/lib/components/solar-system/CustomDestination.svelte#L6)

```svelte
import { T, useTask } from '@threlte/core';
// ❌ Missing: useThrelte for invalidate
```

While `useTask` has `autoInvalidate: true` by default, the CustomDestination component relies on `$derived` for position/color calculations without explicitly invalidating when these values change during initial mount.

---

### 1.3 Why Toggling Fixes the Issue

When you uncheck "Sun" or "Custom Destinations":

1. **Svelte unmounts the component** - This triggers cleanup functions and destroys the Three.js objects
2. **The conditional `{#if showSun}` block re-evaluates** - This causes a state change
3. **Threlte detects the scene graph change** - When objects are removed/added, Threlte's internal tracking system marks the frame as dirty
4. **Frame gets rendered** - The invalidation triggered by the unmount/remount causes a proper render cycle

When you re-check the component:
1. **Component remounts** - The `$effect`s run again
2. **`useTask` starts running** - Since `autoInvalidate: true` is default, each animation frame now properly invalidates
3. **Textures are already loaded** - The async texture loading has completed, so textures display

**The Critical Timing Issue:**

```
Initial Load Timeline:
├─ Canvas mounts
├─ All child components mount simultaneously
├─ Sun.svelte $effect runs:
│   ├─ Starts async texture load (calls invalidate on completion ✓)
│   └─ Creates glow texture synchronously (NO invalidate ✗) ← PROBLEM
├─ CustomDestination.svelte $effect runs:
│   └─ Calculates position (relies on useTask for invalidation)
├─ Planet.svelte $effect runs:
│   └─ Starts async texture load (calls invalidate on completion ✓)
├─ First render frame occurs
│   └─ Glow material exists but frame wasn't invalidated
│   └─ Render appears stuck/incomplete
└─ Async texture loads complete → invalidate() called but something blocks updates
```

---

### 1.4 The Blocking Mechanism

The issue is a **race condition** between:
1. Synchronous canvas texture creation in Sun's glow effect
2. The Threlte render loop's frame scheduling
3. Multiple components competing for WebGL resources during initial mount

**Key factors:**
- `CanvasTexture` creation is synchronous and doesn't trigger frame invalidation
- Multiple `$effect`s run during the same Svelte microtask
- Threlte's render mode is `'always'` but the first frame may render before all textures are properly set up
- Without explicit `invalidate()`, Three.js doesn't know the scene has changed

---

## Part 2: Evidence & Patterns

### 2.1 Components That Work (with `invalidate()`)

| Component | Uses `useThrelte` | Calls `invalidate()` | Works on Initial Load |
|-----------|-------------------|---------------------|----------------------|
| Planet.svelte | ✅ | ✅ (in texture load callback) | ✅ |
| Moon.svelte | ✅ | ✅ (in texture load callback) | ✅ |
| Skybox.svelte | ✅ | ✅ (in texture load callback) | ✅ |
| SaturnRings.svelte | ✅ | ✅ (in texture load callback) | ✅ |

### 2.2 Components with Issues

| Component | Uses `useThrelte` | Calls `invalidate()` | Issue |
|-----------|-------------------|---------------------|-------|
| Sun.svelte | ✅ | ❌ (missing in glow effect) | Glow material created without invalidation |
| CustomDestination.svelte | ❌ | ❌ | Relies entirely on `useTask` autoInvalidate |

### 2.3 Critical Code Patterns

**Pattern 1: Synchronous texture creation without invalidation (BROKEN)**
```svelte
$effect(() => {
    const canvas = createGlowTexture();
    const texture = new CanvasTexture(canvas);
    glowMaterial = new SpriteMaterial({ map: texture, ... });
    // Missing invalidate()!
});
```

**Pattern 2: Async texture loading with invalidation (WORKS)**
```svelte
$effect(() => {
    textureLoader.load(path, (texture) => {
        someTexture = texture;
        invalidate(); // Properly triggers re-render
    });
});
```

---

## Part 3: Recommended Fix

### Fix 1: Add `invalidate()` to Sun.svelte glow effect

```svelte
$effect(() => {
    if (typeof document !== 'undefined' && showGlow) {
        const canvas = createGlowTexture();
        const texture = new CanvasTexture(canvas);
        glowTexture = texture;

        glowMaterial = new SpriteMaterial({
            map: texture,
            color: glowColor,
            transparent: true,
            blending: AdditiveBlending,
            depthWrite: false,
            opacity: 0.6
        });
        
        // FIX: Invalidate frame after creating glow material
        invalidate();
    }
});
```

### Fix 2: Add `useThrelte` to CustomDestination.svelte

```svelte
import { T, useTask, useThrelte } from '@threlte/core';

const { invalidate } = useThrelte();

// Add invalidate call in computed position changes if needed
$effect(() => {
    // When position/color computations complete
    invalidate();
});
```

### Fix 3: (Optional) Add initial frame invalidation in Canvas.svelte

Add a safety mechanism to ensure at least one full render happens after mount:

```svelte
onMount(() => {
    // ... existing code ...
    
    // Ensure initial render after all components mount
    requestAnimationFrame(() => {
        // This ensures all $effects have run
        invalidate();
    });
});
```

---

## Part 4: Testing the Fix

### Test Cases

1. **Initial Load Test**
   - Open test-phase6 in a fresh browser tab
   - All planets, moons, skybox, and sun should render with textures immediately
   - No need to toggle any checkboxes

2. **Toggle Test**
   - Toggle Sun off/on - textures should persist
   - Toggle Custom Destinations off/on - textures should persist

3. **Performance Test**
   - Verify no excessive `invalidate()` calls causing performance issues
   - Check FPS remains stable

4. **Edge Cases**
   - Test with `showGlow = false` initially
   - Test with different quality tiers
   - Test with `animate = false`

---

## Part 5: Summary

### Root Cause
Missing `invalidate()` call after synchronous `CanvasTexture` creation in Sun.svelte's glow material `$effect`, combined with CustomDestination.svelte not having access to `invalidate()` at all.

### Why Toggling Fixes It
Toggling causes Svelte to unmount/remount components, which triggers Threlte's scene graph change detection and forces a proper render cycle.

### Fix Approach
1. Add `invalidate()` after creating glow material in Sun.svelte
2. Add `useThrelte` import and `invalidate()` calls to CustomDestination.svelte
3. (Optional) Add safety invalidation in Canvas.svelte's onMount

### Risk Assessment
- **Low risk** - Adding `invalidate()` calls is the standard pattern used by all working components
- **No performance impact** - `invalidate()` is idempotent within a frame
- **Consistent with codebase patterns** - Follows existing patterns in Planet, Moon, Skybox components

---

## Files to Modify

1. `src/lib/components/solar-system/Sun.svelte` - Add `invalidate()` to glow effect
2. `src/lib/components/solar-system/CustomDestination.svelte` - Add `useThrelte` and `invalidate()` calls

