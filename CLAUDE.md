# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A personal portfolio website built with SvelteKit and Svelte 5, currently being transformed into a 3D solar system scrollytelling experience. The app features a scroll-driven rocket journey from Earth through the solar system, with each planet stop representing a portfolio section (About, Projects, Skills, Contact).

## Build Commands

```bash
npm run dev        # Start development server
npm run build      # Production build (outputs to /build)
npm run preview    # Preview production build
npm run check      # Type-check with svelte-check
```

## Architecture

### Current Static Site Structure
- **Data-driven content**: JSON files in `src/lib/data/` define projects, blogs, and site config
- **Server-side data loading**: `+page.server.ts` files load JSON data, sorted by `displayOrder`
- **Static site generation**: Uses `@sveltejs/adapter-static`, fully prerendered
- **Tech icons utility**: `src/lib/utils/tech-icons.ts` maps technology names to SVG icons

### 3D Solar System Architecture (In Progress)
The project is being enhanced with a 3D scrollytelling experience per the specs in `3dApp-Skeleton.md` and `TODO.md`.

**Tech Stack for 3D:**
- Threlte 8 (`@threlte/core`, `@threlte/extras`) - Svelte wrapper for Three.js
- GSAP + Lenis - Scroll smoothing and scroll-triggered animations
- Svelte 5 Runes (`$state`, `$derived`) - Reactive state management

**Core Data Flow:**
```
Scroll → Lenis (smooth) → GSAP ScrollTrigger → Journey State ($state)
    → Orbital Mechanics ($derived) + Spline Path → Threlte Render
```

**Journey Phases:** LANDED_ORIGIN → HEATING → LIFTOFF → CRUISE → APPROACH → LANDING → LANDED_DEST

**Planned Directory Structure:**
```
src/lib/components/solar-system/   # 3D components (Canvas, Scene, Planet, Rocket, etc.)
src/lib/utils/                     # orbital-mechanics.ts, scroll-engine.ts, spline-path.ts
src/lib/stores/                    # journey.svelte.ts (Svelte 5 runes state)
src/lib/data/                      # planets.ts, moons.ts, journey-route.ts
static/textures/                   # Planet textures at 1k/2k/4k resolutions
```

### Key Implementation Details

**Orbital Mechanics:** Uses JPL Keplerian elements (embedded, no API) to calculate planet positions client-side via Kepler equation solving (Newton-Raphson).

**Scale:** Logarithmic distance scaling (`log10(AU + 1) * scaleFactor`) with artistic planet sizes (1000x real scale) to make the visualization usable.

**Device Profiles:** Three tiers (low/medium/high) affecting star count, texture resolution, shadows, and antialiasing.

**Rendering:** Requires `logarithmicDepthBuffer: true` on Canvas for extreme scale differences.

### Type Definitions

Core types in `src/lib/types.ts`:
- `Project`, `ProjectListItem` - Project content with sectioned descriptions
- `Blog`, `BlogListItem` - Blog post content
- `SiteConfig` - Site metadata and social links

## Key Files

- `svelte.config.js` - Static adapter config, prerender settings, BASE_PATH support
- `src/routes/+layout.svelte` - Root layout with NightSky background, header, footer
- `src/lib/data/*.json` - Content data files
- `3dApp-Skeleton.md` - Complete architecture spec for 3D implementation
- `TODO.md` - Detailed implementation checklist with phases

## Svelte 5 Patterns Used

```svelte
// Props with interface
interface Props { data: PageData; }
let { data }: Props = $props();

// State and derived
let scrollProgress = $state(0);
let phase = $derived(calculatePhase(scrollProgress));

// Region comments for code organization
//#region Props
//#endregion
```
