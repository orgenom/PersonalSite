<script lang="ts">
	/**
	 * Rocket component - the spacecraft that travels through the solar system.
	 *
	 * Features:
	 * - Procedural geometry (cone nose, cylinder body, fins)
	 * - Heat effect with emissive material
	 * - Engine exhaust glow
	 * - Launch/landing animations
	 * - Follows spline path with proper orientation
	 */
	import { T, useTask } from '@threlte/core';
	import {
		Vector3,
		Color,
		AdditiveBlending,
		type Group,
		type Mesh,
		Euler,
		Quaternion,
		MathUtils
	} from 'three';
	import type { JourneyPhase, JourneyStop, Position3D, RocketTransform } from '$lib/types/solar-system';
	import { getOrCreatePath, getRocketTransform, scrollToPathProgress } from '$lib/utils/spline-path';
	import { getCurrentJulianDate, getPlanetPosition, getPlanetRadius } from '$lib/utils/orbital-mechanics';

	//#region Props
	interface Props {
		/** Current scroll progress (0-1) */
		scrollProgress: number;
		/** Current journey phase */
		phase: JourneyPhase;
		/** Progress within the current phase (0-1) */
		phaseProgress: number;
		/** Heat intensity (0-1) */
		heatIntensity: number;
		/** Journey route for path calculation */
		journeyRoute: JourneyStop[];
		/** Julian date for orbital calculations */
		julianDate?: number;
		/** Rocket scale multiplier */
		scale?: number;
		/** Whether animations are enabled */
		animate?: boolean;
		/** Whether reduced motion is preferred (skips heat and particle effects) */
		prefersReducedMotion?: boolean;
		/** Whether the rocket is visible */
		visible?: boolean;
		/** Debug mode */
		debug?: boolean;
	}

	let {
		scrollProgress,
		phase,
		phaseProgress,
		heatIntensity,
		journeyRoute,
		julianDate,
		scale = 1,
		animate = true,
		prefersReducedMotion = false,
		visible = true,
		debug = false
	}: Props = $props();
	//#endregion

	//#region State
	let rocketGroup = $state<Group | undefined>(undefined);
	let elapsedTime = $state(0);
	let currentRotation = $state(new Quaternion());
	let exhaustFlicker = $state(1.0);
	//#endregion

	//#region Rocket Geometry Constants
	const NOSE_HEIGHT = 1.5;
	const NOSE_RADIUS = 0.4;
	const BODY_HEIGHT = 3.0;
	const BODY_RADIUS = 0.4;
	const FIN_WIDTH = 0.8;
	const FIN_HEIGHT = 1.2;
	const FIN_DEPTH = 0.1;
	//#endregion

	//#region Computed Values
	const jd = $derived(julianDate ?? getCurrentJulianDate());

	// Get the journey path
	const pathResult = $derived(getOrCreatePath(journeyRoute, jd));

	// Calculate path progress from scroll progress
	const pathProgress = $derived(scrollToPathProgress(scrollProgress, journeyRoute));

	// Get rocket transform on the path
	const rocketTransform = $derived(getRocketTransform(pathResult.curve, pathProgress));

	// Get current planet for launch/landing reference
	const currentPlanet = $derived.by(() => {
		for (const stop of journeyRoute) {
			if (scrollProgress >= stop.scrollStart && scrollProgress < stop.scrollEnd) {
				return stop.planet;
			}
		}
		return journeyRoute[journeyRoute.length - 1].planet;
	});

	const planetPosition = $derived(getPlanetPosition(currentPlanet, jd));
	const planetRadius = $derived(getPlanetRadius(currentPlanet));

	// Calculate rocket position with launch/landing offset
	const rocketPosition = $derived.by((): Position3D => {
		const basePos = rocketTransform.position;

		// During LANDED phases, position on planet surface
		if (phase === 'LANDED_ORIGIN' || phase === 'LANDED_DEST') {
			// Position on top of planet
			return {
				x: planetPosition.x,
				y: planetPosition.y + planetRadius + BODY_HEIGHT * scale * 0.5,
				z: planetPosition.z
			};
		}

		// During LIFTOFF, interpolate from surface to path
		if (phase === 'LIFTOFF') {
			const surfaceY = planetPosition.y + planetRadius + BODY_HEIGHT * scale * 0.5;
			const pathY = basePos.y;
			const liftoffHeight = surfaceY + (pathY - surfaceY) * phaseProgress;

			// Also interpolate X and Z
			const t = phaseProgress;
			return {
				x: planetPosition.x + (basePos.x - planetPosition.x) * t,
				y: liftoffHeight + phaseProgress * 10, // Extra lift
				z: planetPosition.z + (basePos.z - planetPosition.z) * t
			};
		}

		// During LANDING, interpolate from path to surface
		if (phase === 'LANDING') {
			// Find destination planet
			const destPlanet = journeyRoute.find(
				(s) => scrollProgress >= s.scrollStart && scrollProgress < s.scrollEnd
			)?.planet ?? currentPlanet;
			const destPos = getPlanetPosition(destPlanet, jd);
			const destRadius = getPlanetRadius(destPlanet);
			const surfaceY = destPos.y + destRadius + BODY_HEIGHT * scale * 0.5;

			const t = phaseProgress;
			return {
				x: basePos.x + (destPos.x - basePos.x) * t,
				y: basePos.y + (surfaceY - basePos.y) * t,
				z: basePos.z + (destPos.z - basePos.z) * t
			};
		}

		// During HEATING, slight hover above surface
		if (phase === 'HEATING') {
			const hoverHeight = 0.5 + phaseProgress * 2; // Gradually rise
			return {
				x: planetPosition.x,
				y: planetPosition.y + planetRadius + BODY_HEIGHT * scale * 0.5 + hoverHeight,
				z: planetPosition.z
			};
		}

		// Default: follow path
		return basePos;
	});

	// Calculate rocket orientation
	const rocketRotation = $derived.by((): [number, number, number] => {
		// During LANDED, point straight up
		if (phase === 'LANDED_ORIGIN' || phase === 'LANDED_DEST') {
			return [0, 0, 0];
		}

		// During HEATING, slight wobble and start tilting
		if (phase === 'HEATING') {
			const wobble = Math.sin(elapsedTime * 10) * 0.02 * heatIntensity;
			const tilt = phaseProgress * 0.3; // Start tilting forward
			return [tilt + wobble, wobble, wobble];
		}

		// During flight, orient to travel direction
		const lookAt = rocketTransform.lookAt;
		const pos = rocketTransform.position;

		// Calculate direction vector
		const dirX = lookAt.x - pos.x;
		const dirY = lookAt.y - pos.y;
		const dirZ = lookAt.z - pos.z;

		// Calculate pitch (rotation around X axis)
		const horizontalDist = Math.sqrt(dirX * dirX + dirZ * dirZ);
		const pitch = Math.atan2(dirY, horizontalDist);

		// Calculate yaw (rotation around Y axis)
		const yaw = Math.atan2(dirX, dirZ);

		// Bank angle from path
		const bank = rocketTransform.bankAngle ?? 0;

		// During LIFTOFF, interpolate from upright to flight orientation
		if (phase === 'LIFTOFF') {
			const t = phaseProgress;
			return [pitch * t, yaw * t, bank * t];
		}

		// During LANDING, return to upright
		if (phase === 'LANDING') {
			const t = 1 - phaseProgress;
			return [pitch * t, yaw, bank * t];
		}

		return [pitch, yaw, bank];
	});

	// Heat colors (cool → hot)
	// When reduced motion is preferred, skip heat color changes entirely
	const heatColor = $derived.by(() => {
		// Skip heat effect for reduced motion
		if (prefersReducedMotion) return new Color('#c0c0c0'); // Always silver

		if (heatIntensity <= 0) return new Color('#c0c0c0'); // Silver
		if (heatIntensity < 0.3) return new Color('#ff6600'); // Orange
		if (heatIntensity < 0.6) return new Color('#ff3300'); // Red-orange
		if (heatIntensity < 0.8) return new Color('#ff0000'); // Red
		if (heatIntensity < 0.95) return new Color('#ff6666'); // Light red
		return new Color('#ffccaa'); // Near white-hot
	});

	// Emissive intensity based on heat
	// Skip emissive effect for reduced motion
	const emissiveIntensity = $derived(prefersReducedMotion ? 0 : heatIntensity * 2);

	// Engine exhaust intensity
	// Reduce particle effects for reduced motion (show minimal steady glow instead of dynamic flames)
	const exhaustIntensity = $derived.by(() => {
		// For reduced motion, show a minimal static indicator instead of dynamic flames
		if (prefersReducedMotion) {
			// Only show minimal exhaust during active flight phases
			switch (phase) {
				case 'LIFTOFF':
				case 'CRUISE':
					return 0.3; // Minimal steady glow
				default:
					return 0;
			}
		}

		switch (phase) {
			case 'LANDED_ORIGIN':
			case 'LANDED_DEST':
				return 0;
			case 'HEATING':
				return 0.3 + phaseProgress * 0.4; // Flickering
			case 'LIFTOFF':
				return 1.0; // Full power
			case 'CRUISE':
				return 0.8;
			case 'APPROACH':
				return 0.5 - phaseProgress * 0.3;
			case 'LANDING':
				return 0.2 * (1 - phaseProgress);
			default:
				return 0;
		}
	});

	// Exhaust glow size
	const exhaustSize = $derived(2 + exhaustIntensity * 3);

	// Glow light intensity
	const glowIntensity = $derived(exhaustIntensity * 5 + heatIntensity * 3);
	//#endregion

	//#region Animation Loop
	useTask((delta) => {
		if (!animate) return;

		elapsedTime += delta;

		// Exhaust flicker effect during heating
		// Disable flicker for reduced motion - keep steady
		if (phase === 'HEATING' && !prefersReducedMotion) {
			exhaustFlicker = 0.7 + Math.random() * 0.3;
		} else {
			exhaustFlicker = 1.0;
		}

		// Debug logging
		if (debug && Math.floor(elapsedTime * 2) % 2 === 0) {
			console.log('Rocket State:', {
				phase,
				position: rocketPosition,
				heat: heatIntensity.toFixed(2),
				exhaust: exhaustIntensity.toFixed(2),
				reducedMotion: prefersReducedMotion
			});
		}
	});
	//#endregion
