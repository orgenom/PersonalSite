<script lang="ts">
	/**
	 * CameraController component - manages camera position, orientation, and effects.
	 *
	 * Binds to the journey state and spline path to create a cinematic camera
	 * that follows the rocket through the solar system with phase-based behaviors:
	 * - LANDED: Close-up orbit around planet
	 * - HEATING: Slight shake effect, pulling back
	 * - LIFTOFF: Dramatic zoom out
	 * - CRUISE: Wide view following rocket
	 * - APPROACH: Zoom in to destination
	 * - LANDING: Close-up of destination
	 */
	import { T, useThrelte, useTask } from '@threlte/core';
	import { Vector3, type PerspectiveCamera } from 'three';
	import type { JourneyPhase, JourneyStop, Position3D } from '$lib/types/solar-system';
	import {
		getCameraShakeOffset,
		getTheatricalZoom,
		getCameraOffsetConfig,
		smoothDamp,
		getFovForZoom
	} from '$lib/utils/camera-utils';
	import {
		getOrCreatePath,
		getRocketTransform,
		scrollToPathProgress
	} from '$lib/utils/spline-path';
	import { getPlanetPosition, getPlanetRadius } from '$lib/utils/orbital-mechanics';
	import { getCurrentJulianDate } from '$lib/utils/orbital-mechanics';

	//#region Props
	interface Props {
		/** Current scroll progress (0-1) */
		scrollProgress: number;
		/** Current journey phase */
		phase: JourneyPhase;
		/** Progress within the current phase (0-1) */
		phaseProgress: number;
		/** Journey stops configuration */
		journeyRoute: JourneyStop[];
		/** Current simulation time in ms */
		simulationTime: number;
		/** Julian date for orbital calculations */
		julianDate?: number;
		/** Camera shake intensity from journey state */
		cameraShakeIntensity?: number;
		/** Whether camera shake is enabled */
		enableShake?: boolean;
		/** Base field of view */
		baseFov?: number;
		/** Camera smoothing factor (higher = slower) */
		smoothing?: number;
		/** Whether animations are enabled */
		animate?: boolean;
		/** Debug mode - log camera state */
		debug?: boolean;
	}

	let {
		scrollProgress,
		phase,
		phaseProgress,
		journeyRoute,
		simulationTime,
		julianDate,
		cameraShakeIntensity = 0,
		enableShake = true,
		baseFov = 60,
		smoothing = 0.1,
		animate = true,
		debug = false
	}: Props = $props();
	//#endregion

	//#region State
	let cameraRef = $state<PerspectiveCamera | undefined>(undefined);
	let currentPosition = $state<Position3D>({ x: 0, y: 50, z: 150 });
	let currentLookAt = $state<Position3D>({ x: 0, y: 0, z: 0 });
	let elapsedTime = $state(0);
	//#endregion

	//#region Computed Values
	const jd = $derived(julianDate ?? getCurrentJulianDate());

	// Get the journey path
	const pathResult = $derived(getOrCreatePath(journeyRoute, jd));

	// Calculate path progress from scroll progress
	const pathProgress = $derived(scrollToPathProgress(scrollProgress, journeyRoute));

	// Get rocket transform on the path
	const rocketTransform = $derived(getRocketTransform(pathResult.curve, pathProgress));

	// Get current and next planet positions
	const currentPlanet = $derived.by(() => {
		// Find which stop we're in
		for (const stop of journeyRoute) {
			if (scrollProgress >= stop.scrollStart && scrollProgress < stop.scrollEnd) {
				return stop.planet;
			}
		}
		return journeyRoute[journeyRoute.length - 1].planet;
	});

	const currentPlanetPosition = $derived(getPlanetPosition(currentPlanet, jd));
	const currentPlanetRadius = $derived(getPlanetRadius(currentPlanet));

	// Get camera offset configuration for current phase
	const offsetConfig = $derived(getCameraOffsetConfig(phase, elapsedTime));

	// Calculate theatrical zoom
	const theatricalZoom = $derived(getTheatricalZoom(phase, phaseProgress));

	// Calculate shake offset
	const shakeOffset = $derived.by(() => {
		if (!enableShake || cameraShakeIntensity <= 0) {
			return { x: 0, y: 0, z: 0 };
		}
		return getCameraShakeOffset(elapsedTime, cameraShakeIntensity);
	});

	// Calculate target camera position
	const targetPosition = $derived.by((): Position3D => {
		const zoom = theatricalZoom;
		const config = offsetConfig;

		if (config.followRocket) {
			// Follow rocket position
			const rocketPos = rocketTransform.position;
			const lookAtPos = rocketTransform.lookAt;

			// Calculate direction from rocket to lookAt
			const dirX = lookAtPos.x - rocketPos.x;
			const dirY = lookAtPos.y - rocketPos.y;
			const dirZ = lookAtPos.z - rocketPos.z;
			const dirLen = Math.sqrt(dirX * dirX + dirY * dirY + dirZ * dirZ);

			// Normalize direction
			const normDirX = dirLen > 0 ? dirX / dirLen : 0;
			const normDirY = dirLen > 0 ? dirY / dirLen : 0;
			const normDirZ = dirLen > 0 ? dirZ / dirLen : 1;

			// Position camera behind and above the rocket
			const distance = 30 * zoom * config.distance;
			const height = 10 * zoom * config.heightFactor;

			return {
				x: rocketPos.x - normDirX * distance + shakeOffset.x,
				y: rocketPos.y + height + shakeOffset.y,
				z: rocketPos.z - normDirZ * distance + shakeOffset.z
			};
		} else {
			// Orbit around planet
			const planetPos = currentPlanetPosition;
			const radius = currentPlanetRadius;
			const orbitDist = radius * 5 * zoom * config.distance;
			const height = radius * 2 * zoom * config.heightFactor;

			return {
				x: planetPos.x + Math.cos(config.orbitAngle) * orbitDist + shakeOffset.x,
				y: planetPos.y + height + shakeOffset.y,
				z: planetPos.z + Math.sin(config.orbitAngle) * orbitDist + shakeOffset.z
			};
		}
	});

	// Calculate target look-at position
	const targetLookAt = $derived.by((): Position3D => {
		if (offsetConfig.followRocket) {
			// Look at rocket (slightly ahead)
			const rocketPos = rocketTransform.position;
			const lookAtPos = rocketTransform.lookAt;

			// Look slightly ahead of the rocket
			return {
				x: (rocketPos.x + lookAtPos.x) / 2,
				y: (rocketPos.y + lookAtPos.y) / 2,
				z: (rocketPos.z + lookAtPos.z) / 2
			};
		} else {
			// Look at planet center
			return currentPlanetPosition;
		}
	});

	// Calculate FOV based on zoom
	const fov = $derived(getFovForZoom(theatricalZoom, baseFov));
	//#endregion

	//#region Animation Loop
	useTask((delta) => {
		if (!animate) return;

		// Update elapsed time
		elapsedTime += delta;

		// Smooth camera movement
		currentPosition = smoothDamp(currentPosition, targetPosition, smoothing, delta);
		currentLookAt = smoothDamp(currentLookAt, targetLookAt, smoothing, delta);

		// Update camera
		if (cameraRef) {
			// Set position
			cameraRef.position.set(currentPosition.x, currentPosition.y, currentPosition.z);

			// Look at target
			cameraRef.lookAt(new Vector3(currentLookAt.x, currentLookAt.y, currentLookAt.z));

			// Update FOV (smooth transition)
			const targetFov = getFovForZoom(theatricalZoom, baseFov);
			cameraRef.fov += (targetFov - cameraRef.fov) * delta * 2;
			cameraRef.updateProjectionMatrix();
		}

		// Debug logging
		if (debug && Math.floor(elapsedTime * 10) % 10 === 0) {
			console.log('Camera State:', {
				phase,
				phaseProgress: phaseProgress.toFixed(2),
				zoom: theatricalZoom.toFixed(2),
				shake: cameraShakeIntensity.toFixed(3),
				fov: cameraRef?.fov.toFixed(1)
			});
		}
	});
	//#endregion

	//#region Initialize Position
	$effect(() => {
		// Initialize camera position when component mounts
		currentPosition = targetPosition;
		currentLookAt = targetLookAt;
	});
	//#endregion
</script>

<T.PerspectiveCamera
	bind:ref={cameraRef}
	makeDefault
	position={[currentPosition.x, currentPosition.y, currentPosition.z]}
	fov={fov}
	near={0.1}
	far={1000000}
/>
