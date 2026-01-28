<script lang="ts">
	/**
	 * CustomDestination component - renders user-defined celestial bodies.
	 * Supports portals, stations, asteroids, and custom planets/moons.
	 */
	import { T, useTask } from '@threlte/core';
	import { Color, DoubleSide, AdditiveBlending } from 'three';
	import type { CustomDestination, Position3D } from '$lib/types/solar-system';
	import { calculateDestinationPosition } from '$lib/data/custom-destinations';
	import { getCurrentJulianDate } from '$lib/utils/orbital-mechanics';

	//#region Props
	interface Props {
		/** Destination configuration */
		destination: CustomDestination;
		/** Current simulation time (ms since epoch) */
		simulationTime: number;
		/** Julian date for orbital calculations */
		julianDate?: number;
		/** Whether to animate */
		animate?: boolean;
		/** Whether reduced motion is preferred */
		prefersReducedMotion?: boolean;
		/** Click handler */
		onClick?: (destination: CustomDestination) => void;
		/** Hover handler */
		onHover?: (destination: CustomDestination, hovering: boolean) => void;
	}

	let {
		destination,
		simulationTime,
		julianDate,
		animate = true,
		prefersReducedMotion = false,
		onClick,
		onHover
	}: Props = $props();
	//#endregion

	//#region Computed
	const jd = $derived(julianDate ?? getCurrentJulianDate());
	const position = $derived(calculateDestinationPosition(destination, simulationTime, jd));
	const color = $derived(new Color(destination.color ?? '#888888'));
	const isEmissive = $derived(destination.emissive ?? false);
	//#endregion

	//#region State
	let rotation = $state(0);
	let pulseScale = $state(1.0);
	let isHovered = $state(false);
	//#endregion

	//#region Animation
	useTask((delta) => {
		if (!animate || prefersReducedMotion) return;

		// Rotate all objects slowly
		rotation += delta * 0.5;

		// Pulse effect for emissive objects
		if (isEmissive) {
			pulseScale = 1.0 + Math.sin(rotation * 2) * 0.1;
		}
	});
	//#endregion

	//#region Interaction
	function handleClick() {
		onClick?.(destination);
	}

	function handlePointerEnter() {
		isHovered = true;
		onHover?.(destination, true);
	}

	function handlePointerLeave() {
		isHovered = false;
		onHover?.(destination, false);
	}
	//#endregion

	//#region Scale
	const hoverScale = $derived(isHovered ? 1.2 : 1.0);
	const finalScale = $derived(pulseScale * hoverScale);
	//#endregion
</script>

<T.Group
	position={[position.x, position.y, position.z]}
	onclick={handleClick}
	onpointerenter={handlePointerEnter}
	onpointerleave={handlePointerLeave}
>
	{#if destination.type === 'portal'}
		<!-- Portal: Torus with glow effect -->
		<T.Group rotation.y={rotation}>
			<!-- Main torus -->
			<T.Mesh rotation.x={Math.PI / 2} scale={[finalScale, finalScale, finalScale]}>
				<T.TorusGeometry args={[destination.radius, destination.radius * 0.15, 16, 32]} />
				<T.MeshBasicMaterial
					color={color}
					transparent
					opacity={0.9}
				/>
			</T.Mesh>

			<!-- Inner glow -->
			<T.Mesh rotation.x={Math.PI / 2} scale={[finalScale * 0.9, finalScale * 0.9, finalScale * 0.9]}>
				<T.TorusGeometry args={[destination.radius, destination.radius * 0.3, 8, 24]} />
				<T.MeshBasicMaterial
					color={color}
					transparent
					opacity={0.3}
					blending={AdditiveBlending}
					depthWrite={false}
				/>
			</T.Mesh>

			<!-- Point light for glow -->
			<T.PointLight
				color={destination.color}
				intensity={isEmissive ? 2 * pulseScale : 1}
				distance={destination.radius * 10}
				decay={2}
			/>
		</T.Group>

	{:else if destination.type === 'station'}
		<!-- Station: Cylinder with solar panels -->
		<T.Group rotation.y={rotation}>
			<!-- Main body (cylinder) -->
			<T.Mesh scale={[finalScale, finalScale, finalScale]}>
				<T.CylinderGeometry args={[destination.radius * 0.4, destination.radius * 0.4, destination.radius * 2, 8]} />
				<T.MeshStandardMaterial
					color={color}
					metalness={0.8}
					roughness={0.3}
				/>
			</T.Mesh>

			<!-- Solar panel 1 -->
			<T.Mesh
				position={[destination.radius * 1.2 * finalScale, 0, 0]}
				scale={[finalScale, finalScale, finalScale]}
			>
				<T.BoxGeometry args={[destination.radius * 1.5, destination.radius * 0.1, destination.radius * 0.8]} />
				<T.MeshStandardMaterial
					color="#1a237e"
					metalness={0.9}
					roughness={0.2}
				/>
			</T.Mesh>

			<!-- Solar panel 2 -->
			<T.Mesh
				position={[-destination.radius * 1.2 * finalScale, 0, 0]}
				scale={[finalScale, finalScale, finalScale]}
			>
				<T.BoxGeometry args={[destination.radius * 1.5, destination.radius * 0.1, destination.radius * 0.8]} />
				<T.MeshStandardMaterial
					color="#1a237e"
					metalness={0.9}
					roughness={0.2}
				/>
			</T.Mesh>
		</T.Group>

	{:else if destination.type === 'asteroid'}
		<!-- Asteroid: Low-poly rock -->
		<T.Mesh
			rotation.x={rotation * 0.3}
			rotation.y={rotation}
			rotation.z={rotation * 0.2}
			scale={[finalScale, finalScale * 0.8, finalScale * 0.9]}
		>
			<T.IcosahedronGeometry args={[destination.radius, 0]} />
			<T.MeshStandardMaterial
				color={color}
				roughness={0.95}
				metalness={0.0}
				flatShading
			/>
		</T.Mesh>

	{:else}
		<!-- Default (planet/moon): Sphere -->
		<T.Mesh rotation.y={rotation} scale={[finalScale, finalScale, finalScale]}>
			<T.SphereGeometry args={[destination.radius, 32, 16]} />
			<T.MeshStandardMaterial
				color={color}
				roughness={0.7}
				metalness={0.0}
				emissive={isEmissive ? color : undefined}
				emissiveIntensity={isEmissive ? 0.5 : 0}
			/>
		</T.Mesh>
	{/if}
</T.Group>
