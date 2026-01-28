<script lang="ts">
	/**
	 * Atmosphere component - creates a glowing atmosphere effect around planets.
	 * Uses a Fresnel shader for edge-glow effect (brighter at edges, transparent at center).
	 */
	import { T } from '@threlte/core';
	import {
		Color,
		ShaderMaterial,
		BackSide,
		AdditiveBlending
	} from 'three';

	//#region Props
	interface Props {
		/** Planet radius to wrap around */
		radius: number;
		/** Atmosphere color */
		color?: string;
		/** Atmosphere thickness multiplier (1.0 = same as planet radius) */
		thickness?: number;
		/** Glow intensity */
		intensity?: number;
		/** Falloff power (higher = sharper edge) */
		falloff?: number;
		/** Axial tilt in radians */
		axialTilt?: number;
	}

	let {
		radius,
		color = '#87CEEB',
		thickness = 0.15,
		intensity = 0.8,
		falloff = 4.0,
		axialTilt = 0
	}: Props = $props();
	//#endregion

	//#region Computed
	const atmosphereRadius = $derived(radius * (1 + thickness));
	const atmosphereColor = $derived(new Color(color));
	//#endregion

	//#region Fresnel Shader
	/**
	 * Vertex shader - passes view direction to fragment shader.
	 */
	const vertexShader = `
		varying vec3 vNormal;
		varying vec3 vPositionNormal;

		void main() {
			vNormal = normalize(normalMatrix * normal);
			vPositionNormal = normalize((modelViewMatrix * vec4(position, 1.0)).xyz);
			gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
		}
	`;

	/**
	 * Fragment shader - implements Fresnel glow effect.
	 * Brighter at edges (grazing angles), transparent at center (face-on).
	 */
	const fragmentShader = `
		uniform vec3 uColor;
		uniform float uIntensity;
		uniform float uFalloff;

		varying vec3 vNormal;
		varying vec3 vPositionNormal;

		void main() {
			// Fresnel effect: dot product between normal and view direction
			// At edges (perpendicular), dot approaches 0 -> high glow
			// At center (parallel), dot approaches 1 -> low glow
			float fresnel = 1.0 - abs(dot(vNormal, vPositionNormal));

			// Apply falloff power for sharper or softer edge
			float glow = pow(fresnel, uFalloff) * uIntensity;

			// Fade out glow smoothly
			float alpha = glow * smoothstep(0.0, 0.5, fresnel);

			gl_FragColor = vec4(uColor, alpha);
		}
	`;

	/**
	 * Creates the atmosphere shader material.
	 */
	const atmosphereMaterial = $derived(
		new ShaderMaterial({
			vertexShader,
			fragmentShader,
			uniforms: {
				uColor: { value: atmosphereColor },
				uIntensity: { value: intensity },
				uFalloff: { value: falloff }
			},
			transparent: true,
			blending: AdditiveBlending,
			side: BackSide,
			depthWrite: false
		})
	);

	// Update uniforms when props change
	$effect(() => {
		if (atmosphereMaterial) {
			atmosphereMaterial.uniforms.uColor.value = atmosphereColor;
			atmosphereMaterial.uniforms.uIntensity.value = intensity;
			atmosphereMaterial.uniforms.uFalloff.value = falloff;
		}
	});
	//#endregion
</script>

<T.Mesh rotation.x={axialTilt}>
	<T.SphereGeometry args={[atmosphereRadius, 32, 16]} />
	<T.Is is={atmosphereMaterial} />
</T.Mesh>
