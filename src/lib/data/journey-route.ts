/**
 * Journey route configuration for the scroll-driven solar system experience.
 *
 * Defines the multi-stop journey from Earth through the solar system,
 * mapping scroll progress to planets and portfolio sections.
 */

import type { JourneyStop, JourneyPhase, PhaseThresholds } from '$lib/types/solar-system';

//#region Phase Thresholds

/**
 * Phase thresholds as percentages within a single stop.
 * These define when each phase begins within a stop's scroll range.
 */
export const PHASE_THRESHOLDS: PhaseThresholds = {
	landed: 0.0, // 0-10%: Content visible, landed on planet
	heating: 0.1, // 10-20%: Pre-launch, heat VFX ramps up
	liftoff: 0.2, // 20-30%: Theatrical zoom out, ascending
	cruise: 0.3, // 30-70%: Wide system view, following spline
	approach: 0.7, // 70-90%: Zoom in to destination
	landing: 0.9 // 90-100%: Final approach, landing
};

//#endregion

//#region Default Journey Route

/**
 * Default multi-stop journey through the solar system.
 * Maps scroll progress ranges to planets and portfolio sections.
 */
export const DEFAULT_JOURNEY_ROUTE: JourneyStop[] = [
	{
		planet: 'earth',
		section: 'about',
		scrollStart: 0.0,
		scrollEnd: 0.25
	},
	{
		planet: 'mars',
		section: 'projects',
		scrollStart: 0.25,
		scrollEnd: 0.5
	},
	{
		planet: 'jupiter',
		section: 'skills',
		scrollStart: 0.5,
		scrollEnd: 0.75
	},
	{
		planet: 'saturn',
		section: 'contact',
		scrollStart: 0.75,
		scrollEnd: 1.0
	}
];

/**
 * Extended journey including outer planets (for future use).
 */
export const EXTENDED_JOURNEY_ROUTE: JourneyStop[] = [
	{
		planet: 'earth',
		section: 'about',
		scrollStart: 0.0,
		scrollEnd: 0.2
	},
	{
		planet: 'mars',
		section: 'projects',
		scrollStart: 0.2,
		scrollEnd: 0.4
	},
	{
		planet: 'jupiter',
		section: 'skills',
		scrollStart: 0.4,
		scrollEnd: 0.6
	},
	{
		planet: 'saturn',
		section: 'contact',
		scrollStart: 0.6,
		scrollEnd: 0.8
	},
	{
		planet: 'neptune',
		section: 'blog',
		scrollStart: 0.8,
		scrollEnd: 1.0
	}
];

//#endregion

//#region Stop Lookup Functions

/**
 * Finds the journey stop containing a given scroll progress.
 *
 * @param progress - Overall scroll progress (0-1)
 * @param route - Journey route to search (defaults to DEFAULT_JOURNEY_ROUTE)
 * @returns The stop and its index
 */
export function getStopAtProgress(
	progress: number,
	route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE
): { stop: JourneyStop; index: number } {
	// Handle edge cases
	if (progress <= 0) {
		return { stop: route[0], index: 0 };
	}
	if (progress >= 1) {
		return { stop: route[route.length - 1], index: route.length - 1 };
	}

	// Find the stop containing this progress
	for (let i = 0; i < route.length; i++) {
		const stop = route[i];
		if (progress >= stop.scrollStart && progress < stop.scrollEnd) {
			return { stop, index: i };
		}
	}

	// Fallback to last stop
	return { stop: route[route.length - 1], index: route.length - 1 };
}

/**
 * Calculates the progress within a specific stop.
 *
 * @param overallProgress - Overall scroll progress (0-1)
 * @param stop - The journey stop
 * @returns Progress within the stop (0-1)
 */
export function getProgressInStop(overallProgress: number, stop: JourneyStop): number {
	const stopRange = stop.scrollEnd - stop.scrollStart;
	if (stopRange <= 0) return 0;

	const progressInStop = (overallProgress - stop.scrollStart) / stopRange;
	return Math.max(0, Math.min(1, progressInStop));
}

/**
 * Gets the journey phase at a given progress within a stop.
 *
 * @param progressInStop - Progress within current stop (0-1)
 * @param isLastStop - Whether this is the final destination
 * @returns The current journey phase
 */
