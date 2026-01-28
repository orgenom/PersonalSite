/**
 * Spline path utilities for rocket trajectory calculation.
 *
 * Uses Three.js CatmullRomCurve3 to create smooth paths between planets
 * with arc waypoints for theatrical effect.
 */

import { CatmullRomCurve3, Vector3 } from 'three';
import type { JourneyStop, RocketTransform, Position3D } from '$lib/types/solar-system';
import { getPlanetPosition } from './orbital-mechanics';

//#region Types

/**
 * Configuration for arc height between planets.
 */
export interface ArcConfig {
	/** Height multiplier for the arc above orbital plane */
	heightMultiplier: number;
	/** Number of control points in the arc */
	arcPoints: number;
	/** Curve tension (0 = sharp, 1 = smooth) */
	tension: number;
}

/**
 * Result of path creation with additional metadata.
 */
export interface PathResult {
	/** The CatmullRomCurve3 path */
	curve: CatmullRomCurve3;
	/** Total path length */
	length: number;
	/** Waypoints used to create the path */
	waypoints: Vector3[];
	/** Planet positions along the path */
	planetPoints: Vector3[];
}

//#endregion

//#region Default Configuration

/**
 * Default arc configuration for journey paths.
 */
export const DEFAULT_ARC_CONFIG: ArcConfig = {
	heightMultiplier: 0.4, // Arc height relative to distance
	arcPoints: 3, // Number of points in arc
	tension: 0.5 // Smooth but not too rounded
};

//#endregion

//#region Path Creation

/**
 * Creates a multi-stop journey path through the solar system.
 * Generates smooth curves with arcs between each planet stop.
 *
 * @param stops - Array of journey stops
 * @param julianDate - Julian Date for planet positions
 * @param arcConfig - Optional arc configuration
 * @returns Path result with curve and metadata
 *
 * @example
 * const { curve } = createMultiStopPath(DEFAULT_JOURNEY_ROUTE, getCurrentJulianDate());
 * const position = curve.getPointAt(0.5); // Midway through journey
 */
export function createMultiStopPath(
	stops: JourneyStop[],
	julianDate: number,
	arcConfig: ArcConfig = DEFAULT_ARC_CONFIG
): PathResult {
	const waypoints: Vector3[] = [];
	const planetPoints: Vector3[] = [];

	// Get positions for all planets in the journey
	for (let i = 0; i < stops.length; i++) {
		const stop = stops[i];
		const pos = getPlanetPosition(stop.planet, julianDate);
		const planetPoint = new Vector3(pos.x, pos.y, pos.z);
		planetPoints.push(planetPoint.clone());

		// Add the planet position
		waypoints.push(planetPoint);

		// Add arc waypoints between stops (except after the last stop)
		if (i < stops.length - 1) {
			const nextStop = stops[i + 1];
			const nextPos = getPlanetPosition(nextStop.planet, julianDate);
			const nextPoint = new Vector3(nextPos.x, nextPos.y, nextPos.z);

			// Calculate arc waypoints
			const arcWaypoints = createArcBetweenPoints(
				planetPoint,
				nextPoint,
				arcConfig
			);
			waypoints.push(...arcWaypoints);
		}
	}

	// Create the curve
	const curve = new CatmullRomCurve3(waypoints, false, 'catmullrom', arcConfig.tension);

	return {
		curve,
		length: curve.getLength(),
		waypoints,
		planetPoints
	};
}

/**
 * Creates arc waypoints between two points.
 * The arc rises above the midpoint for a theatrical flight path.
 *
 * @param start - Starting position
 * @param end - Ending position
 * @param config - Arc configuration
 * @returns Array of arc waypoints
 */
function createArcBetweenPoints(
	start: Vector3,
	end: Vector3,
	config: ArcConfig
): Vector3[] {
	const waypoints: Vector3[] = [];
	const distance = start.distanceTo(end);
	const arcHeight = distance * config.heightMultiplier;

	for (let i = 1; i <= config.arcPoints; i++) {
		const t = i / (config.arcPoints + 1);

		// Interpolate position
		const point = new Vector3().lerpVectors(start, end, t);

		// Add arc height (parabolic arc)
		// Peak at t=0.5, zero at t=0 and t=1
		const arcFactor = 4 * t * (1 - t); // Parabola: 0 at edges, 1 at center
		point.y += arcHeight * arcFactor;

		waypoints.push(point);
	}

	return waypoints;
}

