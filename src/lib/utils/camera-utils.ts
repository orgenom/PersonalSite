/**
 * Camera utility functions for the 3D solar system experience.
 *
 * Includes noise generation for camera shake, easing functions for
 * theatrical zoom curves, and interpolation helpers.
 */

import type { Position3D, JourneyPhase } from '$lib/types/solar-system';

//#region Simplex Noise Implementation

/**
 * Simple 2D noise implementation for camera shake.
 * Based on improved Perlin noise with permutation table.
 */
class SimplexNoise {
	private perm: number[] = [];

	constructor(seed: number = 42) {
		// Initialize permutation table
		const p: number[] = [];
		for (let i = 0; i < 256; i++) {
			p[i] = i;
		}

		// Fisher-Yates shuffle with seed
		let s = seed;
		for (let i = 255; i > 0; i--) {
			s = (s * 16807) % 2147483647;
			const j = s % (i + 1);
			[p[i], p[j]] = [p[j], p[i]];
		}

		// Double the permutation table
		this.perm = [...p, ...p];
	}

	private fade(t: number): number {
		return t * t * t * (t * (t * 6 - 15) + 10);
	}

	private lerp(a: number, b: number, t: number): number {
		return a + t * (b - a);
	}

	private grad(hash: number, x: number, y: number): number {
		const h = hash & 3;
		const u = h < 2 ? x : y;
		const v = h < 2 ? y : x;
		return ((h & 1) === 0 ? u : -u) + ((h & 2) === 0 ? v : -v);
	}

	/**
	 * Generates 2D noise value at given coordinates.
	 *
	 * @param x - X coordinate
	 * @param y - Y coordinate
	 * @returns Noise value between -1 and 1
	 */
	noise2D(x: number, y: number): number {
		const X = Math.floor(x) & 255;
		const Y = Math.floor(y) & 255;

		x -= Math.floor(x);
		y -= Math.floor(y);

		const u = this.fade(x);
		const v = this.fade(y);

		const A = this.perm[X] + Y;
		const B = this.perm[X + 1] + Y;

		return this.lerp(
			this.lerp(this.grad(this.perm[A], x, y), this.grad(this.perm[B], x - 1, y), u),
			this.lerp(this.grad(this.perm[A + 1], x, y - 1), this.grad(this.perm[B + 1], x - 1, y - 1), u),
			v
		);
	}
}

/** Shared noise instance */
const noise = new SimplexNoise(12345);

/**
 * Generates camera shake offset using Perlin noise.
 *
 * @param time - Current time for noise sampling
 * @param intensity - Shake intensity (0-1)
 * @param frequency - How fast the shake oscillates
 * @returns Position offset for camera
 */
export function getCameraShakeOffset(
	time: number,
	intensity: number,
	frequency: number = 10
): Position3D {
	if (intensity <= 0) {
		return { x: 0, y: 0, z: 0 };
	}

	// Sample noise at different offsets for each axis
	const t = time * frequency;
	const maxShake = intensity * 0.5; // Maximum shake in scene units

	return {
		x: noise.noise2D(t, 0) * maxShake,
		y: noise.noise2D(t, 100) * maxShake,
		z: noise.noise2D(t, 200) * maxShake
	};
}

//#endregion

//#region Easing Functions

/**
 * Ease-in-out cubic easing function.
 * Slow start, faster middle, slow end.
 *
 * @param t - Progress (0-1)
 * @returns Eased value (0-1)
 */
