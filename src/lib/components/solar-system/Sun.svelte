<script lang="ts">
	/**
	 * Sun component - the center of the solar system.
	 * Includes emissive sphere, glow sprite, point light, and optional lens flare.
	 */
	import { T, useTask, useThrelte } from '@threlte/core';
	import { useTexture } from '@threlte/extras';
	import {
		Color,
		SpriteMaterial,
		AdditiveBlending,
		SRGBColorSpace,
		CanvasTexture,
		type Texture,
		type PointLight,
		type Object3D
	} from 'three';
	import { Lensflare } from 'three/addons/objects/Lensflare.js';
	import type { TextureResolution } from '$lib/types/solar-system';
	import { createSunLensflareAsync } from '$lib/utils/lens-flare';

	//#region Props
	interface Props {
		/** Sun radius in scene units */
		radius?: number;
		/** Light intensity */
		lightIntensity?: number;
		/** Light color */
		lightColor?: string;
		/** Whether to show the glow sprite */
		showGlow?: boolean;
		/** Glow scale multiplier */
		glowScale?: number;
		/** Whether to show lens flare effect */
		showLensflare?: boolean;
		/** Lens flare intensity multiplier */
		lensflareIntensity?: number;
		/** Texture resolution to load */
		textureResolution?: TextureResolution;
		/** Whether to animate (pulse effect) */
		animate?: boolean;
		/** Whether reduced motion is preferred */
		prefersReducedMotion?: boolean;
	}

	let {
		radius = 200,
		lightIntensity = 3.0,
		lightColor = '#fff5e0',
		showGlow = true,
		glowScale = 4.0,
		showLensflare = false,
		lensflareIntensity = 1.0,
		textureResolution = '2k',
		animate = true,
		prefersReducedMotion = false
	}: Props = $props();
	//#endregion

	//#region State
	let sunTexture = $state<Texture | null>(null);
	let glowTexture = $state<Texture | null>(null);
	let pulseScale = $state(1.0);
	let time = $state(0);
	let pointLightRef = $state<PointLight | undefined>(undefined);
	let lensflareObject = $state<Lensflare | null>(null);
	let sunGroupRef = $state<Object3D | undefined>(undefined);
	//#endregion

	//#region Colors
	const sunColor = new Color(0xffdd44);
	const emissiveColor = new Color(0xffaa00);
	const glowColor = new Color(0xffcc66);
	//#endregion

	//#region Texture Loading
	// Derive texture path reactively from textureResolution
	const texturePath = $derived(`/textures/sun/${textureResolution}/color.webp`);

	// Load texture reactively when texturePath changes
	$effect(() => {
		const currentPath = texturePath;
		useTexture(currentPath).then((texture) => {
			texture.colorSpace = SRGBColorSpace;
			sunTexture = texture;
		}).catch((error) => {
			console.error('Failed to load sun texture:', error);
		});
	});

	// Create a simple radial gradient texture for glow sprite
	function createGlowTexture(): HTMLCanvasElement {
		const size = 256;
		const canvas = document.createElement('canvas');
		canvas.width = size;
		canvas.height = size;
		const ctx = canvas.getContext('2d');
		if (!ctx) return canvas;

		// Radial gradient from center (bright) to edge (transparent)
		const gradient = ctx.createRadialGradient(
			size / 2, size / 2, 0,
			size / 2, size / 2, size / 2
		);
		gradient.addColorStop(0, 'rgba(255, 230, 150, 1.0)');
		gradient.addColorStop(0.2, 'rgba(255, 200, 100, 0.8)');
		gradient.addColorStop(0.5, 'rgba(255, 150, 50, 0.3)');
		gradient.addColorStop(1, 'rgba(255, 100, 0, 0)');

		ctx.fillStyle = gradient;
		ctx.fillRect(0, 0, size, size);

		return canvas;
	}

	// Create glow sprite material
	let glowMaterial = $state<SpriteMaterial | null>(null);

	$effect(() => {
		if (typeof document !== 'undefined' && showGlow) {
			const canvas = createGlowTexture();
			const texture = new CanvasTexture(canvas);
			glowTexture = texture;

			glowMaterial = new SpriteMaterial({
				map: texture,
				color: glowColor,
				transparent: true,
				blending: AdditiveBlending,
				depthWrite: false,
				opacity: 0.6
			});
		}
	});

	// Load lens flare if enabled
	$effect(() => {
		if (showLensflare && typeof window !== 'undefined' && pointLightRef) {
			createSunLensflareAsync({
				intensity: lensflareIntensity,
				mainSize: 700,
				includeSecondary: true
			})
				.then((flare) => {
					// Remove existing lens flare if any
					if (lensflareObject && pointLightRef) {
						pointLightRef.remove(lensflareObject);
						lensflareObject.dispose();
					}
					// Add new lens flare to the point light
					if (pointLightRef) {
						pointLightRef.add(flare);
						lensflareObject = flare;
					}
				})
				.catch((error) => {
					console.warn('Failed to load lens flare:', error);
				});
		}

		// Cleanup on destroy or when disabled
		return () => {
			if (lensflareObject && pointLightRef) {
				pointLightRef.remove(lensflareObject);
				lensflareObject.dispose();
				lensflareObject = null;
			}
		};
	});
	//#endregion

	//#region Animation
	useTask((delta) => {
		if (!animate || prefersReducedMotion) return;

		time += delta;

		// Subtle pulse effect
		pulseScale = 1.0 + Math.sin(time * 0.5) * 0.02;

		// Subtle light intensity variation
		if (pointLightRef) {
			pointLightRef.intensity = lightIntensity * (1.0 + Math.sin(time * 0.3) * 0.05);
		}
	});
	//#endregion

	//#region Computed Values
	const glowSpriteScale = $derived(radius * glowScale * pulseScale);
	const sphereScale = $derived(pulseScale);
	//#endregion
</script>

<!-- Sun group at origin -->
<T.Group position={[0, 0, 0]}>
	<!-- Main sun sphere -->
	<T.Mesh scale={[sphereScale, sphereScale, sphereScale]}>
		<T.SphereGeometry args={[radius, 64, 32]} />
		<T.MeshBasicMaterial
			map={sunTexture}
			color={sunColor}
			toneMapped={false}
		/>
	</T.Mesh>

	<!-- Glow sprite (billboard) -->
	{#if showGlow && glowMaterial}
		<T.Sprite
			material={glowMaterial}
			scale={[glowSpriteScale, glowSpriteScale, 1]}
		/>
	{/if}

	<!-- Point light for scene illumination -->
	<T.PointLight
		bind:ref={pointLightRef}
		color={lightColor}
		intensity={lightIntensity}
		distance={0}
		decay={0}
		castShadow={false}
	/>
</T.Group>
