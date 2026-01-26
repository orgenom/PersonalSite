# Research Plan: Solar System Data Sources for Scrollytelling Visualization

## 1) Research Question
**How can we access planetary orbital data for a scrollytelling web visualization where Earth and a few other planets need to be positioned approximately correctly, without requiring real-time accuracy?**

---

## 2) Competitive Research: Data Sources Comparison

### Source 1: NASA JPL Horizons API ⭐ RECOMMENDED FOR PRECISION

| Attribute | Details |
|-----------|---------|
| **URL** | https://ssd.jpl.nasa.gov/api/horizons.api |
| **Documentation** | https://ssd-api.jpl.nasa.gov/doc/horizons.html |
| **Data Format** | Keplerian elements OR Cartesian coordinates (you choose via `EPHEM_TYPE`) |
| **Access Method** | REST API with URL parameters |
| **Example Query** | `https://ssd.jpl.nasa.gov/api/horizons.api?format=json&COMMAND='499'&EPHEM_TYPE='ELEMENTS'` |
| **License** | Public domain (NASA data) - free for any use |
| **Ease of Integration** | ⚠️ MEDIUM - API is powerful but complex; requires understanding of astronomical parameters |

**Key Parameters:**
- `COMMAND`: Target body (e.g., '499' for Mars, '599' for Jupiter)
- `EPHEM_TYPE`: 'OBSERVER', 'VECTORS', 'ELEMENTS' (choose ELEMENTS for Keplerian)
- `CENTER`: Origin point (e.g., '@sun' for heliocentric)
- `START_TIME`/`STOP_TIME`: Date range

**Pros:**
- Official NASA source with highest accuracy
- Can get data for any date/time
- Supports JSON output
- No API key required

**Cons:**
- Complex API with many parameters
- Requires converting Keplerian elements to XYZ positions
- Overkill for artistic visualization

---

### Source 2: JPL Approximate Planetary Positions ⭐⭐ BEST FOR YOUR USE CASE

| Attribute | Details |
|-----------|---------|
| **URL** | https://ssd.jpl.nasa.gov/planets/approx_pos.html |
| **Data Format** | Pre-computed Keplerian elements with rates (static table) |
| **Access Method** | Copy constants directly into your code |
| **License** | Public domain (NASA) |
| **Ease of Integration** | ✅ EASY - just copy the constants and implement the formulas |

**Complete Keplerian Elements (1800 AD - 2050 AD):**
```javascript
// Units: a=AU, e=unitless, angles=degrees
// Format: [value, rate_per_century]
const orbitalElements = {
  mercury: { a: [0.38709927, 0.00000037], e: [0.20563593, 0.00001906], I: [7.00497902, -0.00594749], 
             L: [252.25032350, 149472.67411175], longPeri: [77.45779628, 0.16047689], longNode: [48.33076593, -0.12534081] },
  venus:   { a: [0.72333566, 0.00000390], e: [0.00677672, -0.00004107], I: [3.39467605, -0.00078890], 
             L: [181.97909950, 58517.81538729], longPeri: [131.60246718, 0.00268329], longNode: [76.67984255, -0.27769418] },
  earth:   { a: [1.00000261, 0.00000562], e: [0.01671123, -0.00004392], I: [-0.00001531, -0.01294668], 
             L: [100.46457166, 35999.37244981], longPeri: [102.93768193, 0.32327364], longNode: [0.0, 0.0] },
  mars:    { a: [1.52371034, 0.00001847], e: [0.09339410, 0.00007882], I: [1.84969142, -0.00813131], 
             L: [-4.55343205, 19140.30268499], longPeri: [-23.94362959, 0.44441088], longNode: [49.55953891, -0.29257343] },
  jupiter: { a: [5.20288700, -0.00011607], e: [0.04838624, -0.00013253], I: [1.30439695, -0.00183714], 
             L: [34.39644051, 3034.74612775], longPeri: [14.72847983, 0.21252668], longNode: [100.47390909, 0.20469106] },
  saturn:  { a: [9.53667594, -0.00125060], e: [0.05386179, -0.00050991], I: [2.48599187, 0.00193609], 
             L: [49.95424423, 1222.49362201], longPeri: [92.59887831, -0.41897216], longNode: [113.66242448, -0.28867794] },
  uranus:  { a: [19.18916464, -0.00196176], e: [0.04725744, -0.00004397], I: [0.77263783, -0.00242939], 
             L: [313.23810451, 428.48202785], longPeri: [170.95427630, 0.40805281], longNode: [74.01692503, 0.04240589] },
  neptune: { a: [30.06992276, 0.00026291], e: [0.00859048, 0.00005105], I: [1.77004347, 0.00035372], 
             L: [-55.12002969, 218.45945325], longPeri: [44.96476227, -0.32241464], longNode: [131.78422574, -0.00508664] }
};
```