/**
 * Creates a simple two-point journey path.
 *
 * @param fromPlanet - Starting planet ID
 * @param toPlanet - Destination planet ID
 * @param julianDate - Julian Date for positions
 * @param arcConfig - Optional arc configuration
 * @returns Path result
 */
export function createSimplePath(
	fromPlanet: string,
	toPlanet: string,
	julianDate: number,
	arcConfig: ArcConfig = DEFAULT_ARC_CONFIG
): PathResult {
	const startPos = getPlanetPosition(fromPlanet, julianDate);
	const endPos = getPlanetPosition(toPlanet, julianDate);

	const start = new Vector3(startPos.x, startPos.y, startPos.z);
	const end = new Vector3(endPos.x, endPos.y, endPos.z);

	const arcWaypoints = createArcBetweenPoints(start, end, arcConfig);
	const waypoints = [start, ...arcWaypoints, end];

	const curve = new CatmullRomCurve3(waypoints, false, 'catmullrom', arcConfig.tension);

	return {
		curve,
		length: curve.getLength(),
		waypoints,
		planetPoints: [start, end]
	};
}

//#endregion

//#region Rocket Transform

/**
 * Calculates rocket transform at a given progress along the path.
 *
 * @param curve - The journey path curve
 * @param progress - Progress along the path (0-1)
 * @param bankIntensity - How much to bank on turns (0-1)
 * @returns Rocket transform with position, lookAt, and bank angle
 */
export function getRocketTransform(
	curve: CatmullRomCurve3,
	progress: number,
	bankIntensity: number = 0.5
): RocketTransform {
	// Clamp progress
	const t = Math.max(0, Math.min(1, progress));

	// Get position and tangent
	const position = curve.getPointAt(t);
	const tangent = curve.getTangentAt(t);

	// Calculate look-at point (ahead of rocket)
	const lookAt = position.clone().add(tangent);

	// Calculate bank angle based on path curvature
	const bankAngle = calculateBankAngle(curve, t, bankIntensity);

	return {
		position: { x: position.x, y: position.y, z: position.z },
		lookAt: { x: lookAt.x, y: lookAt.y, z: lookAt.z },
		bankAngle
	};
}

/**
 * Calculates bank angle based on path curvature.
 * Rockets bank into turns for a more realistic appearance.
 *
 * @param curve - The path curve
 * @param t - Current progress (0-1)
 * @param intensity - Bank intensity multiplier
 * @returns Bank angle in radians
 */
function calculateBankAngle(
	curve: CatmullRomCurve3,
	t: number,
	intensity: number
): number {
	// Sample tangents slightly before and after current position
	const delta = 0.01;
	const t1 = Math.max(0, t - delta);
	const t2 = Math.min(1, t + delta);

	const tangent1 = curve.getTangentAt(t1);
	const tangent2 = curve.getTangentAt(t2);

	// Calculate change in direction (approximates curvature)
	const cross = new Vector3().crossVectors(tangent1, tangent2);

	// Bank angle based on horizontal curvature
	// Positive = banking right, Negative = banking left
	const bankAngle = cross.y * intensity * 2;

	// Clamp to reasonable range
	return Math.max(-Math.PI / 6, Math.min(Math.PI / 6, bankAngle));
}

/**
 * Gets rocket transforms at multiple points along the path.
 * Useful for debugging or creating motion trails.
 *
 * @param curve - The path curve
 * @param samples - Number of samples
 * @returns Array of rocket transforms
 */
export function sampleRocketTransforms(
	curve: CatmullRomCurve3,
	samples: number = 100
): RocketTransform[] {
	const transforms: RocketTransform[] = [];

	for (let i = 0; i <= samples; i++) {
		const t = i / samples;
		transforms.push(getRocketTransform(curve, t));
	}

	return transforms;
}

//#endregion

//#region Path Progress Mapping

/**
 * Maps overall journey scroll progress to path progress.
 * Accounts for the different scroll ranges of each stop.
 *
 * @param scrollProgress - Overall scroll progress (0-1)
 * @param stops - Journey stops
 * @returns Path progress (0-1)
 */
export function scrollToPathProgress(
	scrollProgress: number,
	stops: JourneyStop[]
): number {
	if (stops.length === 0) return 0;
	if (scrollProgress <= 0) return 0;
	if (scrollProgress >= 1) return 1;

	// Find current stop
	let stopIndex = 0;
	for (let i = 0; i < stops.length; i++) {
		if (scrollProgress >= stops[i].scrollStart && scrollProgress < stops[i].scrollEnd) {
			stopIndex = i;
			break;
		}
	}

	// Calculate progress within the path segment for this stop
	const stop = stops[stopIndex];
	const stopProgress = (scrollProgress - stop.scrollStart) / (stop.scrollEnd - stop.scrollStart);

	// Map to path segment
	// Each stop gets an equal segment of the path
	const segmentSize = 1 / stops.length;
	const pathProgress = (stopIndex + stopProgress) * segmentSize;

	return Math.max(0, Math.min(1, pathProgress));
}

