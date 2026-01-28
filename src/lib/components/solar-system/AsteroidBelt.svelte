<script lang="ts">
	/**
	 * AsteroidBelt component - renders the main asteroid belt between Mars and Jupiter.
	 * Uses InstancedMesh for efficient rendering of thousands of asteroids.
	 */
	import { T, useTask } from '@threlte/core';
	import {
		Object3D,
		Matrix4,
		Color,
		IcosahedronGeometry,
		MeshStandardMaterial,
		type InstancedMesh
	} from 'three';
	import { scaleDistance } from '$lib/utils/orbital-mechanics';

	//#region Props
	interface Props {
		/** Number of asteroids to render */
		count?: number;
		/** Inner radius in AU (Mars orbit ~1.5 AU, belt starts ~2.1 AU) */
		innerRadiusAU?: number;
		/** Outer radius in AU (Jupiter orbit ~5.2 AU, belt ends ~3.3 AU) */
		outerRadiusAU?: number;
		/** Vertical spread (AU) */
		verticalSpread?: number;
		/** Minimum asteroid size */
		minSize?: number;
		/** Maximum asteroid size */
		maxSize?: number;
		/** Belt rotation speed */
		rotationSpeed?: number;
		/** Whether to animate rotation */
		animate?: boolean;
		/** Whether reduced motion is preferred */
		prefersReducedMotion?: boolean;
	}

	let {
		count = 1500,
		innerRadiusAU = 2.1,
		outerRadiusAU = 3.3,
		verticalSpread = 0.3,
		minSize = 0.05,
		maxSize = 0.3,
		rotationSpeed = 0.01,
		animate = true,
		prefersReducedMotion = false
	}: Props = $props();
	//#endregion

	//#region Computed
	// Scale AU distances to scene units
	const innerRadius = $derived(scaleDistance(innerRadiusAU));
	const outerRadius = $derived(scaleDistance(outerRadiusAU));
	const scaledVerticalSpread = $derived(scaleDistance(verticalSpread));
	//#endregion

	//#region State
	let instancedMeshRef = $state<InstancedMesh | undefined>(undefined);
	let beltRotation = $state(0);

	// Store individual asteroid data for animation
	interface AsteroidData {
		angle: number;
		radius: number;
		height: number;
		scale: number;
		rotationX: number;
		rotationY: number;
		rotationZ: number;
		angularVelocity: number;
	}

	let asteroidData: AsteroidData[] = [];
	//#endregion

	//#region Geometry and Material
	// Use icosahedron for rock-like shape (low poly)
	const geometry = new IcosahedronGeometry(1, 0);

	// Gray rocky material
	const material = new MeshStandardMaterial({
		color: new Color('#6B6B6B'),
		roughness: 0.9,
		metalness: 0.1,
		flatShading: true
	});
	//#endregion

	//#region Instance Setup
	/**
	 * Generates random asteroid data.
	 */
	function generateAsteroidData(): AsteroidData[] {
		const data: AsteroidData[] = [];

		for (let i = 0; i < count; i++) {
			// Random position in belt
			const angle = Math.random() * Math.PI * 2;
			const radiusRatio = Math.random();
			const radius = innerRadius + radiusRatio * (outerRadius - innerRadius);

			// Vertical position (concentrated in plane, sparse at edges)
			const heightRatio = Math.pow(Math.random() - 0.5, 3) * 2;
			const height = heightRatio * scaledVerticalSpread;

			// Random scale
			const scale = minSize + Math.random() * (maxSize - minSize);

			// Random rotation
			const rotationX = Math.random() * Math.PI * 2;
			const rotationY = Math.random() * Math.PI * 2;
			const rotationZ = Math.random() * Math.PI * 2;

			// Orbital angular velocity (Kepler's 3rd law approximation)
			// Asteroids closer to sun orbit faster
			const baseVelocity = rotationSpeed / Math.sqrt(radius);
			const angularVelocity = baseVelocity * (0.8 + Math.random() * 0.4);

			data.push({
				angle,
				radius,
				height,
				scale,
				rotationX,
				rotationY,
				rotationZ,
				angularVelocity
			});
		}

		return data;
	}

	// Generate asteroid data on count change
	$effect(() => {
		asteroidData = generateAsteroidData();
		updateInstanceMatrices();
	});

	/**
	 * Updates all instance matrices.
	 */
	function updateInstanceMatrices() {
		if (!instancedMeshRef) return;

		const tempObject = new Object3D();
		const matrix = new Matrix4();

		for (let i = 0; i < count; i++) {
			const data = asteroidData[i];
			if (!data) continue;

			// Calculate position
			const x = Math.cos(data.angle + beltRotation * data.angularVelocity) * data.radius;
			const z = Math.sin(data.angle + beltRotation * data.angularVelocity) * data.radius;
			const y = data.height;

			// Set transform
			tempObject.position.set(x, y, z);
			tempObject.rotation.set(
				data.rotationX + beltRotation * 0.1,
				data.rotationY + beltRotation * 0.05,
				data.rotationZ
			);
			tempObject.scale.setScalar(data.scale);
			tempObject.updateMatrix();

			instancedMeshRef.setMatrixAt(i, tempObject.matrix);
		}

		instancedMeshRef.instanceMatrix.needsUpdate = true;
	}
	//#endregion

	//#region Animation
	useTask((delta) => {
		if (!animate || prefersReducedMotion || !instancedMeshRef) return;

		beltRotation += delta;
		updateInstanceMatrices();
	});

	// Update when mesh reference becomes available
	$effect(() => {
		if (instancedMeshRef) {
			updateInstanceMatrices();
		}
	});
	//#endregion
</script>

<T.InstancedMesh
	bind:ref={instancedMeshRef}
	args={[geometry, material, count]}
	frustumCulled={false}
/>
