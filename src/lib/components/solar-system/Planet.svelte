<script lang="ts">
	/**
	 * Planet component - renders a textured planet with optional atmosphere.
	 * Supports multiple texture maps and self-rotation animation.
	 * 
	 * Texture loading is seamless - the old texture remains visible until
	 * the new one is fully loaded to prevent visual hiccups.
	 */
	import { T, useTask } from '@threlte/core';
	import { untrack } from 'svelte';
	import {
		SRGBColorSpace,
		LinearSRGBColorSpace,
		Color,
		MeshStandardMaterial,
		TextureLoader,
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
		/** Callback when texture is loaded */
		onLoad?: (planetId: string) => void;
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
		onHover,
		onLoad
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

	// Active textures (currently displayed)
	let activeColorTexture = $state<Texture | null>(null);
	let activeNormalTexture = $state<Texture | null>(null);
	let activeSpecularTexture = $state<Texture | null>(null);
	let activeCloudsTexture = $state<Texture | null>(null);
	let activeNightTexture = $state<Texture | null>(null);
	let texturesLoaded = $state(false);
	
	// Track loading state to prevent concurrent loads from conflicting
	let loadingVersion = $state(0);
	//#endregion

	//#region Texture Loading
	// Venus uses 'surface.webp' instead of 'color.webp'
	const colorTextureName = $derived(planetId === 'venus' ? 'surface.webp' : 'color.webp');

	// Shared texture loader instance
	const textureLoader = new TextureLoader();

	// Resolution fallback order based on requested resolution
	const resolutionFallbacks = $derived.by((): string[] => {
		const all = ['4k', '2k', '1k'];
		const idx = all.indexOf(textureResolution);
		return idx >= 0 ? all.slice(idx) : ['2k', '1k'];
	});

	/**
	 * Tries to load a texture with resolution fallback.
	 * If the requested resolution isn't available, tries lower resolutions.
	 * Returns a Promise that resolves with the texture or null if all fail.
	 */
	function loadTextureWithFallback(
		pid: string,
		filename: string,
		resolutions: string[]
	): Promise<Texture | null> {
		return new Promise((resolve) => {
			const tryLoad = (remaining: string[]) => {
				if (remaining.length === 0) {
					resolve(null);
					return;
				}
				const [res, ...rest] = remaining;
				const path = `/textures/planets/${pid}/${res}/${filename}`;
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

	/**
	 * Load all textures for the current planet and resolution.
	 * Only applies new textures once the primary (color) texture is loaded,
	 * ensuring seamless transitions without visual hiccups.
	 */
	$effect(() => {
		// Capture current values to detect stale loads
		const currentPlanetId = planetId;
		const currentResolution = textureResolution;
		const currentFallbacks = [...resolutionFallbacks];
		const filename = colorTextureName;
		// Increment version outside reactive tracking to prevent infinite loops
		const currentVersion = untrack(() => ++loadingVersion);

		// Load primary color texture with fallback
		loadTextureWithFallback(currentPlanetId, filename, currentFallbacks).then((texture) => {
			// Check if this load is still relevant (not superseded by a newer load)
			if (loadingVersion !== currentVersion) return;

			if (texture) {
				texture.colorSpace = SRGBColorSpace;
				// Atomically apply the new texture - old one stays visible until this point
				activeColorTexture = texture;
				texturesLoaded = true;
				onLoad?.(currentPlanetId);
			} else if (!activeColorTexture) {
				// No texture loaded and no previous texture - mark as loaded anyway for fallback color
				texturesLoaded = true;
				onLoad?.(currentPlanetId);
			}
		});
	});

	// Load optional textures for Earth and high-end mode
	$effect(() => {
		if (planetId !== 'earth' || textureResolution === '1k') {
			// Clear Earth-specific textures when not needed
			activeNormalTexture = null;
			activeSpecularTexture = null;
			activeCloudsTexture = null;
			activeNightTexture = null;
			return;
		}

		const currentPlanetId = planetId;
		const currentFallbacks = [...resolutionFallbacks];
		// Read version outside reactive tracking
		const currentVersion = untrack(() => loadingVersion);

		// Load all Earth-specific textures in parallel, apply only when loaded
		Promise.all([
			loadTextureWithFallback(currentPlanetId, 'normal.webp', currentFallbacks),
			loadTextureWithFallback(currentPlanetId, 'specular.webp', currentFallbacks),
			loadTextureWithFallback(currentPlanetId, 'clouds.webp', currentFallbacks),
			loadTextureWithFallback(currentPlanetId, 'night.webp', currentFallbacks)
		]).then(([normal, specular, clouds, night]) => {
			// Check if this load is still relevant
			if (loadingVersion !== currentVersion) return;

			if (normal) {
				normal.colorSpace = LinearSRGBColorSpace;
				activeNormalTexture = normal;
			}
			if (specular) {
				specular.colorSpace = LinearSRGBColorSpace;
				activeSpecularTexture = specular;
			}
			if (clouds) {
				clouds.colorSpace = SRGBColorSpace;
				activeCloudsTexture = clouds;
			}
			if (night) {
				night.colorSpace = SRGBColorSpace;
				activeNightTexture = night;
			}
		});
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

	//#region Material (unused - inline in template for reactivity)
	// Material is created inline in the template to ensure proper Threlte reactivity
	//#endregion
</script>

<T.Group position={[position.x, position.y, position.z]}>
	<!-- Planet sphere - show with texture or fallback color -->
	{#if texturesLoaded && activeColorTexture}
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
				map={activeColorTexture}
				normalMap={activeNormalTexture}
				roughness={0.8}
				metalness={0.0}
			/>
		</T.Mesh>
	{:else if !texturesLoaded && !activeColorTexture}
		<!-- Fallback sphere while initial texture loads -->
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
				roughness={0.8}
				metalness={0.0}
				color={fallbackColor}
			/>
		</T.Mesh>
	{:else}
		<!-- Keep showing old texture while new one loads (transitional state) -->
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
				map={activeColorTexture}
				normalMap={activeNormalTexture}
				roughness={0.8}
				metalness={0.0}
			/>
		</T.Mesh>
	{/if}

	<!-- Cloud layer for Earth -->
	{#if planetId === 'earth' && activeCloudsTexture}
		<T.Mesh
			rotation.x={axialTilt}
			rotation.y={rotationY * 1.1}
		>
			<T.SphereGeometry args={[calculatedRadius * 1.01, segments, segments / 2]} />
			<T.MeshStandardMaterial
				map={activeCloudsTexture}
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
