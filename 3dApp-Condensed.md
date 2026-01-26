# 3D Solar System Scrollytelling — Reference Guide

> Condensed version of `3dApp.md`. See `3dApp-Skeleton.md` for implementation architecture.

---

## Why 3D Data, Not Images

Static images fail for 3D solar systems:
- **No parallax** — camera movement breaks illusion
- **Fixed lighting** — can't simulate phase changes (crescent Mars)
- **No motion** — planets orbit at different speeds

**Solution:** Use Keplerian orbital elements → calculate positions mathematically.

---

## Data Source: JPL Approximate Positions

NASA's simplified planetary data. ~100 lines to implement, works offline, accurate to <0.1°.

### The 6 Keplerian Elements

| Symbol | Name | Description |
|--------|------|-------------|
| $a$ | Semi-major axis | Orbit size (AU) |
| $e$ | Eccentricity | Orbit shape (0=circle) |
| $i$ | Inclination | Tilt vs ecliptic (deg) |
| $Ω$ | Long. Ascending Node | Orbit orientation |
| $ω$ | Arg. Perihelion | Ellipse orientation |
| $M_0$ | Mean Anomaly | Starting position |

### Conversion Algorithm

1. **Propagate time:** $M = M_0 + n(t - t_0)$
2. **Solve Kepler's eq:** $M = E - e \sin(E)$ (Newton-Raphson, 3-5 iterations)
3. **True anomaly:** $\nu = 2 \arctan\left(\sqrt{\frac{1+e}{1-e}} \tan\frac{E}{2}\right)$
4. **Distance:** $r = a(1 - e \cos E)$
5. **Rotate to 3D:** Apply $i$, $Ω$, $ω$ rotation matrices

---

## Scale Problem & Solution

Real scale: planets are invisible dots in vast empty space.

| Approach | Formula | Use Case |
|----------|---------|----------|
| **Log distances** | $d_{vis} = \log(AU + 1) × scale$ | Compress space |
| **Enlarged planets** | $r_{vis} = r_{real} × 1000$ | Make visible |
| **Hybrid** | Both above | Recommended |

**Technical:** Enable `logarithmicDepthBuffer` to prevent z-fighting.

---

## Scrollytelling Architecture

### Scroll → Camera Binding

```
Scroll Input → Lenis (smooth) → GSAP ScrollTrigger (scrub) → Progress (0-1)
                                                                   ↓
                                                          Camera on Spline
```

### Key Technologies

| Tool | Purpose |
|------|---------|
| **Lenis** | Normalizes scroll input, buttery smooth |
| **GSAP ScrollTrigger** | Maps scroll to animation progress |
| **CatmullRomCurve3** | Smooth rocket trajectory spline |

### Camera Control

```typescript
const position = curve.getPointAt(progress);    // Where camera is
const tangent = curve.getTangentAt(progress);   // Direction facing
camera.lookAt(position.add(tangent));           // Look forward
```

---

## Threlte 8 + Svelte 5 Key Concepts

### The `<T>` Component

Declarative Three.js wrapper:

```svelte
<T.Mesh position={[x, y, z]}>
  <T.SphereGeometry args={[radius]} />
  <T.MeshStandardMaterial color="blue" />
</T.Mesh>
```

### Svelte 5 Runes

| Rune | Use For |
|------|---------|
| `$state` | Mutable values (scrollProgress) |
| `$state.raw` | Three.js objects (avoid deep reactivity) |
| `$derived` | Computed values (planet positions from time) |
| `$effect` | Side effects (trigger animations) |

### Render Loop: `useTask`

Replaces `useFrame`. Allows explicit scheduling:

```typescript
useTask((delta) => { /* update logic */ }, { stage: 'simulation' });
```

---

## Visual Effects

### Atmosphere (Rayleigh Scattering)

Larger sphere around planet with custom shader → blue marble glow, sunset terminator.

### Starfield (InstancedMesh)

Single draw call for 5000+ stars:

```svelte
<T.InstancedMesh args={[geometry, material, 5000]} />
```

### Textures

- Use **WebP/KTX2** format (GPU compressed)
- Load with `useTexture` hook (async)

---

## Quick Reference: Math Formulas

**Mean Anomaly propagation:**
$$M = M_0 + n(t - t_0)$$

**Kepler's Equation:**
$$M = E - e \sin(E)$$

**True Anomaly:**
$$\nu = 2 \arctan\left(\sqrt{\frac{1+e}{1-e}} \tan\frac{E}{2}\right)$$

**Heliocentric Distance:**
$$r = a(1 - e \cos E)$$

**Cartesian Coordinates:**
$$x = r (\cos Ω \cos(ω+ν) - \sin Ω \sin(ω+ν) \cos i)$$
$$y = r (\sin Ω \cos(ω+ν) + \cos Ω \sin(ω+ν) \cos i)$$
$$z = r (\sin(ω+ν) \sin i)$$

---

## Resource Links

- [Threlte Docs](https://threlte.xyz)
- [Svelte 5 Docs](https://svelte.dev)
- [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/)
- [GSAP ScrollTrigger](https://gsap.com/docs/v3/Plugins/ScrollTrigger/)
- [Lenis](https://lenis.darkroom.engineering/)
