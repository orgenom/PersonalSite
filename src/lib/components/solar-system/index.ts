/**
 * Solar System 3D Components
 *
 * Re-exports all components for convenient importing.
 *
 * @example
 * ```ts
 * import { Canvas, Scene, Skybox } from '$lib/components/solar-system';
 * ```
 */

// Core components
export { default as Canvas } from './Canvas.svelte';
export { default as Scene } from './Scene.svelte';
export { default as PerformanceTracker } from './PerformanceTracker.svelte';
export { default as WebGLStats } from './WebGLStats.svelte';

// Space environment (Phase 5)
export { default as Skybox } from './Skybox.svelte';
export { default as Starfield } from './Starfield.svelte';
export { default as Sun } from './Sun.svelte';

// Celestial bodies (Phase 6)
export { default as Planet } from './Planet.svelte';
export { default as Atmosphere } from './Atmosphere.svelte';
export { default as Moon } from './Moon.svelte';
export { default as SaturnRings } from './SaturnRings.svelte';
export { default as AsteroidBelt } from './AsteroidBelt.svelte';
export { default as OrbitPath } from './OrbitPath.svelte';
export { default as CustomDestination } from './CustomDestination.svelte';

// Camera & Navigation (Phase 7)
export { default as CameraController } from './CameraController.svelte';

// Rocket & Effects (Phase 8)
export { default as Rocket } from './Rocket.svelte';

// Easter Eggs (Phase 9)
export { default as EasterEggs } from './EasterEggs.svelte';
