<script lang="ts">
	/**
	 * Planet component - renders a textured planet with optional atmosphere.
	 * Supports multiple texture maps and self-rotation animation.
	 */
	import { T, useTask } from '@threlte/core';
	import { useTexture } from '@threlte/extras';
	import {
		SRGBColorSpace,
		LinearSRGBColorSpace,
		Color,
		MeshStandardMaterial,
		type Texture,
		type Mesh
	} from 'three';
	import { PLANETS } from '$lib/data/planets';
	import { getPlanetRadius } from '$lib/utils/orbital-mechanics';
	import type { TextureResolution, Position3D } from '$lib/types/solar-system';
	import Atmosphere from './Atmosphere.svelte';

	//#region Props
	interface Props {
		/** Planet identifier */
		planetId: string;
		/** World position */
		position: Position3D;
		/** Override radius (defaults to calculated from planet data) */
		radius?: number;
		/** Texture resolution to use */
		textureResolution?: TextureResolution;
		/** Whether to show atmosphere (if planet has one) */
		showAtmosphere?: boolean;
		/** Whether to enable rotation animation */
		animate?: boolean;
		/** Whether reduced motion is preferred */
		prefersReducedMotion?: boolean;
		/** Sphere geometry segments (quality) */
		segments?: number;
		/** Click handler */
		onClick?: (planetId: string) => void;
		/** Hover handler */
		onHover?: (planetId: string, hovering: boolean) => void;
	}

	let {
		planetId,
		position,
		radius,
		textureResolution = '2k',
		showAtmosphere = true,
		animate = true,
		prefersReducedMotion = false,
		segments = 64,
		onClick,
		onHover
	}: Props = $props();
	//#endregion

	//#region Planet Data
	const planet = $derived(PLANETS[planetId]);
	const calculatedRadius = $derived(radius ?? getPlanetRadius(planetId));
	const axialTilt = $derived((planet?.physical.axialTilt ?? 0) * (Math.PI / 180));
	const rotationPeriod = $derived(planet?.physical.rotationPeriod ?? 1);
	const hasAtmosphere = $derived(planet?.physical.hasAtmosphere ?? false);
	const atmosphereColor = $derived(planet?.physical.atmosphereColor ?? '#87CEEB');
	const fallbackColor = $derived(planet?.physical.color ?? '#888888');
	//#endregion

	//#region State
	let rotationY = $state(0);
	let meshRef = $state<Mesh | undefined>(undefined);
	let isHovered = $state(false);

	// Textures
	let colorTexture = $state<Texture | null>(null);
	let normalTexture = $state<Texture | null>(null);
	let specularTexture = $state<Texture | null>(null);
	let cloudsTexture = $state<Texture | null>(null);
	let nightTexture = $state<Texture | null>(null);
	let texturesLoaded = $state(false);
	//#endregion

	//#region Texture Loading
	const texturePath = $derived(`/textures/planets/${planetId}/${textureResolution}`);

	// Load color texture (always required)
	const colorPromise = $derived(useTexture(`${texturePath}/color.webp`));

	$effect(() => {
		colorPromise.then((texture) => {
			texture.colorSpace = SRGBColorSpace;
			colorTexture = texture;
			texturesLoaded = true;
		}).catch(() => {
			// Fallback to lower resolution or color
			texturesLoaded = true;
		});
	});

	// Load optional textures for Earth and high-end mode
	$effect(() => {
		if (planetId === 'earth' && textureResolution !== '1k') {
			// Normal map
			useTexture(`${texturePath}/normal.webp`)
				.then((texture) => {
					texture.colorSpace = LinearSRGBColorSpace;
					normalTexture = texture;
				})
				.catch(() => {});

			// Specular map
			useTexture(`${texturePath}/specular.webp`)
				.then((texture) => {
					texture.colorSpace = LinearSRGBColorSpace;
					specularTexture = texture;
				})
				.catch(() => {});

			// Night lights texture
			useTexture(`${texturePath}/night.webp`)
				.then((texture) => {
					texture.colorSpace = SRGBColorSpace;
					nightTexture = texture;
				})
				.catch(() => {});

			// Clouds texture
			useTexture(`${texturePath}/clouds.webp`)
				.then((texture) => {
					texture.colorSpace = SRGBColorSpace;
					cloudsTexture = texture;
				})
				.catch(() => {});
		}
	});
	//#endregion

	//#region Rotation Animation
	useTask((delta) => {
		if (!animate || prefersReducedMotion) return;

		// Rotation speed based on actual rotation period
		// Full rotation in `rotationPeriod` Earth days
		// Negative period = retrograde rotation
		const rotationSpeed = (2 * Math.PI) / (rotationPeriod * 24 * 60 * 60);
		rotationY += rotationSpeed * delta * 1000; // Scale for visual effect
	});
	//#endregion

	//#region Interaction
	function handleClick() {
		onClick?.(planetId);
	}

	function handlePointerEnter() {
		isHovered = true;
		onHover?.(planetId, true);
	}

	function handlePointerLeave() {
		isHovered = false;
		onHover?.(planetId, false);
	}
	//#endregion

	//#region Material
	const material = $derived.by(() => {
		const mat = new MeshStandardMaterial({
			map: colorTexture,
			normalMap: normalTexture,
			metalnessMap: specularTexture,
			metalness: specularTexture ? 0.0 : 0.0,
			roughness: 0.8,
			color: colorTexture ? undefined : new Color(fallbackColor)
		});
		return mat;
	});
	//#endregion
</script>

<T.Group position={[position.x, position.y, position.z]}>
	<!-- Planet sphere -->
	<T.Mesh
		bind:ref={meshRef}
		rotation.x={axialTilt}
		rotation.y={rotationY}
		onclick={handleClick}
		onpointerenter={handlePointerEnter}
		onpointerleave={handlePointerLeave}
	>
		<T.SphereGeometry args={[calculatedRadius, segments, segments / 2]} />
		<T.MeshStandardMaterial
			map={colorTexture}
			normalMap={normalTexture}
			roughness={0.8}
			metalness={0.0}
			color={colorTexture ? undefined : fallbackColor}
		/>
	</T.Mesh>

	<!-- Cloud layer for Earth -->
	{#if planetId === 'earth' && cloudsTexture}
		<T.Mesh
			rotation.x={axialTilt}
			rotation.y={rotationY * 1.1}
		>
			<T.SphereGeometry args={[calculatedRadius * 1.01, segments, segments / 2]} />
			<T.MeshStandardMaterial
				map={cloudsTexture}
				transparent
				opacity={0.4}
				depthWrite={false}
			/>
		</T.Mesh>
	{/if}

	<!-- Atmosphere glow -->
	{#if showAtmosphere && hasAtmosphere}
		<Atmosphere
			radius={calculatedRadius}
			color={atmosphereColor}
			{axialTilt}
		/>
	{/if}
</T.Group>
