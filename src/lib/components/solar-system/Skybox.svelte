<script lang="ts">
	/**
	 * Skybox component - renders the Milky Way background.
	 * Uses a large inverted sphere with the skybox texture.
	 */
	import { T, useTask } from '@threlte/core';
	import { useTexture } from '@threlte/extras';
	import {
		BackSide,
		SRGBColorSpace,
		type Texture
	} from 'three';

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
	}

	let {
		texturePath = '/textures/skybox/milky-way-4k.webp',
		radius = 500000,
		rotationSpeed = 0.00001,
		animate = true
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

		useTexture(currentPath).then((texture) => {
			texture.colorSpace = SRGBColorSpace;
			skyboxTexture = texture;
			textureLoaded = true;
		}).catch((error) => {
			console.error('Failed to load skybox texture:', error);
		});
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
