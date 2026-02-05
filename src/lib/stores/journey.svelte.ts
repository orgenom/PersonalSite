/**
 * Journey state management using Svelte 5 runes.
 * Controls the scroll-driven rocket journey through the solar system.
 */

import type { JourneyPhase, JourneyStop, CameraState, Position3D } from '$lib/types/solar-system';

//#region Default Journey Route

/**
 * Default multi-stop journey configuration.
 * Maps scroll progress to planets and portfolio sections.
 */
export const DEFAULT_JOURNEY_ROUTE: JourneyStop[] = [
	{ planet: 'earth', section: 'about', scrollStart: 0.0, scrollEnd: 0.25 },
	{ planet: 'mars', section: 'projects', scrollStart: 0.25, scrollEnd: 0.5 },
	{ planet: 'jupiter', section: 'skills', scrollStart: 0.5, scrollEnd: 0.75 },
	{ planet: 'saturn', section: 'contact', scrollStart: 0.75, scrollEnd: 1.0 }
];

//#endregion

//#region Phase Thresholds

/**
 * Phase thresholds as percentages within a single stop.
 * These define when each phase begins within a stop's scroll range.
 */
const PHASE_THRESHOLDS = {
	landed: 0.0, // 0-10%
	heating: 0.1, // 10-20%
	liftoff: 0.2, // 20-30%
	cruise: 0.3, // 30-70%
	approach: 0.7, // 70-90%
	landing: 0.9 // 90-100%
} as const;

//#endregion

//#region Phase Calculation

/**
 * Calculates the journey phase based on scroll progress within a stop.
 *
 * @param progressInStop - Progress within current stop (0-1)
 * @param isLastStop - Whether this is the final destination
 * @returns The current journey phase
 */