</script>

{#if visible}
	<T.Group
		bind:ref={rocketGroup}
		position={[rocketPosition.x, rocketPosition.y, rocketPosition.z]}
		rotation={rocketRotation}
		scale={[scale, scale, scale]}
	>
		<!-- Rocket Body -->
		<T.Group rotation.x={-Math.PI / 2}>
			<!-- Nose Cone -->
			<T.Mesh position={[0, 0, BODY_HEIGHT / 2 + NOSE_HEIGHT / 2]}>
				<T.ConeGeometry args={[NOSE_RADIUS, NOSE_HEIGHT, 16]} />
				<T.MeshStandardMaterial
					color="#e0e0e0"
					metalness={0.8}
					roughness={0.3}
					emissive={heatColor}
					emissiveIntensity={emissiveIntensity * 0.5}
				/>
			</T.Mesh>

			<!-- Main Body -->
			<T.Mesh>
				<T.CylinderGeometry args={[BODY_RADIUS, BODY_RADIUS, BODY_HEIGHT, 16]} />
				<T.MeshStandardMaterial
					color="#d0d0d0"
					metalness={0.7}
					roughness={0.4}
					emissive={heatColor}
					emissiveIntensity={emissiveIntensity}
				/>
			</T.Mesh>

			<!-- Engine Section (darker) -->
			<T.Mesh position={[0, 0, -BODY_HEIGHT / 2 - 0.3]}>
				<T.CylinderGeometry args={[BODY_RADIUS * 0.9, BODY_RADIUS * 1.1, 0.6, 16]} />
				<T.MeshStandardMaterial
					color="#404040"
					metalness={0.9}
					roughness={0.2}
					emissive={heatColor}
					emissiveIntensity={emissiveIntensity * 1.5}
				/>
			</T.Mesh>

			<!-- Fins (4 of them) -->
			{#each [0, 90, 180, 270] as angle}
				<T.Group rotation.z={MathUtils.degToRad(angle)}>
					<T.Mesh
						position={[BODY_RADIUS + FIN_WIDTH / 2 - 0.1, 0, -BODY_HEIGHT / 2 + FIN_HEIGHT / 2 - 0.2]}
						rotation.y={Math.PI / 2}
					>
						<T.BoxGeometry args={[FIN_DEPTH, FIN_HEIGHT, FIN_WIDTH]} />
						<T.MeshStandardMaterial
							color="#808080"
							metalness={0.6}
							roughness={0.5}
							emissive={heatColor}
							emissiveIntensity={emissiveIntensity * 0.3}
						/>
					</T.Mesh>
				</T.Group>
			{/each}

			<!-- Window/Porthole -->
			<T.Mesh position={[0, BODY_RADIUS + 0.01, BODY_HEIGHT / 4]} rotation.x={Math.PI / 2}>
				<T.CircleGeometry args={[0.15, 16]} />
				<T.MeshStandardMaterial
					color="#88ccff"
					emissive="#4488ff"
					emissiveIntensity={0.5}
					metalness={0.1}
					roughness={0.1}
				/>
			</T.Mesh>
		</T.Group>

		<!-- Engine Exhaust Glow (Sprite) -->
		{#if exhaustIntensity > 0}
			<T.Group position={[0, -BODY_HEIGHT / 2 - 1.0, 0]}>
				<!-- Main exhaust flame -->
				<T.Sprite scale={[exhaustSize * exhaustFlicker, exhaustSize * 1.5 * exhaustFlicker, 1]}>
					<T.SpriteMaterial
						color="#ff6600"
						transparent
						opacity={exhaustIntensity * 0.8 * exhaustFlicker}
						blending={AdditiveBlending}
						depthWrite={false}
					/>
				</T.Sprite>

				<!-- Inner hot core -->
				<T.Sprite
					position={[0, 0.3, 0]}
					scale={[exhaustSize * 0.5 * exhaustFlicker, exhaustSize * 0.8 * exhaustFlicker, 1]}
				>
					<T.SpriteMaterial
						color="#ffff88"
						transparent
						opacity={exhaustIntensity * 0.9 * exhaustFlicker}
						blending={AdditiveBlending}
						depthWrite={false}
					/>
				</T.Sprite>

				<!-- Outer glow -->
				<T.Sprite scale={[exhaustSize * 2, exhaustSize * 2.5, 1]}>
					<T.SpriteMaterial
						color="#ff3300"
						transparent
						opacity={exhaustIntensity * 0.3 * exhaustFlicker}
						blending={AdditiveBlending}
						depthWrite={false}
					/>
				</T.Sprite>

				<!-- Engine glow point light -->
				<T.PointLight
					color="#ff6600"
					intensity={glowIntensity}
					distance={50}
					decay={2}
				/>
			</T.Group>
		{/if}

		<!-- Heat glow point light (under rocket during heating) -->
		{#if heatIntensity > 0.1}
			<T.PointLight
				position={[0, -1, 0]}
				color={heatColor}
				intensity={heatIntensity * 8}
				distance={30}
				decay={2}
			/>
		{/if}
	</T.Group>
{/if}
