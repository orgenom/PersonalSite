# Phase 5: Space Environment - Manual Testing Guide

This document provides instructions for manually testing the Phase 5 components of the 3D Solar System project.

## Quick Start

```bash
npm run dev
```

Navigate to: `http://localhost:5173/test-phase5`

---

## Components to Test

### 5.1 Skybox Component

**File:** `src/lib/components/solar-system/Skybox.svelte`

**What to verify:**
- [ ] Milky Way texture loads and displays correctly
- [ ] Skybox renders behind all other objects (depthWrite: false)
- [ ] Skybox sphere is large enough to encompass the scene
- [ ] Subtle rotation animation works (when enabled)
- [ ] No visible seams or artifacts in the texture

**Test steps:**
1. Load the test page
2. Verify the Milky Way background is visible
3. Toggle "Skybox (Milky Way)" checkbox off/on
4. Zoom camera out to maximum distance - skybox should still be visible
5. Check for any texture loading errors in console

### 5.2 Starfield Component

**File:** `src/lib/components/solar-system/Starfield.svelte`

**What to verify:**
- [ ] Stars render as points distributed in a sphere
- [ ] Star sizes vary (0.5-2.0 base range)
- [ ] Star colors vary (white, blue-white, yellow, orange)
- [ ] Twinkle animation works (opacity variation)
- [ ] Star count adapts to device profile
- [ ] Performance is acceptable at different counts

**Test steps:**
1. Toggle "Starfield" checkbox off/on
2. Observe star twinkle effect (subtle brightness variation)
3. Change quality tier (Low/Med/High) and verify star count changes:
   - Low: 500 stars
   - Medium: 2000 stars
   - High: 8000 stars
4. Use "Star Count Override" slider to test performance limits
5. Monitor FPS at 50K stars (target: still playable on high-end)

### 5.3 Sun Component

**File:** `src/lib/components/solar-system/Sun.svelte`

**What to verify:**
- [ ] Sun sphere renders at origin (0, 0, 0)
- [ ] Sun texture loads correctly
- [ ] Glow sprite (billboard) renders around sun
- [ ] PointLight illuminates scene
- [ ] Subtle pulse animation works
- [ ] Light intensity variation (subtle flickering)

**Test steps:**
1. Toggle "Sun (with glow)" checkbox off/on
2. Observe the glow halo around the sun
3. Check that objects are lit by the sun's PointLight
4. Verify grid helper receives light
5. Note subtle pulsing animation

### 5.4 Post-Processing: Bloom

**File:** `src/lib/components/solar-system/Scene.svelte`

**What to verify:**
- [ ] Bloom effect makes bright objects glow
- [ ] Bloom intensity can be adjusted
- [ ] Bloom threshold controls what glows
- [ ] Bloom can be disabled
- [ ] Performance impact is acceptable

**Test steps:**
1. Toggle "Bloom Effect" checkbox off/on
2. Observe difference in sun glow with/without bloom
3. Adjust "Intensity" slider (0.0 to 2.0)
4. Adjust "Threshold" slider (0.0 to 1.0)
5. Lower threshold should make more objects glow
6. Check FPS impact with bloom on vs off

### 5.5 Lens Flare (Future)

**File:** `src/lib/utils/lens-flare.ts`

The lens flare utility is implemented but not yet integrated into the test page. Integration will come when the camera controller is built (Phase 7).

**What to verify when integrated:**
- [ ] Lens flare appears when looking toward sun
- [ ] Multiple flare elements (main + secondary)
- [ ] Flare fades when sun is off-screen
- [ ] Respects device profile settings

---

## Performance Testing

### Target Performance
- **High-end:** 60 FPS with all effects
- **Medium:** 30+ FPS with bloom, 2K stars
- **Low-end:** 30+ FPS with minimal effects

### Test Matrix

| Tier | Stars | Bloom | Expected FPS |
|------|-------|-------|--------------|
| Low  | 500   | Off   | 60           |
| Low  | 500   | On    | 45-60        |
| Med  | 2000  | On    | 45-60        |
| High | 8000  | On    | 30-60        |
| High | 10000 | On    | 25-45        |

### Performance Checks
1. Monitor FPS counter in debug panel
2. Check "Stable" indicator (frame time variance)
3. Watch for dropped frames (FPS dips)
4. Test tier auto-adjustment by forcing low FPS

---

## Quality Tier Settings

### Low
- Star count: 500
- Texture resolution: 1k
- Shadows: Off
- Atmosphere: Off
- Antialiasing: Off
- Bloom: Off
- Asteroid count: 300
- Lens flare: Off

### Medium
- Star count: 2000
- Texture resolution: 2k
- Shadows: Off
- Atmosphere: On
- Antialiasing: Off
- Bloom: On
- Asteroid count: 1500
- Lens flare: On

### High
- Star count: 8000
- Texture resolution: 4k
- Shadows: On
- Atmosphere: On
- Antialiasing: On
- Bloom: On
- Asteroid count: 4000
- Lens flare: On

---

## Browser Testing

Test in the following browsers:
- [ ] Chrome (Windows/Mac)
- [ ] Firefox
- [ ] Safari (Mac)
- [ ] Edge

### Known Issues to Check
- WebGL context loss handling
- Texture loading failures
- Memory leaks (long running sessions)

---

## Accessibility Testing

### Reduced Motion
1. Enable "Reduce motion" in OS settings
2. Reload the test page
3. Verify:
   - [ ] Skybox rotation disabled
   - [ ] Star twinkle disabled
   - [ ] Sun pulse disabled
   - [ ] Bloom effects still work (not motion)

### Debug Panel
1. Toggle "Enable Animations" checkbox
2. Verify animations respect this setting

---

## Console Checks

Open browser DevTools and check for:
- [ ] No WebGL errors
- [ ] No texture loading failures (404s)
- [ ] No JavaScript errors
- [ ] Reasonable memory usage

---

## Asset Verification

Verify these textures load:
- `/textures/skybox/milky-way-4k.webp`
- `/textures/sun/2k/color.webp` (or 1k/4k based on tier)
- Lens flare textures (when integrated):
  - `/textures/sun/lensflare/lensflare0.webp`
  - `/textures/sun/lensflare/lensflare1.webp`
  - `/textures/sun/lensflare/lensflare2.webp`
  - `/textures/sun/lensflare/lensflare3.webp`

---

## Sign-off

| Component | Tester | Date | Status |
|-----------|--------|------|--------|
| Skybox    |        |      |        |
| Starfield |        |      |        |
| Sun       |        |      |        |
| Bloom     |        |      |        |
| Lens Flare|        |      | N/A (Phase 7) |
