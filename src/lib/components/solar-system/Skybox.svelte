<script lang="ts">
	/**
	 * Skybox component - renders the Milky Way background.
	 * Uses a large inverted sphere with the skybox texture.
	 */
	import { T, useTask } from '@threlte/core';
	import {
		BackSide,
		SRGBColorSpace,
		TextureLoader,
		type Texture
	} from 'three';

	// Shared texture loader instance
	const textureLoader = new TextureLoader();

	//#region Props
	interface Props {
		/** Path to the skybox texture */
		texturePath?: string;
		/** Radius of the skybox sphere (should be very large) */
		radius?: number;
		/** Rotation speed (radians per frame, for subtle animation) */
		rotationSpeed?: number;
		/** Whether to animate rotation */
		animate?: boolean;
		/** Callback when texture is loaded */
		onLoad?: () => void;
	}

	let {
		texturePath = '/textures/skybox/milky-way-4k.webp',
		radius = 500000,
		rotationSpeed = 0.00001,
		animate = true,
		onLoad
	}: Props = $props();
	//#endregion

	//#region State
	let rotationY = $state(0);
	let textureLoaded = $state(false);
	let skyboxTexture = $state<Texture | null>(null);
	//#endregion

	//#region Texture Loading
	// Load texture reactively when texturePath changes
	$effect(() => {
		const currentPath = texturePath;
		textureLoaded = false;

		textureLoader.load(
			currentPath,
			(texture) => {
				texture.colorSpace = SRGBColorSpace;
				skyboxTexture = texture;
				textureLoaded = true;
				onLoad?.();
			},
			undefined,
			(error) => {
				console.error('Failed to load skybox texture:', error);
			}
		);
	});
	//#endregion

	//#region Animation
	useTask((delta) => {
		if (animate && textureLoaded) {
			rotationY += rotationSpeed * delta * 60; // Normalize to ~60fps
		}
	});
	//#endregion
</script>

{#if textureLoaded && skyboxTexture}
	<T.Mesh rotation.y={rotationY}>
		<T.SphereGeometry args={[radius, 64, 32]} />
		<T.MeshBasicMaterial
			map={skyboxTexture}
			side={BackSide}
			depthWrite={false}
			fog={false}
		/>
	</T.Mesh>
{/if}