**Accuracy (1800-2050 AD):**
| Planet | Longitude Error | Distance Error |
|--------|-----------------|----------------|
| Mercury | 15 arcsec | 1,000 km |
| Venus | 20 arcsec | 4,000 km |
| Earth | 20 arcsec | 6,000 km |
| Mars | 40 arcsec | 25,000 km |
| Jupiter | 400 arcsec (~0.1°) | 600,000 km |

**Pros:**
- Perfect accuracy for visualization (errors < 0.1°)
- Self-contained - no API calls needed
- NASA-provided formulas included
- Works for any date from 1800-2050

**Cons:**
- Requires implementing Kepler's equation solver (~20 lines of code)

---

### Source 3: Lazzaro83/Solar-System GitHub Dataset

| Attribute | Details |
|-----------|---------|
| **URL** | https://github.com/Lazzaro83/Solar-System |
| **Raw JSON** | https://raw.githubusercontent.com/Lazzaro83/Solar-System/master/planets.json |
| **Data Format** | Simple JSON with distance and velocity only |
| **License** | No explicit license (use with caution) |
| **Ease of Integration** | ✅ VERY EASY - direct JSON import |

**Sample data:**
```json
{
  "name": "Earth",
  "position": "3",
  "velocity": "29",
  "distance": "149",
  "description": "Earth is the third planet..."
}
```

**Pros:**
- Dead simple JSON structure
- Includes descriptions and image URLs

**Cons:**
- ❌ Only has average distance from Sun (not orbital positions)
- ❌ Cannot calculate where a planet IS at a given time
- ❌ No license specified
- Only good for static infographics, not orbital visualization

---

### Source 4: Le Système Solaire API

| Attribute | Details |
|-----------|---------|
| **URL** | https://api.le-systeme-solaire.net/rest/bodies/ |
| **Documentation** | https://api.le-systeme-solaire.net/en/ |
| **Data Format** | JSON with physical/orbital parameters |
| **Ease of Integration** | ✅ EASY - REST API |

**Pros:**
- Rich data including moons, dwarf planets
- Includes orbital parameters (semi-major axis, eccentricity, inclination)

**Cons:**
- ⚠️ robots.txt blocks automated fetching (may need manual fetch)
- Still need to implement Kepler math for positions

---

### Source 5: eleanorlutz/asteroids_atlas_of_space

| Attribute | Details |
|-----------|---------|
| **URL** | https://github.com/eleanorlutz/asteroids_atlas_of_space |
| **License** | GPL-3.0 |
| **Stars** | 1.3k |
| **Ease of Integration** | ⚠️ MEDIUM - Python workflow |

**Pros:**
- Beautiful example of solar system visualization
- Well-documented approach to querying NASA data

**Cons:**
- Python-based, needs adaptation for web
- GPL license requires derivative works to be open source

---

### Source 6: Minor Planet Center (MPC)

| Attribute | Details |
|-----------|---------|
| **URL** | https://www.minorplanetcenter.net/ |
| **Focus** | Asteroids and comets, NOT major planets |

**Not relevant** for your use case - focuses on minor bodies.

---

## 3) First Principles / Core Components

For a scrollytelling visualization showing planet positions, you need:

