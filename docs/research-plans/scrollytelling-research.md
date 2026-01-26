# Scrollytelling Solutions Research for 3D Solar System App

## Part 1: Research Framework

### 1. Research Question

**How can we implement smooth, scroll-controlled camera movement along a spline in a 3D solar system app, with context-switch animations (rocket takeoff/landing) at specific scroll positions, using Svelte 5 and Threlte?**

---

### 2. Competitive Research: Solutions Analysis

#### 2.1 GSAP ScrollTrigger

| Aspect | Details |
|--------|---------|
| **Pricing** | ✅ **100% FREE** (as of 2024, thanks to Webflow acquisition) |
| **Bundle Size** | ~60KB minified (core), +22KB for ScrollTrigger plugin |
| **Svelte 5 Compatibility** | ✅ Framework-agnostic, works with any JS framework |
| **Key Features** | Scrub (smooth interpolation), snap to labels, pin elements, timeline integration |

**Pros:**
- Industry standard, battle-tested for 15+ years
- Excellent `scrub` option with configurable smoothing delay (e.g., `scrub: 0.5` = 500ms to catch up)
- `snap` to labels for discrete "stops" at planets
- Works with any animation target (including Three.js objects via callbacks)
- Extensive documentation and community support
- Now completely free (was previously $150/year for some plugins)

**Cons:**
- Imperative API (not declarative like Svelte)
- Must manually wire up to Threlte/Three.js objects
- No visual editor for keyframes

**Key Code Pattern for 3D:**
```javascript
gsap.timeline({
  scrollTrigger: {
    trigger: '.container',
    start: 'top top',
    end: '+=5000',
    scrub: 1, // 1 second smoothing
    snap: {
      snapTo: 'labels',
      duration: { min: 0.2, max: 3 },
      ease: 'power1.inOut'
    }
  }
})
.addLabel('earth')
.to(camera.position, { x: 0, y: 0, z: 10 })
.addLabel('mars')
.to(camera.position, { x: 50, y: 0, z: 10 })
```

---

#### 2.2 svelte-scroller

| Aspect | Details |
|--------|---------|
| **Pricing** | ✅ Free (MIT/LIL license) |
| **Bundle Size** | ~3KB (very lightweight) |
| **Svelte 5 Compatibility** | ⚠️ **Unknown** - Uses Svelte 3 slot API, may need migration |
| **Maintainer** | Official Sveltejs organization |

**Pros:**
- Svelte-native, uses slots for background/foreground
- Provides `index`, `offset`, `progress` bindings
- Very simple API
- Tiny bundle size

**Cons:**
- Designed for **2D scrollytelling** (text over sticky background)
- No built-in smooth interpolation (discrete index changes)
- No spline/path support
- May not work with Svelte 5 without updates (last commit was 2+ years ago)
- Not designed for 3D camera control

**Verdict:** ❌ Not suitable for 3D camera spline control. Best for traditional journalism-style scrollytelling with text sections.

---

#### 2.3 Native Svelte 5 Scroll Binding

| Aspect | Details |
|--------|---------|
| **Pricing** | ✅ Free (built into Svelte) |
| **Bundle Size** | 0KB additional |
| **Svelte 5 Compatibility** | ✅ First-class support with new `svelte/reactivity/window` module |

**Two Approaches in Svelte 5:**

**A) Classic binding:**
```svelte
<svelte:window bind:scrollY={y} />
```

**B) New Svelte 5 reactive module:**
```javascript
import { scrollY } from 'svelte/reactivity/window';

$effect(() => {
  const progress = scrollY.current / maxScroll;
  // Update camera position on spline
  camera.position.copy(spline.getPointAt(progress));
});
```

**Pros:**
- Zero additional dependencies
- Full Svelte 5 runes integration
- Direct reactive binding to scroll position
- Can calculate normalized progress (0-1) easily

**Cons:**
- No built-in smoothing/interpolation (raw scroll values = jerky on trackpads)
- Must implement your own lerping/easing
- No snap-to-section support
- No timeline/keyframe concept

**Custom Smoothing Required:**
```javascript
let targetProgress = $state(0);
let currentProgress = $state(0);

$effect(() => {
  targetProgress = scrollY.current / maxScroll;
});

// In animation loop:
function animate() {
  currentProgress = lerp(currentProgress, targetProgress, 0.1);
  camera.position.copy(spline.getPointAt(currentProgress));
  requestAnimationFrame(animate);
}
```

---

#### 2.4 Lenis Smooth Scroll

