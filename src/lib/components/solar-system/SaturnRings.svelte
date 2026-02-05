<script lang="ts">
	/**
	 * SaturnRings component - renders Saturn's iconic ring system.
	 * Uses RingGeometry with color and alpha textures.
	 */
	import { T } from '@threlte/core';
	import {
		DoubleSide,
		SRGBColorSpace,
		LinearSRGBColorSpace,
		TextureLoader,
		type Texture
	} from 'three';
	import type { TextureResolution } from '$lib/types/solar-system';

	//#region Props
	interface Props {
		/** Saturn's radius (rings scale relative to this) */
		saturnRadius: number;
		/** Inner ring radius multiplier (relative to Saturn radius) */
		innerRadiusMultiplier?: number;
		/** Outer ring radius multiplier (relative to Saturn radius) */
		outerRadiusMultiplier?: number;
		/** Saturn's axial tilt in radians */
		axialTilt?: number;
		/** Texture resolution to use */
		textureResolution?: TextureResolution;
		/** Ring segments (quality) */
		segments?: number;
		/** Ring opacity */
		opacity?: number;
	}

	let {
		saturnRadius,
		innerRadiusMultiplier = 1.2,
		outerRadiusMultiplier = 2.3,
		axialTilt = 26.73 * (Math.PI / 180),
		textureResolution = '2k',
		segments = 64,
		opacity = 0.9
	}: Props = $props();
	//#endregion

	//#region Computed
	const innerRadius = $derived(saturnRadius * innerRadiusMultiplier);
	const outerRadius = $derived(saturnRadius * outerRadiusMultiplier);
	//#endregion

	//#region State
	let colorTexture = $state<Texture | null>(null);
	let alphaTexture = $state<Texture | null>(null);
	let texturesLoaded = $state(false);
	//#endregion

	//#region Texture Loading
	// Load ring color texture (same for all resolutions)
	const colorPath = '/textures/planets/saturn/rings/color.webp';
	const alphaPath = $derived(`/textures/planets/saturn/rings/${textureResolution}/alpha.webp`);

	// Shared texture loader instance
	const textureLoader = new TextureLoader();

	$effect(() => {
		// Load color texture
		textureLoader.load(
			colorPath,
			(texture) => {
				texture.colorSpace = SRGBColorSpace;
				// Rotate texture to align with ring geometry UV
				texture.rotation = Math.PI / 2;
				texture.center.set(0.5, 0.5);
				colorTexture = texture;
				checkLoaded();
			},
			undefined,
			(err) => {
				console.warn('Failed to load ring color texture:', err);
				checkLoaded();
			}
		);
	});

	$effect(() => {
		// Load alpha texture
		const currentAlphaPath = alphaPath;
		textureLoader.load(
			currentAlphaPath,
			(texture) => {
				texture.colorSpace = LinearSRGBColorSpace;
				texture.rotation = Math.PI / 2;
				texture.center.set(0.5, 0.5);
				alphaTexture = texture;
				checkLoaded();
			},
			undefined,
			(err) => {
				console.warn('Failed to load ring alpha texture:', err);
				checkLoaded();
			}
		);
	});

	function checkLoaded() {
		// Consider loaded if we have at least color or fallback
		texturesLoaded = true;
	}
	//#endregion
</script>

<!-- Ring mesh rotated to match Saturn's axial tilt - only render when textures loaded -->
{#if texturesLoaded}
	<T.Mesh rotation.x={Math.PI / 2 - axialTilt}>
		<T.RingGeometry args={[innerRadius, outerRadius, segments, 1]} />
		<T.MeshStandardMaterial
			map={colorTexture}
			alphaMap={alphaTexture}
			side={DoubleSide}
			transparent
			opacity={opacity}
			depthWrite={false}
			roughness={0.8}
			metalness={0.1}
			color={colorTexture ? undefined : '#E8D5A3'}
		/>
	</T.Mesh>
{/if}