### A. Orbital Parameters (Keplerian Elements)
| Symbol | Name | Description |
|--------|------|-------------|
| a | Semi-major axis | Size of orbit (AU) |
| e | Eccentricity | Shape (0=circle, 1=parabola) |
| I | Inclination | Tilt of orbit plane (degrees) |
| L | Mean longitude | Reference position (degrees) |
| ω̄ | Longitude of perihelion | Orientation of ellipse |
| Ω | Longitude of ascending node | 3D orientation |

### B. Position Calculation Algorithm
```
1. Calculate Julian Day from date
2. Compute centuries since J2000.0: T = (JD - 2451545.0) / 36525
3. Get current elements: a = a₀ + ȧ·T
4. Compute argument of perihelion: ω = ω̄ - Ω
5. Compute mean anomaly: M = L - ω̄
6. Solve Kepler's equation: M = E - e·sin(E) (iterative)
7. Compute orbital plane coords: x' = a(cos(E) - e), y' = a√(1-e²)sin(E)
8. Rotate to ecliptic coordinates
```

### C. Coordinate Systems
- **Heliocentric Ecliptic**: Sun at center, XY = orbital plane (EASIEST for 2D top-down view)
- **Equatorial**: Aligned with Earth's equator (for 3D with proper tilt)

---

## 4) MVP Definition (Scope)

### In Scope:
- ✅ Position 8 planets (Mercury through Neptune) correctly relative to Sun  
- ✅ Calculate positions for a specific date (e.g., "today")
- ✅ 2D top-down view of solar system (ecliptic plane)  
- ✅ Approximate positions (< 1° error is fine for artistic purposes)

### Out of Scope for MVP:
- ❌ Real-time updates  
- ❌ Moons  
- ❌ Asteroids/comets  
- ❌ 3D orbital inclinations  
- ❌ Accurate planet sizes/textures

---

## 5) Resource Audit

| Resource | Status | Notes |
|----------|--------|-------|
| JPL Keplerian elements | ✅ Available | Copied in Section 2 above |
| Kepler equation solver | 🔧 Implement | ~20 lines TypeScript |
| Julian date converter | 🔧 Implement | ~5 lines TypeScript |
| Coordinate transform | 🔧 Implement | ~15 lines TypeScript |
| Three.js/Threlte | ✅ In project | For 3D rendering |

**Total implementation: ~100 lines of TypeScript**

---

## 6) Roadmap

```mermaid
flowchart TD
    A[Start] --> B[Create orbital-mechanics.ts module]
    B --> C[Implement Julian Date Converter]
    C --> D[Implement Kepler Equation Solver]
    D --> E[Implement Ecliptic Coordinate Transform]
    E --> F[Create getPlanetPosition fn]
    F --> G[Integrate with Threlte Scene]
    G --> H[Test: Compare positions with Stellarium]
    H --> I[Done - MVP Complete]
    
    style B fill:#90EE90
    style F fill:#FFD700
    style I fill:#90EE90
```

**Estimated effort:** 2-3 hours

---

## 7) Summary & Recommendation

### For Your Scrollytelling Use Case: **JPL Approximate Positions**

| Criterion | Rating |
|-----------|--------|
| Accuracy | ⭐⭐⭐⭐⭐ (< 0.1° error) |
| Ease of Use | ⭐⭐⭐⭐ (copy constants + ~100 LOC) |
| Licensing | ⭐⭐⭐⭐⭐ (Public domain) |
| Offline-capable | ⭐⭐⭐⭐⭐ (No API needed) |
| Documentation | ⭐⭐⭐⭐⭐ (NASA formulas provided) |

**Why this is the best choice:**
1. ✅ No API calls needed (offline-capable, fast)
2. ✅ NASA-official accuracy (good enough for any visualization)
3. ✅ Public domain - no licensing concerns
4. ✅ Self-contained - just ~100 lines of TypeScript
5. ✅ Works for any date 1800-2050

---

## Approval Request

Do you approve this research direction? 

If yes, I can proceed to:
1. Create a detailed implementation plan for the orbital mechanics module, OR
2. Start coding `src/lib/utils/orbital-mechanics.ts` directly
