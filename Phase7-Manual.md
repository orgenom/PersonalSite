# Phase 7: Camera & Navigation - Manual Testing Guide

This document provides instructions for manually testing the Phase 7 components of the 3D Solar System project.

## Quick Start

```bash
npm run dev
```

Navigate to: `http://localhost:5173/test-phase7`

---

## Components to Test

### 7.1 Camera Controller Component

**File:** `src/lib/components/solar-system/CameraController.svelte`

**What to verify:**
- [ ] Camera binds to spline path via scroll progress
- [ ] Camera smoothly interpolates between positions
- [ ] Camera updates FOV based on zoom level
- [ ] Camera respects the `smoothing` parameter

**Test steps:**
1. Drag the "Journey Progress" slider slowly from 0% to 100%
2. Verify camera moves smoothly through the solar system
3. Adjust the "Smoothing" slider - lower values should feel snappier
4. Enable "Debug Logging" to see camera state in console

---

### 7.2 Phase-Based Camera Behavior

**What to verify:**
- [ ] **LANDED_ORIGIN:** Close-up, slow orbit around planet
- [ ] **HEATING:** Camera pulls back slightly with shake
- [ ] **LIFTOFF:** Dramatic zoom out
- [ ] **CRUISE:** Wide view, follows rocket path
- [ ] **APPROACH:** Zooms back in toward destination
- [ ] **LANDING:** Close-up of destination planet
- [ ] **LANDED_DEST:** Close-up orbit, content visible

**Test steps:**
1. Use "Phase Quick Jump" buttons to test each phase
2. Verify camera behavior matches the expected behavior above
3. Check the "Current Phase" section shows correct phase
4. Observe zoom level changes in "Camera State" section

---

### 7.3 Theatrical Zoom Curves

**File:** `src/lib/utils/camera-utils.ts`

**What to verify:**
- [ ] **Heating:** Gentle zoom out with ease-in-out-cubic
- [ ] **Liftoff:** Fast exponential zoom out (dramatic pullback)
- [ ] **Approach:** Smooth zoom in with ease-in-out-quintic
- [ ] **Landing:** Zoom with slight overshoot (ease-out-back)

**Zoom Levels by Phase:**

| Phase | Start Zoom | End Zoom | Easing |
|-------|------------|----------|--------|
| LANDED_ORIGIN | 1.0 | 1.0 | None |
| HEATING | 1.0 | 1.5 | ease-in-out-cubic |
| LIFTOFF | 1.5 | 10.0 | ease-out-expo |
| CRUISE | 10.0 | 10.0 | None |
| APPROACH | 10.0 | 2.0 | ease-in-out-quint |
| LANDING | 2.0 | 1.0 | ease-out-back |
| LANDED_DEST | 1.0 | 1.0 | None |

**Test steps:**
1. Enable auto-scroll at slow speed (0.02-0.05)
2. Watch the "Zoom Level" value in Camera State section
3. Verify zoom transitions feel cinematic, not linear
4. Liftoff should feel dramatic (fast zoom out)
5. Landing should have slight "settle" effect

---

### 7.4 Camera Shake (Heating Phase)

**File:** `src/lib/utils/camera-utils.ts` (getCameraShakeOffset function)

**What to verify:**
- [ ] Shake only occurs during HEATING phase
- [ ] Shake intensity ramps up as heating progresses
- [ ] Shake uses noise (not random) for smooth motion
- [ ] Shake stops immediately at LIFTOFF
- [ ] "Enable Camera Shake" toggle works

**Test steps:**
1. Jump to "Heating" phase using quick jump button
2. Verify camera has subtle shake/vibration
3. Drag progress slider through heating phase - shake should increase
4. Watch "Shake Intensity" value increase during heating
5. Verify shake stops at liftoff (jump to "Liftoff")
6. Toggle "Enable Camera Shake" off - shake should stop

---

## Journey Route Test

Test the full journey through all planets:

| Progress | Planet | Section | Expected Behavior |
|----------|--------|---------|-------------------|
| 0% | Earth | About | Close-up orbit around Earth |
| 4% | Earth | - | Heating with shake |
| 6% | Earth | - | Liftoff zoom out |
| 12% | - | - | Cruising toward Mars |
| 20% | Mars | - | Approaching Mars |
| 24% | Mars | - | Landing on Mars |
| 26% | Mars | Projects | Close-up orbit around Mars |
| 50% | Jupiter | Skills | Close-up orbit around Jupiter |
| 75% | Saturn | Contact | Close-up orbit around Saturn |

---

## Performance Testing

### Target Performance

| Tier   | Expected FPS |
|--------|--------------|
| Low    | 60           |
| Medium | 50-60        |
| High   | 40-60        |

### Performance Checks
1. Monitor FPS during auto-scroll
2. FPS should remain stable across all phases
3. Camera transitions should not cause frame drops
4. Test with debug logging enabled (minor impact expected)

---

## Visual Quality Checks

### Camera Movement
1. Camera should never "snap" to positions
2. Smooth interpolation between all states
3. No jitter during static phases (LANDED, CRUISE)
4. Natural-feeling orbital motion in LANDED phases

### FOV Changes
1. FOV should narrow when zoomed in (telephoto effect)
2. FOV should widen when zoomed out (wide angle)
3. FOV transitions should be smooth, not jarring

---

## Interaction Tests

### Scroll Progress Slider
- [ ] Dragging slider updates camera position
- [ ] Releasing slider maintains smooth interpolation
- [ ] Slider disabled during auto-scroll

### Auto-Scroll
- [ ] Auto-scroll loops from 1.0 back to 0.0
- [ ] Speed slider adjusts scroll rate
- [ ] Stopping auto-scroll maintains current position

### Phase Quick Jump
- [ ] Each button jumps to correct phase
- [ ] Camera smoothly transitions to new position
- [ ] Phase badge updates correctly

---

## Debug Features

### Camera Debug Logging
When enabled, logs to console every ~1 second:
```
Camera State: {
  phase: "CRUISE",
  phaseProgress: "0.45",
  zoom: "10.00",
  shake: "0.000",
  fov: "19.0"
}
```

### Shake Intensity Display
- Shows current shake intensity as percentage
- 0% during non-heating phases
- Ramps up during heating (0-3%)

---

## Known Limitations

1. **Orbit animation in LANDED phases:** Simple circular orbit, not physics-based
2. **Camera path:** Follows spline, may have slight variations from exact rocket position
3. **FOV limits:** Clamped between 20° and 90° for usability
4. **Shake algorithm:** Simplified Perlin noise, not full simplex noise

---

## Utility Functions

### camera-utils.ts exports:
- `getCameraShakeOffset(time, intensity, frequency)` - Noise-based shake
- `getTheatricalZoom(phase, phaseProgress)` - Phase-based zoom
- `getCameraOffsetConfig(phase, time)` - Camera offset configuration
- `smoothDamp(current, target, smoothing, deltaTime)` - Smooth interpolation
- `getFovForZoom(zoomLevel, baseFov)` - FOV calculation
- `easeInOutCubic(t)`, `easeOutExpo(t)`, etc. - Easing functions

---

## Sign-off

| Component | Tester | Date | Status |
|-----------|--------|------|--------|
| CameraController |  |  |  |
| Phase Behavior |  |  |  |
| Theatrical Zoom |  |  |  |
| Camera Shake |  |  |  |
