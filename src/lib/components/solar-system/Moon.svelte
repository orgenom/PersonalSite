<script lang="ts">
	/**
	 * Moon component - renders a moon orbiting a parent planet.
	 * Calculates orbital position based on simulation time.
	 */
	import { T, useTask } from '@threlte/core';
	import { useTexture } from '@threlte/extras';
	import { SRGBColorSpace, Color, type Texture } from 'three';
	import type { MoonData, Position3D, TextureResolution } from '$lib/types/solar-system';
	import { scaleMoonRadius, scaleMoonOrbitalRadius, getMoonOffset } from '$lib/data/moons';

	//#region Props
	interface Props {
		/** Moon data from moons.ts */
		moon: MoonData;
		/** Parent planet's world position */
		parentPosition: Position3D;
		/** Current simulation time (ms since epoch) */
		simulationTime: number;
		/** Texture resolution to use */
		textureResolution?: TextureResolution;
		/** Whether to enable orbital animation */
		animate?: boolean;
		/** Whether reduced motion is preferred */
		prefersReducedMotion?: boolean;
		/** Sphere geometry segments */
		segments?: number;
		/** Click handler */
		onClick?: (moonId: string) => void;
	}

	let {
		moon,
		parentPosition,
		simulationTime,
		textureResolution = '1k',
		animate = true,
		prefersReducedMotion = false,
		segments = 16,
		onClick
	}: Props = $props();
	//#endregion

	//#region Computed
	const moonRadius = $derived(scaleMoonRadius(moon.radius));
	const orbitalRadius = $derived(scaleMoonOrbitalRadius(moon.orbitalRadius, moon.parent));

	// Calculate moon's orbital position
	const moonPosition = $derived.by(() => {
		// Get offset from parent (in scaled units)
		const offset = getMoonOffset(moon, simulationTime);

		// Scale the offset
		const scaledOffset = {
			x: offset.x * 0.00002,
			y: offset.y * 0.00002,
			z: offset.z * 0.00002
		};

		// Adjust scale based on parent planet
		const scaleMultipliers: Record<string, number> = {
			earth: 1.0,
			mars: 2.0,
			jupiter: 0.8,
			saturn: 0.8,
			neptune: 1.0
		};
		const multiplier = scaleMultipliers[moon.parent] ?? 1.0;

		return {
			x: parentPosition.x + scaledOffset.x * multiplier,
			y: parentPosition.y + scaledOffset.y * multiplier,
			z: parentPosition.z + scaledOffset.z * multiplier
		};
	});
	//#endregion

	//#region State
	let moonTexture = $state<Texture | null>(null);
	let rotationY = $state(0);
	//#endregion

	//#region Texture Loading
	const texturePath = $derived(`/textures/moons/${moon.texture}/${textureResolution}/color.webp`);

	$effect(() => {
		useTexture(texturePath)
			.then((texture) => {
				texture.colorSpace = SRGBColorSpace;
				moonTexture = texture;
			})
			.catch(() => {
				// Texture not found, use fallback color
				console.warn(`Moon texture not found: ${texturePath}`);
			});
	});
	//#endregion

	//#region Rotation Animation
	useTask((delta) => {
		if (!animate || prefersReducedMotion) return;
		// Slow self-rotation (tidally locked moons would match orbital period)
		rotationY += delta * 0.1;
	});
	//#endregion

	//#region Interaction
	function handleClick() {
		onClick?.(moon.id);
	}
	//#endregion

	//#region Fallback Color
	const fallbackColor = '#888888';
	//#endregion
</script>

<T.Mesh
	position={[moonPosition.x, moonPosition.y, moonPosition.z]}
	rotation.y={rotationY}
	onclick={handleClick}
>
	<T.SphereGeometry args={[Math.max(0.1, moonRadius), segments, segments / 2]} />
	<T.MeshStandardMaterial
		map={moonTexture}
		color={moonTexture ? undefined : fallbackColor}
		roughness={0.9}
		metalness={0.0}
	/>
</T.Mesh>
