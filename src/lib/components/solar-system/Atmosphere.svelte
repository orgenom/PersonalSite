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
		thickness = 0.06,
		intensity = 0.6,
		falloff = 4.5,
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
	 * Fragment shader - implements soft atmospheric glow effect.
	 * Creates a subtle glow that fades outward - no hard sphere edge.
	 */
	const fragmentShader = `
		uniform vec3 uColor;
		uniform float uIntensity;
		uniform float uFalloff;

		varying vec3 vNormal;
		varying vec3 vPositionNormal;

		void main() {
			// Fresnel: 0 when looking straight at surface, 1 at grazing angles (edge)
			float fresnel = 1.0 - abs(dot(vNormal, vPositionNormal));
			
			// Base glow using power falloff - concentrated at limb
			float glow = pow(fresnel, uFalloff);
			
			// Fade out the outer edge so there's no hard boundary
			float edgeFade = 1.0 - pow(fresnel, 10.0);
			
			// Inner fade - transparent toward center of visible face
			float innerFade = smoothstep(0.0, 0.5, fresnel);
			
			// Combine everything
			float alpha = glow * uIntensity * innerFade * edgeFade;
			
			// Keep it very subtle
			alpha = clamp(alpha, 0.0, 0.25);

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
	<T is={atmosphereMaterial} />
</T.Mesh>
