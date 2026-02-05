/**
 * Orbital mechanics utilities for calculating planet positions.
 *
 * Uses JPL Keplerian elements to compute heliocentric positions
 * at any given date using the Kepler equation solver.
 *
 * Data source: NASA JPL "Approximate Positions of the Planets"
 * https://ssd.jpl.nasa.gov/planets/approx_pos.html
 */

import type { KeplerianElements, Position3D, ScaleConfig, ScaleMode } from '$lib/types/solar-system';
import { SCALE_PRESETS } from '$lib/types/solar-system';
import { PLANETS, getPlanet } from '$lib/data/planets';

//#region Constants

/** J2000 epoch as Julian Date (Jan 1, 2000 12:00 TT) */
const J2000_JD = 2451545.0;

/** Days per Julian century */
const DAYS_PER_CENTURY = 36525.0;

/** Degrees to radians conversion factor */
const DEG_TO_RAD = Math.PI / 180.0;

/** Earth radius in km (reference for scaling) */
const EARTH_RADIUS_KM = 6371;

/** Maximum iterations for Newton-Raphson solver */
const MAX_KEPLER_ITERATIONS = 10;

/** Convergence tolerance for Kepler solver (radians) */
const KEPLER_TOLERANCE = 1e-8;

//#endregion

//#region Scale Configuration

/**
 * Current active scale configuration.
 * Defaults to 'balanced' for better visual spacing.
 */
let activeScaleConfig: ScaleConfig = { ...SCALE_PRESETS.balanced };

/**
 * Gets the current scale configuration.
 */
export function getScaleConfig(): ScaleConfig {
	return { ...activeScaleConfig };
}

/**
 * Sets the scale configuration using a preset mode.
 *
 * @param mode - Scale preset to use
 */
export function setScaleMode(mode: Exclude<ScaleMode, 'custom'>): void {
	activeScaleConfig = { ...SCALE_PRESETS[mode] };
}

/**
 * Sets a custom scale configuration.
 *
 * @param config - Partial configuration (merges with current)
 */
export function setScaleConfig(config: Partial<ScaleConfig>): void {
	activeScaleConfig = { ...activeScaleConfig, ...config };
}

/**
 * Resets scale configuration to default (balanced).
 */
export function resetScaleConfig(): void {
	activeScaleConfig = { ...SCALE_PRESETS.balanced };
}

//#endregion

//#region Julian Date Functions

/**
 * Converts a JavaScript Date to Julian Date.
 *
 * @param date - JavaScript Date object
 * @returns Julian Date number
 *
 * @example
 * const jd = dateToJulian(new Date()); // Current Julian Date
 */
export function dateToJulian(date: Date): number {
	const year = date.getUTCFullYear();
	const month = date.getUTCMonth() + 1;
	const day = date.getUTCDate();
	const hour = date.getUTCHours();
	const minute = date.getUTCMinutes();
	const second = date.getUTCSeconds();

	// Julian Date formula (Meeus, Astronomical Algorithms)
	let y = year;
	let m = month;

	if (m <= 2) {
		y -= 1;
		m += 12;
	}

	const A = Math.floor(y / 100);
	const B = 2 - A + Math.floor(A / 4);

	const jd =
		Math.floor(365.25 * (y + 4716)) +
		Math.floor(30.6001 * (m + 1)) +
		day +
		B -
		1524.5 +
		(hour + minute / 60 + second / 3600) / 24;

	return jd;
}

/**
 * Converts a Julian Date to JavaScript Date.
 *
 * @param jd - Julian Date number
 * @returns JavaScript Date object
 */
export function julianToDate(jd: number): Date {
	const Z = Math.floor(jd + 0.5);
	const F = jd + 0.5 - Z;

	let A: number;
	if (Z < 2299161) {
		A = Z;
	} else {
		const alpha = Math.floor((Z - 1867216.25) / 36524.25);
		A = Z + 1 + alpha - Math.floor(alpha / 4);
	}

	const B = A + 1524;
	const C = Math.floor((B - 122.1) / 365.25);
	const D = Math.floor(365.25 * C);
	const E = Math.floor((B - D) / 30.6001);

	const day = B - D - Math.floor(30.6001 * E) + F;
	const month = E < 14 ? E - 1 : E - 13;
	const year = month > 2 ? C - 4716 : C - 4715;

	const dayFrac = day % 1;
	const hours = dayFrac * 24;
	const minutes = (hours % 1) * 60;
	const seconds = (minutes % 1) * 60;

	return new Date(
		Date.UTC(year, month - 1, Math.floor(day), Math.floor(hours), Math.floor(minutes), Math.floor(seconds))
	);
}

/**
 * Gets the current Julian Date.
 *
 * @returns Current Julian Date
 */
export function getCurrentJulianDate(): number {
	return dateToJulian(new Date());
}