| Aspect | Details |
|--------|---------|
| **Pricing** | ✅ Free (MIT license) |
| **Bundle Size** | ~15KB minified + gzipped |
| **Svelte 5 Compatibility** | ✅ Framework-agnostic, no Svelte-specific wrapper yet |
| **Maintainer** | Darkroom Engineering (creators of many award-winning WebGL sites) |

**Pros:**
- **Built specifically for WebGL/3D synchronization** (original purpose!)
- Smooths scroll position, eliminating trackpad jank
- Excellent GSAP ScrollTrigger integration
- Used by top creative agencies

**Cons:**
- Adds another layer between native scroll and your app
- Needs manual integration with Svelte (no official wrapper)
- Hijacks native scroll behavior (accessibility concern for some users)

**Key Integration Pattern (with GSAP):**
```javascript
const lenis = new Lenis();

lenis.on('scroll', ScrollTrigger.update);

gsap.ticker.add((time) => {
  lenis.raf(time * 1000);
});

gsap.ticker.lagSmoothing(0);
```

**Why Lenis Exists (from their manifesto):**
> "WebGL and the DOM don't play nicely together when you're scrolling... Lenis came in as the referee, letting us manage the scroll position smoothly and precisely, so WebGL and the DOM can finally share the spotlight."

---

#### 2.5 Theatre.js

| Aspect | Details |
|--------|---------|
| **Pricing** | ✅ Free (Apache 2.0 license) |
| **Bundle Size** | ~150KB (@theatre/core) + ~200KB (@theatre/studio - dev only) |
| **Svelte 5 Compatibility** | ⚠️ Official wrapper for React Three Fiber only, no Svelte wrapper |
| **Best For** | Complex cinematic sequences with visual keyframe editing |

**Pros:**
- **Visual timeline editor** for keyframing
- Can export animations and play without studio in production
- Native Three.js/R3F integration via `@theatre/r3f`
- Scroll-linked playback possible
- Designed for "cinematic" sequences (perfect for rocket animations)

**Cons:**
- Large bundle size
- React Three Fiber focus (no Svelte/Threlte integration)
- Steeper learning curve
- Would need custom wrapper for Threlte

**Supported R3F Object Types:**
- group, mesh, spotLight, directionalLight, pointLight
- perspectiveCamera, orthographicCamera

**Verdict:** Powerful but requires significant custom integration work for Svelte/Threlte.

---

### 3. First Principles Analysis

**Core Requirements:**

| Requirement | Technical Need |
|-------------|----------------|
| Scroll controls camera on spline | Need normalized scroll progress (0-1) mapped to `CatmullRomCurve3.getPointAt(t)` |
| Smooth interpolation | Need lerping between raw scroll and applied position |
| Context-switch animations | Need triggers at specific progress points that fire one-shot animations |
| No jerky discrete steps | Need continuous interpolation, not "snap to index" |

**The Interpolation Problem:**
- Native scroll events are discrete and can jump (especially on trackpad momentum)
- Need to **decouple** scroll position from camera position
- Camera should "chase" the scroll target with easing

**The Context-Switch Problem:**
- At progress = 0.3 (Earth), trigger rocket takeoff
- At progress = 0.35, trigger rocket landing on Mars
- These are **one-shot** animations, not scrubbed
- Need a state machine or event system

---

## Recommendation Summary

| Solution | Best For | Smooth? | 3D Ready? | Svelte 5? | Complexity |
|----------|----------|---------|-----------|-----------|------------|
| **GSAP ScrollTrigger** | Scroll-linked 3D | ✅ Yes | ✅ Yes | ✅ Yes | Medium |
| **Lenis + GSAP** | Best smoothing | ✅✅ Yes | ✅ Yes | ✅ Yes | Medium |
| **Native Svelte 5** | Simple cases | ❌ DIY | ✅ Yes | ✅ Yes | Low |
| **svelte-scroller** | 2D storytelling | ❌ No | ❌ No | ⚠️ Maybe | Low |
| **Theatre.js** | Visual editing | ✅ Yes | ✅ React | ❌ No wrapper | High |

---

## Awaiting User Approval

**Questions before proceeding to Part 2 (Roadmap):**

1. Is the research question accurate? Should we refine the scope?
2. Are there any other solutions you'd like me to investigate?
3. What's your preference on bundle size vs. features tradeoff?
4. Do you need the visual keyframe editor (Theatre.js) or can animations be code-defined?
5. How critical is accessibility (reduced-motion preferences)?

Please confirm or provide feedback so I can proceed with defining the MVP and creating a detailed roadmap.
