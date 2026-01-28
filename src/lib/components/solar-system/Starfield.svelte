<script lang="ts">
	/**
	 * Starfield component - procedurally generated stars with twinkle effect.
	 * Uses THREE.Points for efficient rendering of thousands of stars.
	 * Performance optimized: uses typed arrays directly and throttled updates.
	 */
	import { T, useTask } from '@threlte/core';
	import {
		BufferGeometry,
		Float32BufferAttribute,
		PointsMaterial,
		Color,
		AdditiveBlending,
		type Points
	} from 'three';

	//#region Props
	interface Props {
		/** Number of stars to render */
		count?: number;
		/** Minimum distance from origin */
		minRadius?: number;
		/** Maximum distance from origin */
		maxRadius?: number;
		/** Whether to enable twinkle animation */
		twinkle?: boolean;
		/** Base star size */
		baseSize?: number;
		/** Whether reduced motion is preferred */
		prefersReducedMotion?: boolean;
	}

	let {
		count = 2000,
		minRadius = 5000,
		maxRadius = 400000,
		twinkle = true,
		baseSize = 1.5,
		prefersReducedMotion = false
	}: Props = $props();
	//#endregion

	//#region Star Colors
	/** Star color palette based on spectral types */
	const STAR_COLORS = [
		new Color(0xffffff), // White (A-type)
		new Color(0xaaccff), // Blue-white (B-type)
		new Color(0xfff4e8), // Yellow-white (F-type)
		new Color(0xffd2a1), // Yellow (G-type, like our Sun)
		new Color(0xffcc6f), // Orange (K-type)
		new Color(0xff8844), // Red-orange (M-type)
	];

	/** Weights for star color distribution (more common types are weighted higher) */
	const COLOR_WEIGHTS = [0.15, 0.05, 0.20, 0.30, 0.20, 0.10];
	//#endregion

	//#region Geometry Generation
	/**
	 * Selects a random star color based on weighted distribution.
	 */
	function getRandomStarColor(): Color {
		const random = Math.random();
		let cumulative = 0;
		for (let i = 0; i < COLOR_WEIGHTS.length; i++) {
			cumulative += COLOR_WEIGHTS[i];
			if (random <= cumulative) {
				return STAR_COLORS[i];
			}
		}
		return STAR_COLORS[0];
	}

	/**
	 * Generates a random point in a spherical shell.
	 */
	function randomPointInSphere(minR: number, maxR: number): [number, number, number] {
		// Use cube root for uniform distribution in volume
		const r = minR + Math.pow(Math.random(), 1/3) * (maxR - minR);
		const theta = Math.random() * Math.PI * 2;
		const phi = Math.acos(2 * Math.random() - 1);

		const x = r * Math.sin(phi) * Math.cos(theta);
		const y = r * Math.sin(phi) * Math.sin(theta);
		const z = r * Math.cos(phi);

		return [x, y, z];
	}

	/**
	 * Creates the star field geometry with positions, colors, and sizes.
	 */
	function createStarGeometry(starCount: number, starBaseSize: number): {
		geometry: BufferGeometry;
		originalSizes: Float32Array;
		phases: Float32Array;
	} {
		const positions: number[] = [];
		const colors: number[] = [];
		const sizes: number[] = [];
		const phases: number[] = [];

		for (let i = 0; i < starCount; i++) {
			// Position
			const [x, y, z] = randomPointInSphere(minRadius, maxRadius);
			positions.push(x, y, z);

			// Color
			const color = getRandomStarColor();
			colors.push(color.r, color.g, color.b);

			// Size (varies from 0.5 to 2.0)
			const size = 0.5 + Math.random() * 1.5;
			sizes.push(size * starBaseSize);

			// Random phase offset for twinkle
			phases.push(Math.random() * Math.PI * 2);
		}

		const geometry = new BufferGeometry();
		geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
		geometry.setAttribute('color', new Float32BufferAttribute(colors, 3));
		geometry.setAttribute('size', new Float32BufferAttribute(sizes, 1));

		return {
			geometry,
			originalSizes: new Float32Array(sizes),
			phases: new Float32Array(phases)
		};
	}

	// Create geometry reactively when count or baseSize changes
	let geometryData = $derived(createStarGeometry(count, baseSize));
	//#endregion

	//#region Twinkle Animation
	let time = $state(0);
	let frameCounter = 0;

	// Throttle: only update every N frames for better performance
	const UPDATE_EVERY_N_FRAMES = 3;

	/**
	 * Fast sine approximation for twinkle effect.
	 * Uses a polynomial approximation that's much faster than Math.sin.
	 */
	function fastSin(x: number): number {
		// Normalize to [-PI, PI]
		x = x % (Math.PI * 2);
		if (x > Math.PI) x -= Math.PI * 2;
		if (x < -Math.PI) x += Math.PI * 2;
		// Parabola approximation
		const y = 4 / Math.PI * x - 4 / (Math.PI * Math.PI) * x * Math.abs(x);
		return y;
	}

	useTask((delta) => {
		if (!twinkle || prefersReducedMotion) return;

		time += delta * 0.5; // Slow twinkle

		// Throttle updates for performance
		frameCounter++;
		if (frameCounter % UPDATE_EVERY_N_FRAMES !== 0) return;

		const sizeAttr = geometryData.geometry.getAttribute('size') as Float32BufferAttribute;
		if (!sizeAttr) return;

		const sizeArray = sizeAttr.array as Float32Array;
		const { originalSizes, phases } = geometryData;
		const starCount = originalSizes.length;

		// Direct typed array access - much faster than getX/setX
		for (let i = 0; i < starCount; i++) {
			const phase = phases[i];
			// Simple twinkle using fast sine
			const twinkleFactor = 0.8 + 0.2 * fastSin(time * 1.7 + phase);
			sizeArray[i] = originalSizes[i] * twinkleFactor;
		}

		sizeAttr.needsUpdate = true;
	});
	//#endregion

	//#region Material (reactive to baseSize changes)
	let material = $derived(new PointsMaterial({
		size: baseSize,
		vertexColors: true,
		transparent: true,
		opacity: 0.9,
		sizeAttenuation: true,
		blending: AdditiveBlending,
		depthWrite: false
	}));
	//#endregion
</script>

<T.Points geometry={geometryData.geometry} {material} frustumCulled={false} />
