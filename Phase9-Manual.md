# Phase 9: Easter Eggs - Manual Testing Guide

This document provides instructions for manually testing the Phase 9 components of the 3D Solar System project.

## Quick Start

```bash
npm run dev
```

Navigate to: `http://localhost:5173/test-phase9`

---

## Components to Test

### 9.1 Easter Eggs Container

**File:** `src/lib/components/solar-system/EasterEggs.svelte`

**What to verify:**
- [ ] Component renders without errors
- [ ] Visibility logic based on journey progress works
- [ ] All three easter eggs (ISS, Voyager, Comet) can appear

---

### 9.2 ISS (International Space Station)

**What to verify:**
- [ ] ISS visible when near Earth (0-25% progress)
- [ ] ISS NOT visible during cruise phase
- [ ] ISS orbits around Earth
- [ ] ISS geometry is recognizable:
  - [ ] Main truss (horizontal beam)
  - [ ] Solar panel arrays (4 pairs, blue)
  - [ ] Pressurized modules (white cylinders)
  - [ ] Radiator panels (white)
- [ ] ISS has a subtle light

**Test steps:**
1. Set progress to 5% - ISS should be visible
2. Watch ISS orbit around Earth
3. Set progress to 20% (LIFTOFF phase) - ISS should still be visible
4. Set progress to 30% (CRUISE) - ISS should disappear
5. Verify ISS geometry looks like a space station

**Expected visibility:**

| Progress | Phase | ISS Visible |
|----------|-------|-------------|
| 0-10% | LANDED_ORIGIN | Yes |
| 10-20% | HEATING | Yes |
| 20-25% | LIFTOFF | Yes |
| 25%+ | CRUISE+ | No |

---

### 9.3 Voyager Probe

**What to verify:**
- [ ] Voyager visible during Jupiter-Saturn cruise (45-80% progress)
- [ ] Voyager positioned beyond Jupiter
- [ ] Voyager geometry is recognizable:
  - [ ] Main bus (tan/gold body)
  - [ ] High-gain antenna (large white dish)
  - [ ] RTG booms (dark cylinders on arms)
  - [ ] Science boom (thin pole)
  - [ ] Golden Record disc
- [ ] Voyager points toward the sun (antenna orientation)

**Test steps:**
1. Set progress to 40% - Voyager should NOT be visible
2. Set progress to 55% - Voyager should be visible near Jupiter
3. Set progress to 70% - Voyager should still be visible
4. Set progress to 85% - Voyager should disappear
5. Verify Voyager geometry looks like the probe

**Expected visibility:**

| Progress | Voyager Visible |
|----------|-----------------|
| 0-45% | No |
| 45-80% | Yes |
| 80%+ | No |

---

### 9.4 Comet

**What to verify:**
- [ ] Comet appears randomly during journey
- [ ] Comet has nucleus (dark rocky core)
- [ ] Comet has coma (blue glow around nucleus)
- [ ] Comet has ion tail (blue, points away from sun)
- [ ] Comet has dust tail (yellowish, slightly offset)
- [ ] Comet has point light glow
- [ ] Comet disappears after a short time

**Test steps:**
1. Enable auto-scroll and wait for comet to appear
2. Comet should appear randomly (may take some time)
3. When visible, verify tail points away from sun (center)
4. Comet should fade/disappear after traveling part of its orbit

**Comet components:**

| Part | Color | Description |
|------|-------|-------------|
| Nucleus | Dark gray | Rocky icosahedron |
| Coma | Light blue | Glowing sprite around nucleus |
| Ion Tail | Blue | Straight, points away from sun |
| Dust Tail | Yellow | Curved, offset from ion tail |

---

## Visual Quality Checks

### ISS Geometry
1. Main truss is horizontal (4 units long)
2. Solar panels are blue and reflective
3. Modules are white cylinders
4. Radiator panels are white rectangles
5. Overall scale is small relative to Earth

### Voyager Geometry
1. Main bus has golden/tan color
2. Dish antenna is large and white
3. RTG booms extend from sides (dark)
4. Golden Record is visible on top
5. Science boom extends behind

### Comet Effects
1. Nucleus looks like a dark rock
2. Coma has soft blue glow
3. Tails extend outward from sun
4. Ion tail is narrower and bluer
5. Dust tail is wider and yellower

---

## Interaction Tests

### Progress Slider
- [ ] Sliding progress changes easter egg visibility
- [ ] ISS appears/disappears at correct thresholds
- [ ] Voyager appears/disappears at correct thresholds

### Quick Jump Buttons
- [ ] "Near Earth" shows ISS
- [ ] "Jupiter cruise" shows Voyager
- [ ] Other jumps hide both (except comet)

### Auto Scroll
- [ ] Auto scroll moves through journey
- [ ] Easter eggs appear/disappear at correct times
- [ ] Comet may randomly appear

---

## Performance Testing

### Target Performance

| Tier | Expected FPS |
|------|--------------|
| Low | 55-60 |
| Medium | 55-60 |
| High | 50-60 |

### Performance Checks
1. ISS orbit animation should be smooth
2. Comet tails should not cause frame drops
3. Voyager with planets should maintain 60fps

---

## Known Limitations

1. **ISS geometry:** Simplified boxes, not detailed model
2. **Voyager geometry:** Simplified, missing some details
3. **Comet:** Sprite-based tails, not particle systems
4. **Random comet:** May take time to appear (low probability)
5. **Visibility zones:** Hard cutoffs, no fade transitions

---

## Easter Egg Specifications

### ISS Dimensions (in scene units, scaled 0.3x)
- **Main truss:** 4 x 0.2 x 0.2
- **Solar panels:** 0.5 x 0.02 x 1.2 each
- **Modules:** Radius 0.15, Height 0.8
- **Orbit radius:** 1.05x Earth radius

### Voyager Dimensions (in scene units, scaled 1.5x)
- **Main bus:** 0.5 x 0.3 x 0.4
- **Antenna dish:** Radius 0.8, Height 0.3
- **RTG booms:** Length 0.8, Radius 0.02
- **Golden Record:** Radius 0.15

### Comet Parameters
- **Orbit radius:** 400 units
- **Orbit eccentricity:** 0.7 (elliptical)
- **Nucleus radius:** 2 units
- **Coma size:** 15 x 15
- **Ion tail:** 8 x 60
- **Dust tail:** 12 x 50

---

## Sign-off

| Component | Tester | Date | Status |
|-----------|--------|------|--------|
| ISS Near Earth | | | |
| Voyager Probe | | | |
| Comet | | | |
| Visibility Logic | | | |