function calculatePhaseFromProgress(progressInStop: number, isLastStop: boolean): JourneyPhase {
	// First stop at 0 progress = landed at origin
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
 * Finds the current journey stop based on scroll progress.
 *
 * @param progress - Overall scroll progress (0-1)
 * @param route - Array of journey stops
 * @returns The current stop and index
 */
function findCurrentStop(
	progress: number,
	route: JourneyStop[]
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
 * @param stop - The current journey stop
 * @returns Progress within the stop (0-1)
 */
function calculateProgressInStop(overallProgress: number, stop: JourneyStop): number {
	const stopRange = stop.scrollEnd - stop.scrollStart;
	if (stopRange <= 0) return 0;

	const progressInStop = (overallProgress - stop.scrollStart) / stopRange;
	return Math.max(0, Math.min(1, progressInStop));
}

//#endregion

//#region Heat Calculation

/**
 * Calculates rocket heat intensity based on phase.
 *
 * @param phase - Current journey phase
 * @param progressInStop - Progress within current stop
 * @returns Heat intensity (0-1)
 */
function calculateHeat(phase: JourneyPhase, progressInStop: number): number {
	switch (phase) {
		case 'LANDED_ORIGIN':
		case 'LANDED_DEST':
			return 0;

		case 'HEATING': {
			// Ramp from 0 to 1 during heating phase
			const heatingProgress =
				(progressInStop - PHASE_THRESHOLDS.heating) /
				(PHASE_THRESHOLDS.liftoff - PHASE_THRESHOLDS.heating);
			return Math.max(0, Math.min(1, heatingProgress));
		}

		case 'LIFTOFF':
			return 1.0; // Full heat during liftoff

		case 'CRUISE': {
			// Gradually cool during cruise
			const cruiseProgress =
				(progressInStop - PHASE_THRESHOLDS.cruise) /
				(PHASE_THRESHOLDS.approach - PHASE_THRESHOLDS.cruise);
			return Math.max(0.2, 1.0 - cruiseProgress * 0.8);
		}

		case 'APPROACH':
			return 0.3; // Low heat during approach

		case 'LANDING':
			return 0.1; // Minimal heat during landing

		default:
			return 0;
	}
}

/**
 * Calculates emissive color based on heat intensity.
 *
 * @param heat - Heat intensity (0-1)
 * @returns CSS color string
 */
function calculateEmissiveColor(heat: number): string {
	if (heat <= 0) return '#000000';
	if (heat < 0.3) return '#ff4400'; // Orange
	if (heat < 0.6) return '#ff6600'; // Deep orange
	if (heat < 0.8) return '#ff8800'; // Bright orange
	if (heat < 0.95) return '#ffaa00'; // Yellow-orange
	return '#ffcc88'; // Near white-hot
}

//#endregion

//#region Transport Intensity Calculation

/**
 * Smoothstep easing function for smooth transitions.
 * Maps input from 0-1 to smoothed 0-1 with ease-in-out.
 */
function smoothstep(x: number): number {
	x = Math.max(0, Math.min(1, x));
	return x * x * (3 - 2 * x);
}

/**
 * Calculates transport intensity for star count animation.
 * Returns 0 when landed, peaks at 1.0 at the midpoint of travel.
 * Creates a "hyperspace" effect where stars intensify during the journey midpoint.
 *
 * @param phase - Current journey phase
 * @param progressInStop - Progress within current stop
 * @returns Transport intensity (0-1), peaking at midpoint
 */
function calculateTransportIntensity(phase: JourneyPhase, progressInStop: number): number {
	switch (phase) {
		case 'LANDED_ORIGIN':
		case 'LANDED_DEST':
			return 0;

		case 'HEATING': {
			// Ramp up from 0 to ~0.15 during heating
			const heatingProgress =
				(progressInStop - PHASE_THRESHOLDS.heating) /
				(PHASE_THRESHOLDS.liftoff - PHASE_THRESHOLDS.heating);
			return smoothstep(heatingProgress) * 0.15;
		}

		case 'LIFTOFF': {
			// Continue ramping from 0.15 to ~0.4
			const liftoffProgress =
				(progressInStop - PHASE_THRESHOLDS.liftoff) /
				(PHASE_THRESHOLDS.cruise - PHASE_THRESHOLDS.liftoff);
			return 0.15 + smoothstep(liftoffProgress) * 0.25;
		}

		case 'CRUISE': {
			// Peak at midpoint (0.5 through cruise), creating a triangle wave
			// Cruise spans 0.3 to 0.7 in progressInStop (40% of the journey)
			const cruiseProgress =
				(progressInStop - PHASE_THRESHOLDS.cruise) /
				(PHASE_THRESHOLDS.approach - PHASE_THRESHOLDS.cruise);

			// Triangle wave: 0→1→0 through cruise phase
			// At cruiseProgress=0.5, intensity peaks at 1.0
			const triangleValue = cruiseProgress <= 0.5
				? cruiseProgress * 2  // 0 → 1 in first half
				: 2 - cruiseProgress * 2; // 1 → 0 in second half

			// Map from 0.4 (entry) through 1.0 (peak) back to 0.4 (exit)
			return 0.4 + smoothstep(triangleValue) * 0.6;
		}

		case 'APPROACH': {
			// Ramp down from ~0.4 to ~0.15
			const approachProgress =
				(progressInStop - PHASE_THRESHOLDS.approach) /
				(PHASE_THRESHOLDS.landing - PHASE_THRESHOLDS.approach);
			return 0.4 - smoothstep(approachProgress) * 0.25;
		}

		case 'LANDING': {
			// Final ramp down from ~0.15 to 0
			const landingProgress =
				(progressInStop - PHASE_THRESHOLDS.landing) / (1.0 - PHASE_THRESHOLDS.landing);
			return 0.15 - smoothstep(landingProgress) * 0.15;
		}

		default:
			return 0;
	}
}

/**
 * Calculates dynamic star count based on transport intensity.
 * Creates a "hyperspace" effect with more stars at journey midpoint.
 *
 * @param intensity - Transport intensity (0-1)
 * @param baseCount - Star count when landed (default 500)
 * @param peakCount - Star count at midpoint peak (default 6000)
 * @returns Interpolated star count
 */
function calculateDynamicStarCount(
	intensity: number,
	baseCount: number = 500,
	peakCount: number = 6000
): number {
	return Math.round(baseCount + intensity * (peakCount - baseCount));
}

//#endregion

//#region Zoom Calculation

/**
 * Calculates camera zoom level based on phase.
 * Lower values = closer, higher values = farther.
 *
 * @param phase - Current journey phase
 * @param progressInStop - Progress within current stop
 * @returns Zoom multiplier
 */
function calculateZoom(phase: JourneyPhase, progressInStop: number): number {
	switch (phase) {
		case 'LANDED_ORIGIN':
		case 'LANDED_DEST':
			return 1.0; // Close-up

		case 'HEATING':
			return 1.0 + progressInStop * 0.5; // Slight pull back

		case 'LIFTOFF': {
			// Dramatic zoom out
			const liftoffProgress =
				(progressInStop - PHASE_THRESHOLDS.liftoff) /
				(PHASE_THRESHOLDS.cruise - PHASE_THRESHOLDS.liftoff);
			return 1.5 + liftoffProgress * 8.5; // 1.5 -> 10
		}

		case 'CRUISE':
			return 10.0; // Wide view

		case 'APPROACH': {
			// Zoom back in
			const approachProgress =
				(progressInStop - PHASE_THRESHOLDS.approach) /
				(PHASE_THRESHOLDS.landing - PHASE_THRESHOLDS.approach);
			return 10.0 - approachProgress * 8.0; // 10 -> 2
		}

		case 'LANDING': {
			// Final zoom to close-up
			const landingProgress =
				(progressInStop - PHASE_THRESHOLDS.landing) / (1.0 - PHASE_THRESHOLDS.landing);
			return 2.0 - landingProgress * 1.0; // 2 -> 1
		}

		default:
			return 1.0;
	}
}

//#endregion

//#region Journey State Store

/**
 * Creates the journey state store using Svelte 5 runes.
 * All state is reactive and derived values update automatically.
 */
function createJourneyState() {
	// Core reactive state
	let scrollProgress = $state(0);
	let simulationTime = $state(Date.now());
	let journeyRoute = $state<JourneyStop[]>(DEFAULT_JOURNEY_ROUTE);
	let isInitialized = $state(false);

	// Derived: Current stop
	const currentStopData = $derived(findCurrentStop(scrollProgress, journeyRoute));
	const currentStop = $derived(currentStopData.stop);
	const currentStopIndex = $derived(currentStopData.index);

	// Derived: Progress within current stop
	const progressInStop = $derived(calculateProgressInStop(scrollProgress, currentStop));

	// Derived: Is this the last stop?
	const isLastStop = $derived(currentStopIndex === journeyRoute.length - 1);

	// Derived: Current phase
	const phase = $derived(calculatePhaseFromProgress(progressInStop, isLastStop));

	// Derived: Previous and next stops
	const previousStop = $derived(
		currentStopIndex > 0 ? journeyRoute[currentStopIndex - 1] : null
	);
	const nextStop = $derived(
		currentStopIndex < journeyRoute.length - 1 ? journeyRoute[currentStopIndex + 1] : null
	);

	// Derived: Heat state
	const rocketHeat = $derived(calculateHeat(phase, progressInStop));
	const emissiveColor = $derived(calculateEmissiveColor(rocketHeat));

	// Derived: Zoom level
	const zoomLevel = $derived(calculateZoom(phase, progressInStop));

	// Derived: Is content visible (landed phases)
	const isContentVisible = $derived(phase === 'LANDED_ORIGIN' || phase === 'LANDED_DEST');

	// Derived: Current section name
	const currentSection = $derived(currentStop.section);

	// Derived: Rocket should be visible
	const isRocketVisible = $derived(phase !== 'LANDED_ORIGIN' && phase !== 'LANDED_DEST');

	// Derived: Camera shake intensity (for heating phase)
	const cameraShakeIntensity = $derived(phase === 'HEATING' ? rocketHeat * 0.02 : 0);

	// Derived: Transport intensity (0 at landed, 1 at midpoint) for hyperspace star effect
	const transportIntensity = $derived(calculateTransportIntensity(phase, progressInStop));

	// Derived: Dynamic star count based on transport intensity
	const dynamicStarCount = $derived(calculateDynamicStarCount(transportIntensity));

	return {
		// Getters for reactive values
		get scrollProgress() {
			return scrollProgress;
		},
		get simulationTime() {
			return simulationTime;
		},
		get phase() {
			return phase;
		},
		get currentStop() {
			return currentStop;
		},
		get currentStopIndex() {
			return currentStopIndex;
		},
		get progressInStop() {
			return progressInStop;
		},
		get previousStop() {
			return previousStop;
		},
		get nextStop() {
			return nextStop;
		},
		get rocketHeat() {
			return rocketHeat;
		},
		get emissiveColor() {
			return emissiveColor;
		},
		get zoomLevel() {
			return zoomLevel;
		},
		get isContentVisible() {
			return isContentVisible;
		},
		get currentSection() {
			return currentSection;
		},
		get isRocketVisible() {
			return isRocketVisible;
		},
		get cameraShakeIntensity() {
			return cameraShakeIntensity;
		},
		get isLastStop() {
			return isLastStop;
		},
		get journeyRoute() {
			return journeyRoute;
		},
		get isInitialized() {
			return isInitialized;
		},
		get transportIntensity() {
			return transportIntensity;
		},
		get dynamicStarCount() {
			return dynamicStarCount;
		},

		// Setters
		set scrollProgress(value: number) {
			scrollProgress = Math.max(0, Math.min(1, value));
		},
		set simulationTime(value: number) {
			simulationTime = value;
		},

		// Methods
		/**
		 * Updates the journey route configuration.
		 */
		setJourneyRoute(route: JourneyStop[]) {
			journeyRoute = route;
		},

		/**
		 * Marks the journey as initialized (canvas ready).
		 */
		setInitialized(value: boolean) {
			isInitialized = value;
		},

		/**
		 * Gets the progress within a specific phase.
		 * Useful for animating phase-specific effects.
		 */
		getPhaseProgress(targetPhase: JourneyPhase): number {
			if (phase !== targetPhase) return 0;

			switch (targetPhase) {
				case 'HEATING':
					return (
						(progressInStop - PHASE_THRESHOLDS.heating) /
						(PHASE_THRESHOLDS.liftoff - PHASE_THRESHOLDS.heating)
					);
				case 'LIFTOFF':
					return (
						(progressInStop - PHASE_THRESHOLDS.liftoff) /
						(PHASE_THRESHOLDS.cruise - PHASE_THRESHOLDS.liftoff)
					);
				case 'CRUISE':
					return (
						(progressInStop - PHASE_THRESHOLDS.cruise) /
						(PHASE_THRESHOLDS.approach - PHASE_THRESHOLDS.cruise)
					);
				case 'APPROACH':
					return (
						(progressInStop - PHASE_THRESHOLDS.approach) /
						(PHASE_THRESHOLDS.landing - PHASE_THRESHOLDS.approach)
					);
				case 'LANDING':
					return (progressInStop - PHASE_THRESHOLDS.landing) / (1.0 - PHASE_THRESHOLDS.landing);
				default:
					return 1;
			}
		},

		/**
		 * Gets data about all stops for navigation UI.
		 */
		getAllStops(): Array<{ stop: JourneyStop; index: number; isActive: boolean; isComplete: boolean }> {
			return journeyRoute.map((stop, index) => ({
				stop,
				index,
				isActive: index === currentStopIndex,
				isComplete: scrollProgress > stop.scrollEnd
			}));
		},

		/**
		 * Jumps to a specific stop (for navigation).
		 */
		jumpToStop(stopIndex: number) {
			if (stopIndex < 0 || stopIndex >= journeyRoute.length) return;
			const stop = journeyRoute[stopIndex];
			scrollProgress = stop.scrollStart;
		}
	};
}

//#endregion

//#region Export

/**
 * Global journey state instance.
 * Import this in components to access reactive journey state.
 *
 * @example
 * ```svelte
 * <script>
 *   import { journey } from '$lib/stores/journey.svelte';
 *
 *   // Reactive access to journey state
 *   $: console.log(journey.phase);
 * </script>
 * ```
 */
export const journey = createJourneyState();

//#endregion