/**
 * Calculates centuries since J2000 epoch.
 *
 * @param jd - Julian Date
 * @returns Number of Julian centuries since J2000
 */
export function centuriesSinceJ2000(jd: number): number {
	return (jd - J2000_JD) / DAYS_PER_CENTURY;
}

//#endregion

//#region Kepler Equation Solver

/**
 * Solves Kepler's equation: M = E - e * sin(E)
 * Uses Newton-Raphson iteration to find eccentric anomaly E.
 *
 * @param M - Mean anomaly in radians
 * @param e - Orbital eccentricity (0 to 1)
 * @returns Eccentric anomaly E in radians
 *
 * @example
 * const E = solveKepler(meanAnomaly, 0.0167); // Earth's eccentricity
 */
export function solveKepler(M: number, e: number): number {
	// Normalize M to [-π, π]
	let M_norm = M % (2 * Math.PI);
	if (M_norm > Math.PI) M_norm -= 2 * Math.PI;
	if (M_norm < -Math.PI) M_norm += 2 * Math.PI;

	// Initial guess: E ≈ M + e * sin(M) for small e
	let E = M_norm + e * Math.sin(M_norm);

	// Newton-Raphson iteration
	for (let i = 0; i < MAX_KEPLER_ITERATIONS; i++) {
		const dE = (E - e * Math.sin(E) - M_norm) / (1 - e * Math.cos(E));
		E -= dE;

		if (Math.abs(dE) < KEPLER_TOLERANCE) {
			break;
		}
	}

	return E;
}

/**
 * Calculates true anomaly from eccentric anomaly.
 *
 * @param E - Eccentric anomaly in radians
 * @param e - Orbital eccentricity
 * @returns True anomaly in radians
 */
export function eccentricToTrueAnomaly(E: number, e: number): number {
	const nu = 2 * Math.atan2(
		Math.sqrt(1 + e) * Math.sin(E / 2),
		Math.sqrt(1 - e) * Math.cos(E / 2)
	);
	return nu;
}

//#endregion

//#region Position Calculation

/**
 * Computes orbital elements at a given Julian Date.
 *
 * @param elements - Base Keplerian elements at J2000
 * @param jd - Julian Date
 * @returns Elements adjusted for the given date
 */
function computeElementsAtDate(elements: KeplerianElements, jd: number): KeplerianElements {
	const T = centuriesSinceJ2000(jd);

	return {
		a: elements.a + elements.aRate * T,
		e: elements.e + elements.eRate * T,
		i: elements.i + elements.iRate * T,
		L: elements.L + elements.LRate * T,
		wBar: elements.wBar + elements.wBarRate * T,
		omega: elements.omega + elements.omegaRate * T,
		// Rates don't change
		aRate: elements.aRate,
		eRate: elements.eRate,
		iRate: elements.iRate,
		LRate: elements.LRate,
		wBarRate: elements.wBarRate,
		omegaRate: elements.omegaRate
	};
}

/**
 * Calculates heliocentric position of a planet at a given Julian Date.
 *
 * @param planetId - Planet identifier (e.g., 'earth', 'mars')
 * @param jd - Julian Date (defaults to current)
 * @returns Position in AU (astronomical units), not scaled
 *
 * @example
 * const earthPos = getPlanetPositionAU('earth', dateToJulian(new Date()));
 */
export function getPlanetPositionAU(planetId: string, jd?: number): Position3D {
	const planet = getPlanet(planetId);
	if (!planet) {
		console.warn(`Planet "${planetId}" not found, returning origin`);
		return { x: 0, y: 0, z: 0 };
	}

	const julianDate = jd ?? getCurrentJulianDate();
	const elem = computeElementsAtDate(planet.elements, julianDate);

	// Calculate argument of perihelion (ω)
	const w = elem.wBar - elem.omega;

	// Calculate mean anomaly (M)
	const M = elem.L - elem.wBar;
	const M_rad = M * DEG_TO_RAD;

	// Solve Kepler's equation for eccentric anomaly (E)
	const E = solveKepler(M_rad, elem.e);

	// Calculate true anomaly (ν)
	const nu = eccentricToTrueAnomaly(E, elem.e);

	// Calculate heliocentric distance (r)
	const r = elem.a * (1 - elem.e * Math.cos(E));

	// Convert angles to radians
	const w_rad = w * DEG_TO_RAD;
	const omega_rad = elem.omega * DEG_TO_RAD;
	const i_rad = elem.i * DEG_TO_RAD;

	// Position in orbital plane
	const x_orb = r * Math.cos(nu);
	const y_orb = r * Math.sin(nu);

	// Rotate to heliocentric ecliptic coordinates
	// First rotate by argument of perihelion (ω)
	const x1 = x_orb * Math.cos(w_rad) - y_orb * Math.sin(w_rad);
	const y1 = x_orb * Math.sin(w_rad) + y_orb * Math.cos(w_rad);

	// Then rotate by inclination (i)
	const x2 = x1;
	const y2 = y1 * Math.cos(i_rad);
	const z2 = y1 * Math.sin(i_rad);

	// Finally rotate by longitude of ascending node (Ω)
	const x_ecl = x2 * Math.cos(omega_rad) - y2 * Math.sin(omega_rad);
	const y_ecl = x2 * Math.sin(omega_rad) + y2 * Math.cos(omega_rad);
	const z_ecl = z2;

	return { x: x_ecl, y: z_ecl, z: y_ecl };
}

