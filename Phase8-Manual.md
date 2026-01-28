# Phase 8: Rocket & Effects - Manual Testing Guide

This document provides instructions for manually testing the Phase 8 components of the 3D Solar System project.

## Quick Start

```bash
npm run dev
```

Navigate to: `http://localhost:5173/test-phase8`

---

## Components to Test

### 8.1 Rocket Component

**File:** `src/lib/components/solar-system/Rocket.svelte`

**What to verify:**
- [ ] Rocket geometry renders correctly:
  - [ ] Cone nose at top
  - [ ] Cylindrical body
  - [ ] Engine section (darker)
  - [ ] 4 fins evenly spaced
  - [ ] Porthole/window on body
- [ ] Rocket positioned on spline path
- [ ] Rocket orients to face travel direction
- [ ] Bank angle applied during turns
- [ ] Rocket scale slider works

**Test steps:**
1. Enable "Show Rocket" if not already on
2. Use "Phase Quick Jump" to go to "Cruise" phase
3. Verify rocket is visible and oriented along travel path
4. Enable auto-scroll and watch rocket follow the path
5. Adjust "Rocket Scale" slider and verify size changes

---

### 8.2 Heat Effect

**What to verify:**
- [ ] No heat during LANDED phases (silver color)
- [ ] Heat ramps up during HEATING phase (0% → 100%)
- [ ] Full heat during LIFTOFF (100%)
- [ ] Heat gradually cools during CRUISE
- [ ] Lower heat during APPROACH and LANDING
- [ ] Emissive color changes:
  - [ ] Silver (#c0c0c0) - cold
  - [ ] Orange (#ff6600) - warming
  - [ ] Red-orange (#ff3300) - hot
  - [ ] Red (#ff0000) - very hot
  - [ ] Light red (#ff6666) - near max
  - [ ] White-hot (#ffccaa) - maximum
- [ ] Heat glow point light visible under rocket

**Test steps:**
1. Jump to "Landed (Earth)" - rocket should be silver
2. Jump to "Heating" - watch heat bar increase
3. Observe "Heat Color" swatch change as heat increases
4. Jump to "Liftoff" - should be maximum heat
5. Jump to "Cruise" - heat should gradually decrease
6. Verify heat glow light illuminates nearby objects

---

### 8.3 Engine Glow / Exhaust

**What to verify:**
- [ ] Exhaust OFF during LANDED phases
- [ ] Exhaust FLICKERING during HEATING
- [ ] Exhaust FULL during LIFTOFF
- [ ] Exhaust BRIGHT during CRUISE
- [ ] Exhaust REDUCING during APPROACH
- [ ] Exhaust MINIMAL then OFF during LANDING
- [ ] Exhaust has three layers:
  - [ ] Outer red glow (largest, faint)
  - [ ] Main orange flame (medium)
  - [ ] Inner yellow-white core (smallest, brightest)
- [ ] Point light from engine illuminates surroundings

**Exhaust Intensity by Phase:**

| Phase | Intensity | Visual |
|-------|-----------|--------|
| LANDED_ORIGIN | 0% | Off |
| HEATING | 30-70% | Flickering |
| LIFTOFF | 100% | Full blast |
| CRUISE | 80% | Strong |
| APPROACH | 50% → 20% | Reducing |
| LANDING | 20% → 0% | Fading |
| LANDED_DEST | 0% | Off |

**Test steps:**
1. Jump to "Landed (Earth)" - no exhaust visible
2. Jump to "Heating" - exhaust should flicker
3. Jump to "Liftoff" - exhaust at full power
4. Jump to "Cruise" - steady exhaust
5. Jump to "Landing" - exhaust fades
6. Jump to "Landed (Mars)" - exhaust off

---

### 8.4 Launch/Landing Animations

**What to verify:**

**Liftoff Animation:**
- [ ] Rocket starts on planet surface
- [ ] During HEATING: slight hover and wobble
- [ ] During LIFTOFF: ascends from surface
- [ ] Rocket tilts toward travel direction
- [ ] Smooth transition to flight path

**Landing Animation:**
- [ ] Rocket approaches destination planet
- [ ] Rocket returns to upright orientation
- [ ] Rocket descends to planet surface
- [ ] Engine cuts off at touchdown

**Test steps:**
1. Set scroll to 0% - rocket on Earth surface
2. Slowly drag slider through 4% → 6% - watch liftoff
3. Set scroll to 24% - watch landing on Mars
4. Set scroll to 26% - rocket should be on Mars surface
5. Enable auto-scroll at slow speed to see full animation

---

## Journey Route Test

Test the rocket through all planets:

| Progress | Phase | Expected Rocket Behavior |
|----------|-------|--------------------------|
| 0% | LANDED | On Earth, silver, no exhaust |
| 4% | HEATING | Hovering, wobbling, heating up, flickering exhaust |
| 6% | LIFTOFF | Ascending, tilting, full heat, full exhaust |
| 12% | CRUISE | Following path, cooling, steady exhaust |
| 20% | APPROACH | Slowing, approaching Mars |
| 24% | LANDING | Descending, upright, fading exhaust |
| 26% | LANDED | On Mars, silver, no exhaust |
| 50% | CRUISE | Near Jupiter |
| 75% | CRUISE | Near Saturn |

---

## Performance Testing

### Target Performance

| Tier   | Expected FPS |
|--------|--------------|
| Low    | 60           |
| Medium | 55-60        |
| High   | 45-60        |

### Performance Checks
1. Monitor FPS during all phases
2. Exhaust effects should not cause frame drops
3. Heat glow lights should not impact performance significantly
4. Test with debug logging enabled (minor impact expected)

---

## Visual Quality Checks

### Rocket Geometry
1. Nose cone is smooth (16 segments)
2. Body cylinder is smooth (16 segments)
3. Fins are evenly spaced (90° apart)
4. Window/porthole visible on body
5. Engine section is darker than body

### Materials
1. Body has metallic appearance
2. Fins are slightly darker than body
3. Engine section is dark metallic
4. Window glows blue
5. Heat emissive looks like heated metal

### Lighting
1. Engine exhaust illuminates rocket underside
2. Heat glow visible on nearby objects
3. Sun illuminates rocket correctly
4. No harsh shadows on rocket

---

## Interaction Tests

### Show/Hide Rocket
- [ ] Toggle "Show Rocket" hides/shows rocket
- [ ] Hidden rocket removes all lights too

### Scale Adjustment
- [ ] Scale slider (0.5x to 3x) works
- [ ] Exhaust scales with rocket
- [ ] Fins scale proportionally

### Debug Mode
- [ ] "Debug Logging" logs state to console
- [ ] Logs include phase, position, heat, exhaust

---

## Known Limitations

1. **Rocket geometry:** Procedural, not detailed model
2. **Exhaust particles:** Sprite-based, not true particle system
3. **Heat effect:** Single emissive color, not gradient
4. **Surface landing:** Simplified, rocket may float slightly
5. **Orientation smoothing:** May have slight lag

---

## Rocket Specifications

### Geometry Dimensions (in scene units)
- **Nose cone:** Height 1.5, Radius 0.4
- **Body:** Height 3.0, Radius 0.4
- **Engine section:** Height 0.6, Radius 0.36-0.44
- **Fins:** Width 0.8, Height 1.2, Depth 0.1

### Heat Color Progression
| Intensity | Color | Hex |
|-----------|-------|-----|
| 0% | Silver | #c0c0c0 |
| 1-29% | Orange | #ff6600 |
| 30-59% | Red-Orange | #ff3300 |
| 60-79% | Red | #ff0000 |
| 80-94% | Light Red | #ff6666 |
| 95-100% | White-Hot | #ffccaa |

---

## Sign-off

| Component | Tester | Date | Status |
|-----------|--------|------|--------|
| Rocket Geometry |  |  |  |
| Heat Effect |  |  |  |
| Engine Exhaust |  |  |  |
| Launch Animation |  |  |  |
| Landing Animation |  |  |  |