export function getPhaseWithinStop(progressInStop: number, isLastStop: boolean): JourneyPhase {
	if (progressInStop <= PHASE_THRESHOLDS.heating) {
		return 'LANDED_ORIGIN';
	}

	if (progressInStop < PHASE_THRESHOLDS.liftoff) {
		return 'HEATING';
	}

	if (progressInStop < PHASE_THRESHOLDS.cruise) {
		return 'LIFTOFF';
	}

	if (progressInStop < PHASE_THRESHOLDS.approach) {
		return 'CRUISE';
	}

	if (progressInStop < PHASE_THRESHOLDS.landing) {
		return 'APPROACH';
	}

	// Last 10% is landing/landed
	if (isLastStop || progressInStop >= 0.95) {
		return 'LANDED_DEST';
	}

	return 'LANDING';
}

/**
 * Gets the full journey state at a given scroll progress.
 *
 * @param progress - Overall scroll progress (0-1)
 * @param route - Journey route (defaults to DEFAULT_JOURNEY_ROUTE)
 * @returns Complete state including stop, phase, and progress values
 */
export function getJourneyStateAtProgress(
	progress: number,
	route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE
) {
	const { stop, index } = getStopAtProgress(progress, route);
	const progressInStop = getProgressInStop(progress, stop);
	const isLastStop = index === route.length - 1;
	const phase = getPhaseWithinStop(progressInStop, isLastStop);

	return {
		stop,
		stopIndex: index,
		progressInStop,
		phase,
		isLastStop,
		isFirstStop: index === 0,
		previousStop: index > 0 ? route[index - 1] : null,
		nextStop: index < route.length - 1 ? route[index + 1] : null
	};
}

//#endregion

//#region Phase Progress Functions

/**
 * Gets the progress within the current phase (0-1).
 *
 * @param progressInStop - Progress within current stop
 * @param phase - Current journey phase
 * @returns Progress within the phase
 */
export function getPhaseProgress(progressInStop: number, phase: JourneyPhase): number {
	switch (phase) {
		case 'LANDED_ORIGIN':
			return progressInStop / PHASE_THRESHOLDS.heating;

		case 'HEATING': {
			const range = PHASE_THRESHOLDS.liftoff - PHASE_THRESHOLDS.heating;
			return (progressInStop - PHASE_THRESHOLDS.heating) / range;
		}

		case 'LIFTOFF': {
			const range = PHASE_THRESHOLDS.cruise - PHASE_THRESHOLDS.liftoff;
			return (progressInStop - PHASE_THRESHOLDS.liftoff) / range;
		}

		case 'CRUISE': {
			const range = PHASE_THRESHOLDS.approach - PHASE_THRESHOLDS.cruise;
			return (progressInStop - PHASE_THRESHOLDS.cruise) / range;
		}

		case 'APPROACH': {
			const range = PHASE_THRESHOLDS.landing - PHASE_THRESHOLDS.approach;
			return (progressInStop - PHASE_THRESHOLDS.approach) / range;
		}

		case 'LANDING': {
			const range = 1.0 - PHASE_THRESHOLDS.landing;
			return (progressInStop - PHASE_THRESHOLDS.landing) / range;
		}

		case 'LANDED_DEST':
			return 1.0;

		default:
			return 0;
	}
}

/**
 * Gets the phase boundaries for a specific stop.
 *
 * @param stop - Journey stop
 * @returns Object with scroll progress values for each phase boundary
 */
export function getPhaseBoundaries(stop: JourneyStop) {
	const range = stop.scrollEnd - stop.scrollStart;

	return {
		landedStart: stop.scrollStart,
		heatingStart: stop.scrollStart + PHASE_THRESHOLDS.heating * range,
		liftoffStart: stop.scrollStart + PHASE_THRESHOLDS.liftoff * range,
		cruiseStart: stop.scrollStart + PHASE_THRESHOLDS.cruise * range,
		approachStart: stop.scrollStart + PHASE_THRESHOLDS.approach * range,
		landingStart: stop.scrollStart + PHASE_THRESHOLDS.landing * range,
		stopEnd: stop.scrollEnd
	};
}

//#endregion

//#region Route Utilities

/**
 * Gets all planets in a journey route.
 *
 * @param route - Journey route
 * @returns Array of planet IDs in journey order
 */
export function getRoutePlanets(route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE): string[] {
	return route.map((stop) => stop.planet);
}

