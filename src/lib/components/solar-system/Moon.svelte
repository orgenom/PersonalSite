<script lang="ts">
	/**
	 * Moon component - renders a moon orbiting a parent planet.
	 * Calculates orbital position based on simulation time.
	 */
	import { T, useTask } from '@threlte/core';
	import { untrack } from 'svelte';
	import { SRGBColorSpace, Color, TextureLoader, type Texture } from 'three';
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
	let activeMoonTexture = $state<Texture | null>(null);
	let textureLoaded = $state(false);
	let rotationY = $state(0);
	let loadingVersion = $state(0);
	//#endregion

	//#region Texture Loading
	// Resolution fallback order
	const resolutionFallbacks = $derived.by((): string[] => {
		const all = ['4k', '2k', '1k'];
		const idx = all.indexOf(textureResolution);
		return idx >= 0 ? all.slice(idx) : ['2k', '1k'];
	});

	// Shared texture loader instance
	const textureLoader = new TextureLoader();

	/**
	 * Tries to load a moon texture with resolution fallback.
	 */
	function loadMoonTextureWithFallback(
		textureName: string,
		resolutions: string[]
	): Promise<Texture | null> {
		return new Promise((resolve) => {
			const tryLoad = (remaining: string[]) => {
				if (remaining.length === 0) {
					resolve(null);
					return;
				}
				const [res, ...rest] = remaining;
				const path = `/textures/moons/${textureName}/${res}/color.webp`;
				textureLoader.load(
					path,
					(texture) => resolve(texture),
					undefined,
					() => tryLoad(rest) // Try next resolution on error
				);
			};
			tryLoad(resolutions);
		});
	}

	$effect(() => {
		const currentMoon = moon;
		const currentFallbacks = [...resolutionFallbacks];
		// Increment version outside reactive tracking to prevent infinite loops
		const currentVersion = untrack(() => ++loadingVersion);

		loadMoonTextureWithFallback(currentMoon.texture, currentFallbacks).then((texture) => {
			// Check if this load is still relevant
			if (loadingVersion !== currentVersion) return;

			if (texture) {
				texture.colorSpace = SRGBColorSpace;
				activeMoonTexture = texture;
			}
			textureLoaded = true;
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

{#if textureLoaded || activeMoonTexture}
	<T.Mesh
		position={[moonPosition.x, moonPosition.y, moonPosition.z]}
		rotation.y={rotationY}
		onclick={handleClick}
	>
		<T.SphereGeometry args={[Math.max(0.1, moonRadius), segments, segments / 2]} />
		<T.MeshStandardMaterial
			map={activeMoonTexture}
			color={activeMoonTexture ? undefined : fallbackColor}
			roughness={0.9}
			metalness={0.0}
		/>
	</T.Mesh>
{:else}
	<!-- Fallback while initial texture loads -->
	<T.Mesh
		position={[moonPosition.x, moonPosition.y, moonPosition.z]}
		rotation.y={rotationY}
		onclick={handleClick}
	>
		<T.SphereGeometry args={[Math.max(0.1, moonRadius), segments, segments / 2]} />
		<T.MeshStandardMaterial
			color={fallbackColor}
			roughness={0.9}
			metalness={0.0}
		/>
	</T.Mesh>
{/if}