/**
 * Calculates scaled heliocentric position for visualization.
 * Uses logarithmic distance scaling for better visual representation.
 *
 * @param planetId - Planet identifier
 * @param jd - Julian Date (defaults to current)
 * @returns Scaled position for rendering
 */
export function getPlanetPosition(planetId: string, jd?: number): Position3D {
	const posAU = getPlanetPositionAU(planetId, jd);

	return {
		x: scaleDistance(posAU.x),
		y: scaleDistance(posAU.y),
		z: scaleDistance(posAU.z)
	};
}

/**
 * Gets all planet positions at a given date.
 *
 * @param jd - Julian Date (defaults to current)
 * @returns Record of planet IDs to scaled positions
 */
export function getAllPlanetPositions(jd?: number): Record<string, Position3D> {
	const julianDate = jd ?? getCurrentJulianDate();
	const positions: Record<string, Position3D> = {};

	for (const planetId of Object.keys(PLANETS)) {
		positions[planetId] = getPlanetPosition(planetId, julianDate);
	}

	return positions;
}

//#endregion

//#region Scale Functions

/**
 * Applies logarithmic scaling to astronomical distances.
 * This makes the solar system visualization more usable by
 * compressing the vast distances between outer planets.
 *
 * @param au - Distance in AU (can be negative for coordinates)
 * @returns Scaled distance for visualization
 *
 * @example
 * scaleDistance(1.0);  // Earth distance
 * scaleDistance(9.5);  // Saturn distance (compressed)
 */
export function scaleDistance(au: number): number {
	if (au === 0) return 0;
	const sign = Math.sign(au);
	const absAu = Math.abs(au);

	const { distanceScale, distanceLogBase } = activeScaleConfig;

	// Logarithmic scaling: log_base(AU + 1) * scale
	// This compresses outer planet distances while keeping inner planets visible
	return sign * (Math.log(absAu + 1) / Math.log(distanceLogBase)) * distanceScale;
}

/**
 * Reverses the logarithmic distance scaling.
 *
 * @param scaled - Scaled distance from visualization
 * @returns Distance in AU
 */
export function unscaleDistance(scaled: number): number {
	if (scaled === 0) return 0;
	const sign = Math.sign(scaled);
	const absScaled = Math.abs(scaled);

	const { distanceScale, distanceLogBase } = activeScaleConfig;

	return sign * (Math.pow(distanceLogBase, absScaled / distanceScale) - 1);
}

/**
 * Scales planet radius for artistic visualization.
 * Uses configurable non-linear scaling to balance visibility.
 *
 * @param radiusKm - Real radius in kilometers
 * @returns Scaled radius for visualization
 *
 * @example
 * scalePlanetRadius(6371);   // Earth -> base radius
 * scalePlanetRadius(69911);  // Jupiter -> scaled based on exponent
 */
export function scalePlanetRadius(radiusKm: number): number {
	const { planetRadiusBase, planetRadiusExponent, maxPlanetRadius, minPlanetRadius } = activeScaleConfig;

	// Ratio relative to Earth
	const ratio = radiusKm / EARTH_RADIUS_KM;

	// Apply non-linear scaling: ratio^exponent * base
	// Exponent < 1 compresses size differences (Jupiter less huge)
	let scaled = Math.pow(ratio, planetRadiusExponent) * planetRadiusBase;

	// Apply min/max bounds
	scaled = Math.max(minPlanetRadius, Math.min(maxPlanetRadius, scaled));

	return scaled;
}

/**
 * Calculates scaled radius for a planet by ID.
 *
 * @param planetId - Planet identifier
 * @returns Scaled radius or 1 if planet not found
 */
export function getPlanetRadius(planetId: string): number {
	const planet = getPlanet(planetId);
	if (!planet) return 1;
	return scalePlanetRadius(planet.physical.radius);
}

/**
 * Gets the Sun's artistic radius for visualization.
 *
 * The Sun's real radius (695,700 km) would dominate the scene.
 * We use an artistic radius that keeps the Sun visually prominent
 * without swallowing the inner planets.
 *
 * @returns Artistic Sun radius in scene units
 */
