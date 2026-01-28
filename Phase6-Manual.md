# Phase 6: Celestial Bodies - Manual Testing Guide

This document provides instructions for manually testing the Phase 6 components of the 3D Solar System project.

## Quick Start

```bash
npm run dev
```

Navigate to: `http://localhost:5173/test-phase6`

---

## Components to Test

### 6.1 Planet Component

**File:** `src/lib/components/solar-system/Planet.svelte`

**What to verify:**
- [ ] All 8 planets render at correct orbital positions
- [ ] Planet textures load correctly (color maps)
- [ ] Earth has additional maps (normal, specular, clouds, night)
- [ ] Self-rotation animation works
- [ ] Axial tilt is applied correctly (visible on Saturn, Uranus)
- [ ] Click/hover events work
- [ ] Textures scale with quality tier (1k/2k/4k)

**Test steps:**
1. Toggle "Planets" checkbox to verify planets appear/disappear
2. Click "Earth" camera target - verify Earth renders with clouds
3. Click "Saturn" camera target - verify Saturn's axial tilt
4. Change quality tier and observe texture resolution changes
5. Hover over planets (should trigger hover callback)

### 6.2 Atmosphere Component

**File:** `src/lib/components/solar-system/Atmosphere.svelte`

**What to verify:**
- [ ] Fresnel edge glow effect visible around planets
- [ ] Atmosphere color matches planet-specific settings:
  - [ ] Earth: Blue (#87CEEB)
  - [ ] Mars: Red-orange (#D4A574)
  - [ ] Jupiter: Brown (#C4A77D)
  - [ ] Venus: Yellow (#E6C229)
- [ ] Atmosphere toggles with device profile
- [ ] Atmosphere respects axial tilt

**Test steps:**
1. Toggle "Atmospheres" checkbox
2. Zoom in on Earth - verify blue glow at edges
3. Zoom in on Mars - verify orange-ish haze
4. Set quality to "Low" - atmospheres should disable

### 6.3 Moon Component

**File:** `src/lib/components/solar-system/Moon.svelte`

**What to verify:**
- [ ] Moons render near their parent planets
- [ ] Luna visible near Earth
- [ ] Phobos and Deimos visible near Mars
- [ ] Galilean moons visible around Jupiter (Io, Europa, Ganymede, Callisto)
- [ ] Saturn's major moons visible (Titan, Enceladus, etc.)
- [ ] Moons orbit their parent (position changes with simulation time)
- [ ] Moon textures load correctly

**Test steps:**
1. Toggle "Moons" checkbox
2. Focus camera on Earth - verify Luna is visible
3. Focus camera on Jupiter - verify 4 Galilean moons
4. Focus camera on Saturn - verify multiple moons
5. Wait and observe moons changing position (orbital motion)

### 6.4 Saturn Rings Component

**File:** `src/lib/components/solar-system/SaturnRings.svelte`

**What to verify:**
- [ ] Rings render around Saturn
- [ ] Rings have correct inner/outer radius ratio
- [ ] Ring texture (color + alpha) loads correctly
- [ ] Rings are transparent (see through gaps)
- [ ] Rings match Saturn's axial tilt (26.73°)
- [ ] DoubleSide rendering (visible from both sides)

**Test steps:**
1. Focus camera on Saturn
2. Verify rings are visible and tilted
3. Orbit camera around Saturn - rings should be visible from all angles
4. Check for proper transparency in ring gaps

### 6.5 Asteroid Belt Component

**File:** `src/lib/components/solar-system/AsteroidBelt.svelte`

**What to verify:**
- [ ] Asteroid belt visible between Mars and Jupiter orbits
- [ ] Asteroids distributed in a torus shape
- [ ] Random sizes and rotations on asteroids
- [ ] Belt rotates slowly (individual asteroids orbit)
- [ ] Count scales with device profile:
  - [ ] Low: 300 asteroids
  - [ ] Medium: 1500 asteroids
  - [ ] High: 4000 asteroids
- [ ] Performance acceptable at high counts

**Test steps:**
1. Toggle "Asteroid Belt" checkbox
2. Position camera to see belt from above (overview)
3. Change quality tier and observe count changes
4. Monitor FPS - should stay above 30 even with high asteroid count
5. Wait and observe belt rotation animation

### 6.6 Orbit Path Component

**File:** `src/lib/components/solar-system/OrbitPath.svelte`

**What to verify:**
- [ ] Dashed elliptical lines visible for each planet
- [ ] Orbits are correctly shaped (ellipses, not circles)
- [ ] Orbit paths match actual planet positions
- [ ] Subtle styling (not too bright, dashed)
- [ ] Toggle visibility works

**Test steps:**
1. Toggle "Orbit Paths" checkbox
2. View from above (overview) - verify elliptical shapes
3. Verify planets are ON their orbit paths
4. Check that orbits fade appropriately (not too prominent)

### 6.7 Custom Destination Component

**File:** `src/lib/components/solar-system/CustomDestination.svelte`

**What to verify:**
- [ ] **Portal type:** Torus with glow + PointLight
  - [ ] LinkedIn portal visible
  - [ ] GitHub portal visible
- [ ] **Station type:** Cylinder with solar panels
  - [ ] Blog station orbiting Earth
  - [ ] Resume station orbiting Saturn
- [ ] **Asteroid type:** Low-poly rock shape
  - [ ] Featured project asteroid in belt
- [ ] Rotation animation on all types
- [ ] Pulse effect on emissive portals
- [ ] Click events trigger callback

**Test steps:**
1. Toggle "Custom Destinations" checkbox
2. Find the two portal destinations (fixed positions)
3. Focus on Earth - find the blog station in orbit
4. Focus on Saturn - find the resume station
5. Look in asteroid belt for the project asteroid
6. Click on each destination type

---

## Performance Testing

### Target Performance

| Tier   | Asteroids | Expected FPS |
|--------|-----------|--------------|
| Low    | 300       | 60           |
| Medium | 1500      | 45-60        |
| High   | 4000      | 30-50        |

### Performance Checks
1. Monitor FPS in debug panel
2. Change between quality tiers
3. Toggle asteroid belt on/off to measure impact
4. Toggle moons on/off (many small objects)
5. Profile memory usage in DevTools

---

## Visual Quality Checks

### Texture Resolution Test
1. Set tier to "Low" - verify 1k textures load
2. Set tier to "Medium" - verify 2k textures
3. Set tier to "High" - verify 4k textures
4. Check Earth specifically (has most texture types)

### Lighting Test
1. Sun should illuminate all planets from center
2. Dark side of planets should be very dark
3. Atmospheres should glow at limb (edge)
4. No harsh shadows (space is black)

---

## Camera Target Tests

Test each camera target:
- [ ] Overview - sees entire inner solar system
- [ ] Earth - close up of Earth + Luna + blog station
- [ ] Mars - close up of Mars + Phobos/Deimos
- [ ] Jupiter - close up with 4 moons visible
- [ ] Saturn - close up with rings and moons

---

## Interaction Tests

### Click Events
- [ ] Click on a planet - should log to console / update selectedPlanet
- [ ] Click on a custom destination - should log destination info

### Hover Events
- [ ] Hover over planet - should trigger callback (no visual feedback yet)
- [ ] Hover over custom destination - should scale up slightly

---

## Asset Verification

Textures that should load:

**Planets:**
- `/textures/planets/{earth,mars,jupiter,saturn,...}/{1k,2k,4k}/color.webp`
- `/textures/planets/earth/{res}/normal.webp` (Earth only)
- `/textures/planets/earth/{res}/specular.webp` (Earth only)
- `/textures/planets/earth/{res}/clouds.webp` (Earth only)

**Saturn Rings:**
- `/textures/planets/saturn/rings/color.webp`
- `/textures/planets/saturn/rings/{1k,2k,4k}/alpha.webp`

**Moons:**
- `/textures/moons/{luna,phobos,io,titan,...}/{1k}/color.webp`

---

## Known Limitations

1. **Moon orbital motion** - Simplified circular approximation, not true Keplerian
2. **Atmosphere shader** - Basic Fresnel, not volumetric scattering
3. **Saturn rings** - 2D texture, not 3D particle system
4. **Asteroid belt** - InstancedMesh, all same geometry

---

## Sign-off

| Component | Tester | Date | Status |
|-----------|--------|------|--------|
| Planet |  |  |  |
| Atmosphere |  |  |  |
| Moon |  |  |  |
| SaturnRings |  |  |  |
| AsteroidBelt |  |  |  |
| OrbitPath |  |  |  |
| CustomDestination |  |  |  |