/**
 * Gets all sections in a journey route.
 *
 * @param route - Journey route
 * @returns Array of section names in journey order
 */
export function getRouteSections(route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE): string[] {
	return route.map((stop) => stop.section);
}

/**
 * Finds a stop by planet ID.
 *
 * @param planetId - Planet identifier
 * @param route - Journey route
 * @returns Stop and index, or null if not found
 */
export function getStopByPlanet(
	planetId: string,
	route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE
): { stop: JourneyStop; index: number } | null {
	const index = route.findIndex((stop) => stop.planet === planetId);
	if (index === -1) return null;
	return { stop: route[index], index };
}

/**
 * Finds a stop by section name.
 *
 * @param section - Section name
 * @param route - Journey route
 * @returns Stop and index, or null if not found
 */
export function getStopBySection(
	section: string,
	route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE
): { stop: JourneyStop; index: number } | null {
	const index = route.findIndex((stop) => stop.section === section);
	if (index === -1) return null;
	return { stop: route[index], index };
}

/**
 * Creates a custom journey route from an array of planet-section pairs.
 *
 * @param stops - Array of [planet, section] tuples
 * @returns Journey route with evenly distributed scroll ranges
 */
export function createJourneyRoute(
	stops: Array<[string, string]>
): JourneyStop[] {
	const count = stops.length;
	if (count === 0) return [];

	const rangePerStop = 1 / count;

	return stops.map(([planet, section], index) => ({
		planet: planet as JourneyStop['planet'],
		section: section as JourneyStop['section'],
		scrollStart: index * rangePerStop,
		scrollEnd: (index + 1) * rangePerStop
	}));
}

/**
 * Validates a journey route configuration.
 *
 * @param route - Route to validate
 * @returns Object with isValid flag and any error messages
 */
export function validateRoute(route: JourneyStop[]): { isValid: boolean; errors: string[] } {
	const errors: string[] = [];

	if (route.length === 0) {
		errors.push('Route must have at least one stop');
	}

	// Check for continuous scroll ranges
	let lastEnd = 0;
	for (let i = 0; i < route.length; i++) {
		const stop = route[i];

		if (stop.scrollStart !== lastEnd) {
			errors.push(`Stop ${i} scroll range is not continuous (expected start: ${lastEnd})`);
		}

		if (stop.scrollEnd <= stop.scrollStart) {
			errors.push(`Stop ${i} has invalid scroll range (end <= start)`);
		}

		lastEnd = stop.scrollEnd;
	}

	if (route.length > 0 && route[route.length - 1].scrollEnd !== 1.0) {
		errors.push('Last stop must end at scroll progress 1.0');
	}

	return {
		isValid: errors.length === 0,
		errors
	};
}

//#endregion

//#region Scroll Position Utilities

/**
 * Calculates the scroll progress needed to reach a specific stop.
 *
 * @param stopIndex - Index of the target stop
 * @param route - Journey route
 * @returns Scroll progress to reach the start of the stop
 */
export function getScrollProgressForStop(
	stopIndex: number,
	route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE
): number {
	if (stopIndex < 0) return 0;
	if (stopIndex >= route.length) return 1;
	return route[stopIndex].scrollStart;
}

/**
 * Calculates the scroll progress needed to reach a specific phase within a stop.
 *
 * @param stopIndex - Index of the target stop
 * @param phase - Target phase
 * @param route - Journey route
 * @returns Scroll progress to reach the start of the phase
 */
export function getScrollProgressForPhase(
	stopIndex: number,
	phase: JourneyPhase,
	route: JourneyStop[] = DEFAULT_JOURNEY_ROUTE
): number {
	if (stopIndex < 0 || stopIndex >= route.length) return 0;

	const stop = route[stopIndex];
	const boundaries = getPhaseBoundaries(stop);

	switch (phase) {
		case 'LANDED_ORIGIN':
			return boundaries.landedStart;
		case 'HEATING':
			return boundaries.heatingStart;
		case 'LIFTOFF':
			return boundaries.liftoffStart;
		case 'CRUISE':
			return boundaries.cruiseStart;
		case 'APPROACH':
			return boundaries.approachStart;
		case 'LANDING':
			return boundaries.landingStart;
		case 'LANDED_DEST':
			return stop.scrollEnd - 0.01; // Just before end
		default:
			return stop.scrollStart;
	}
}

//#endregion