export function getSunRadius(): number {
	return activeScaleConfig.sunRadius;
}

/**
 * Calculates the distance-to-radius ratio for a planet.
 * Useful for understanding if planets appear too crowded.
 *
 * @param planetId - Planet identifier
 * @param jd - Julian Date (defaults to current)
 * @returns Ratio of orbital distance to planet radius in scene units
 */
export function getDistanceToRadiusRatio(planetId: string, jd?: number): number {
	const pos = getPlanetPosition(planetId, jd);
	const distance = Math.sqrt(pos.x * pos.x + pos.y * pos.y + pos.z * pos.z);
	const radius = getPlanetRadius(planetId);
	return distance / radius;
}

/**
 * Gets scale statistics for all planets.
 * Useful for debugging and UI display.
 *
 * @param jd - Julian Date (defaults to current)
 * @returns Array of planet scale info sorted by distance
 */
export function getScaleStats(jd?: number): Array<{
	id: string;
	name: string;
	distanceAU: number;
	distanceScaled: number;
	radiusKm: number;
	radiusScaled: number;
	ratio: number;
}> {
	const julianDate = jd ?? getCurrentJulianDate();

	return Object.values(PLANETS)
		.map(planet => {
			const posAU = getPlanetPositionAU(planet.id, julianDate);
			const distanceAU = Math.sqrt(posAU.x * posAU.x + posAU.y * posAU.y + posAU.z * posAU.z);
			const distanceScaled = scaleDistance(distanceAU);
			const radiusScaled = getPlanetRadius(planet.id);

			return {
				id: planet.id,
				name: planet.name,
				distanceAU,
				distanceScaled,
				radiusKm: planet.physical.radius,
				radiusScaled,
				ratio: distanceScaled / radiusScaled
			};
		})
		.sort((a, b) => a.distanceAU - b.distanceAU);
}

//#endregion

//#region Orbital Path Generation

/**
 * Generates points along a planet's orbital path.
 * Useful for drawing orbit visualization lines.
 *
 * @param planetId - Planet identifier
 * @param segments - Number of points to generate (default 360)
 * @param jd - Julian Date for orbital elements (default current)
 * @returns Array of scaled positions along the orbit
 */
export function getOrbitPath(
	planetId: string,
	segments: number = 360,
	jd?: number
): Position3D[] {
	const planet = getPlanet(planetId);
	if (!planet) return [];

	const julianDate = jd ?? getCurrentJulianDate();
	const elem = computeElementsAtDate(planet.elements, julianDate);

	const w = (elem.wBar - elem.omega) * DEG_TO_RAD;
	const omega = elem.omega * DEG_TO_RAD;
	const i = elem.i * DEG_TO_RAD;

	const path: Position3D[] = [];

	for (let j = 0; j <= segments; j++) {
		const nu = (j / segments) * 2 * Math.PI;

		// Calculate heliocentric distance at this true anomaly
		const r = (elem.a * (1 - elem.e * elem.e)) / (1 + elem.e * Math.cos(nu));

		// Position in orbital plane
		const x_orb = r * Math.cos(nu);
		const y_orb = r * Math.sin(nu);

		// Rotate to ecliptic coordinates
		const x1 = x_orb * Math.cos(w) - y_orb * Math.sin(w);
		const y1 = x_orb * Math.sin(w) + y_orb * Math.cos(w);

		const x2 = x1;
		const y2 = y1 * Math.cos(i);
		const z2 = y1 * Math.sin(i);

		const x_ecl = x2 * Math.cos(omega) - y2 * Math.sin(omega);
		const y_ecl = x2 * Math.sin(omega) + y2 * Math.cos(omega);
		const z_ecl = z2;

		path.push({
			x: scaleDistance(x_ecl),
			y: scaleDistance(z_ecl),
			z: scaleDistance(y_ecl)
		});
	}

	return path;
}

//#endregion

//#region Distance Calculations

/**
 * Calculates the distance between two positions.
 *
 * @param pos1 - First position
 * @param pos2 - Second position
 * @returns Euclidean distance
 */
export function distanceBetween(pos1: Position3D, pos2: Position3D): number {
	const dx = pos2.x - pos1.x;
	const dy = pos2.y - pos1.y;
	const dz = pos2.z - pos1.z;
	return Math.sqrt(dx * dx + dy * dy + dz * dz);
}

/**
 * Calculates the distance between two planets in AU.
 *
 * @param planet1 - First planet ID
 * @param planet2 - Second planet ID
 * @param jd - Julian Date (defaults to current)
 * @returns Distance in AU
 */
export function distanceBetweenPlanets(planet1: string, planet2: string, jd?: number): number {
	const pos1 = getPlanetPositionAU(planet1, jd);
	const pos2 = getPlanetPositionAU(planet2, jd);
	return distanceBetween(pos1, pos2);
}

//#endregion