export function easeInOutCubic(t: number): number {
	return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

/**
 * Ease-out exponential easing function.
 * Fast start, very slow end (dramatic pullback).
 *
 * @param t - Progress (0-1)
 * @returns Eased value (0-1)
 */
export function easeOutExpo(t: number): number {
	return t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
}

/**
 * Ease-in-out quintic easing function.
 * Very smooth transitions.
 *
 * @param t - Progress (0-1)
 * @returns Eased value (0-1)
 */
export function easeInOutQuint(t: number): number {
	return t < 0.5 ? 16 * t * t * t * t * t : 1 - Math.pow(-2 * t + 2, 5) / 2;
}

/**
 * Ease-out back easing function.
 * Overshoots then settles (for dramatic landings).
 *
 * @param t - Progress (0-1)
 * @returns Eased value (can exceed 1 temporarily)
 */
export function easeOutBack(t: number): number {
	const c1 = 1.70158;
	const c3 = c1 + 1;
	return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
}

//#endregion

//#region Theatrical Zoom Curves

/**
 * Zoom multipliers for each journey phase.
 * These define the base zoom level without easing.
 */
export const PHASE_ZOOM_LEVELS: Record<JourneyPhase, { min: number; max: number }> = {
	LANDED_ORIGIN: { min: 1.0, max: 1.0 },
	HEATING: { min: 1.0, max: 1.5 },
	LIFTOFF: { min: 1.5, max: 10.0 },
	CRUISE: { min: 10.0, max: 10.0 },
	APPROACH: { min: 10.0, max: 2.0 },
	LANDING: { min: 2.0, max: 1.0 },
	LANDED_DEST: { min: 1.0, max: 1.0 }
};

/**
 * Gets the theatrical zoom level with proper easing.
 *
 * @param phase - Current journey phase
 * @param phaseProgress - Progress within the phase (0-1)
 * @returns Zoom multiplier for camera distance
 */
export function getTheatricalZoom(phase: JourneyPhase, phaseProgress: number): number {
	const levels = PHASE_ZOOM_LEVELS[phase];
	const t = Math.max(0, Math.min(1, phaseProgress));

	switch (phase) {
		case 'LANDED_ORIGIN':
		case 'LANDED_DEST':
		case 'CRUISE':
			// No transition, steady zoom
			return levels.min;

		case 'HEATING':
			// Slight pullback with gentle easing
			return levels.min + (levels.max - levels.min) * easeInOutCubic(t);

		case 'LIFTOFF':
			// Dramatic zoom out - fast exponential
			return levels.min + (levels.max - levels.min) * easeOutExpo(t);

		case 'APPROACH':
			// Zoom in with anticipation (quintic for smoothness)
			return levels.min + (levels.max - levels.min) * easeInOutQuint(t);

		case 'LANDING':
			// Final approach with overshoot
			return levels.min + (levels.max - levels.min) * easeOutBack(t);

		default:
			return 1.0;
	}
}

//#endregion

//#region Camera Position Calculations

/**
 * Camera offset configuration for each phase.
 */
export interface CameraOffsetConfig {
	/** Distance from subject */
	distance: number;
	/** Height above subject (relative) */
	heightFactor: number;
	/** Orbit angle in radians (for landed phases) */
	orbitAngle: number;
	/** Whether to follow rocket or planet */
	followRocket: boolean;
}

/**
 * Gets camera offset configuration based on phase.
 *
 * @param phase - Current journey phase
 * @param time - Simulation time for orbit animation
 * @returns Camera offset configuration
 */
export function getCameraOffsetConfig(phase: JourneyPhase, time: number): CameraOffsetConfig {
	// Slow orbit angle for landed phases
	const orbitSpeed = 0.1; // radians per second
	const orbitAngle = (time * orbitSpeed) % (Math.PI * 2);

	switch (phase) {
		case 'LANDED_ORIGIN':
		case 'LANDED_DEST':
			return {
				distance: 1.0,
				heightFactor: 0.3,
				orbitAngle,
				followRocket: false
			};

		case 'HEATING':
			return {
				distance: 1.2,
				heightFactor: 0.4,
				orbitAngle,
				followRocket: true
			};

		case 'LIFTOFF':
			return {
				distance: 1.0,
				heightFactor: 0.5,
				orbitAngle: 0,
				followRocket: true
			};

		case 'CRUISE':
			return {
				distance: 1.0,
				heightFactor: 0.3,
				orbitAngle: 0,
				followRocket: true
			};

		case 'APPROACH':
			return {
				distance: 1.0,
				heightFactor: 0.3,
				orbitAngle: 0,
				followRocket: true
			};

		case 'LANDING':
			return {
				distance: 1.0,
				heightFactor: 0.2,
				orbitAngle: 0,
				followRocket: true
			};

		default:
			return {
				distance: 1.0,
				heightFactor: 0.3,
				orbitAngle: 0,
				followRocket: false
			};
	}
}

/**
 * Smoothly interpolates between two positions.
 *
 * @param from - Starting position
 * @param to - Target position
 * @param factor - Interpolation factor (0-1)
 * @returns Interpolated position
 */
export function lerpPosition(from: Position3D, to: Position3D, factor: number): Position3D {
	const t = Math.max(0, Math.min(1, factor));
	return {
		x: from.x + (to.x - from.x) * t,
		y: from.y + (to.y - from.y) * t,
		z: from.z + (to.z - from.z) * t
	};
}

/**
 * Smoothly interpolates positions with exponential decay.
 * Good for camera following.
 *
 * @param current - Current position
 * @param target - Target position
 * @param smoothing - Smoothing factor (higher = slower)
 * @param deltaTime - Time since last frame
 * @returns New interpolated position
 */
export function smoothDamp(
	current: Position3D,
	target: Position3D,
	smoothing: number,
	deltaTime: number
): Position3D {
	const factor = 1 - Math.pow(smoothing, deltaTime);
	return lerpPosition(current, target, factor);
}

//#endregion

//#region Field of View

/**
 * Gets field of view based on zoom level.
 * Lower zoom = wider FOV, higher zoom = narrower FOV.
 *
 * @param zoomLevel - Current zoom multiplier
 * @param baseFov - Base field of view in degrees
 * @returns Adjusted FOV
 */
export function getFovForZoom(zoomLevel: number, baseFov: number = 60): number {
	// Inverse relationship: zoom in = narrower FOV
	const fov = baseFov / Math.sqrt(zoomLevel);
	return Math.max(20, Math.min(90, fov)); // Clamp to reasonable range
}

//#endregion