/**
 * Maps path progress back to scroll progress.
 *
 * @param pathProgress - Path progress (0-1)
 * @param stops - Journey stops
 * @returns Scroll progress (0-1)
 */
export function pathToScrollProgress(
	pathProgress: number,
	stops: JourneyStop[]
): number {
	if (stops.length === 0) return 0;
	if (pathProgress <= 0) return 0;
	if (pathProgress >= 1) return 1;

	const segmentSize = 1 / stops.length;
	const stopIndex = Math.floor(pathProgress / segmentSize);
	const segmentProgress = (pathProgress % segmentSize) / segmentSize;

	const stop = stops[Math.min(stopIndex, stops.length - 1)];
	const scrollProgress = stop.scrollStart + segmentProgress * (stop.scrollEnd - stop.scrollStart);

	return Math.max(0, Math.min(1, scrollProgress));
}

//#endregion

//#region Debug Utilities

/**
 * Generates points along the path for visualization.
 *
 * @param curve - The path curve
 * @param segments - Number of segments
 * @returns Array of positions
 */
export function getPathPoints(
	curve: CatmullRomCurve3,
	segments: number = 200
): Position3D[] {
	const points: Position3D[] = [];

	for (let i = 0; i <= segments; i++) {
		const t = i / segments;
		const point = curve.getPointAt(t);
		points.push({ x: point.x, y: point.y, z: point.z });
	}

	return points;
}

/**
 * Gets the path as an array of Vector3 for Three.js rendering.
 *
 * @param curve - The path curve
 * @param segments - Number of segments
 * @returns Array of Vector3 points
 */
export function getPathVector3s(
	curve: CatmullRomCurve3,
	segments: number = 200
): Vector3[] {
	return curve.getPoints(segments);
}

/**
 * Calculates the distance along the path at a given progress.
 *
 * @param curve - The path curve
 * @param progress - Progress (0-1)
 * @returns Distance along the curve
 */
export function getDistanceAtProgress(
	curve: CatmullRomCurve3,
	progress: number
): number {
	return curve.getLength() * Math.max(0, Math.min(1, progress));
}

/**
 * Finds the closest point on the path to a given position.
 *
 * @param curve - The path curve
 * @param target - Target position
 * @param samples - Number of samples to check
 * @returns Progress value (0-1) of closest point
 */
export function findClosestPointOnPath(
	curve: CatmullRomCurve3,
	target: Position3D,
	samples: number = 100
): number {
	const targetVec = new Vector3(target.x, target.y, target.z);
	let closestT = 0;
	let closestDist = Infinity;

	for (let i = 0; i <= samples; i++) {
		const t = i / samples;
		const point = curve.getPointAt(t);
		const dist = point.distanceTo(targetVec);

		if (dist < closestDist) {
			closestDist = dist;
			closestT = t;
		}
	}

	return closestT;
}

//#endregion

//#region Path Caching

/**
 * Simple cache for computed paths.
 */
const pathCache = new Map<string, PathResult>();

/**
 * Creates a cache key for a path configuration.
 */
function createPathCacheKey(stops: JourneyStop[], julianDate: number): string {
	const planetKeys = stops.map((s) => s.planet).join('-');
	const dateKey = Math.floor(julianDate); // Round to nearest day
	return `${planetKeys}:${dateKey}`;
}

/**
 * Gets or creates a multi-stop path with caching.
 *
 * @param stops - Journey stops
 * @param julianDate - Julian Date
 * @param arcConfig - Arc configuration
 * @returns Cached or newly created path
 */
export function getOrCreatePath(
	stops: JourneyStop[],
	julianDate: number,
	arcConfig: ArcConfig = DEFAULT_ARC_CONFIG
): PathResult {
	const cacheKey = createPathCacheKey(stops, julianDate);

	const cached = pathCache.get(cacheKey);
	if (cached) {
		return cached;
	}

	const path = createMultiStopPath(stops, julianDate, arcConfig);
	pathCache.set(cacheKey, path);

	return path;
}

/**
 * Clears the path cache.
 * Call when simulation date changes significantly.
 */
export function clearPathCache(): void {
	pathCache.clear();
}

//#endregion
