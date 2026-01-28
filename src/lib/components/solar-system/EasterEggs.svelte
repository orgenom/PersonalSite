<script lang="ts">
	/**
	 * Easter Eggs component - hidden objects throughout the solar system.
	 *
	 * Contains:
	 * - ISS: Visible near Earth when landed
	 * - Voyager: Visible during Jupiter-Saturn cruise
	 * - Comet: Randomly appears during journey
	 */
	import { T, useTask } from '@threlte/core';
	import { AdditiveBlending, MathUtils } from 'three';
	import type { JourneyPhase } from '$lib/types/solar-system';
	import { getPlanetPosition, getPlanetRadius, getCurrentJulianDate } from '$lib/utils/orbital-mechanics';

	//#region Props
	interface Props {
		/** Current scroll progress (0-1) */
		scrollProgress: number;
		/** Current journey phase */
		phase: JourneyPhase;
		/** Julian date for orbital calculations */
		julianDate?: number;
		/** Whether animations are enabled */
		animate?: boolean;
		/** Debug mode */
		debug?: boolean;
	}

	let {
		scrollProgress,
		phase,
		julianDate,
		animate = true,
		debug = false
	}: Props = $props();
	//#endregion

	//#region State
	let elapsedTime = $state(0);
	let cometVisible = $state(false);
	let cometPhase = $state(0);
	//#endregion

	//#region Computed Values
	const jd = $derived(julianDate ?? getCurrentJulianDate());

	// Earth position for ISS
	const earthPosition = $derived(getPlanetPosition('earth', jd));
	const earthRadius = $derived(getPlanetRadius('earth'));

	// Jupiter position for Voyager reference
	const jupiterPosition = $derived(getPlanetPosition('jupiter', jd));

	// ISS orbital parameters (low Earth orbit)
	const issOrbitRadius = $derived(earthRadius * 1.05); // Just above Earth's surface (scaled)
	const issOrbitSpeed = 0.5; // Orbits per second (scaled for visibility)

	// ISS visibility: only when near Earth (first 25% of journey)
	const issVisible = $derived(scrollProgress < 0.25 && phase !== 'CRUISE');

	// Voyager visibility: visible during Jupiter-Saturn cruise (50-75% of journey)
	const voyagerVisible = $derived(scrollProgress > 0.45 && scrollProgress < 0.8);

	// ISS position (orbiting Earth)
	const issPosition = $derived.by(() => {
		const angle = elapsedTime * issOrbitSpeed * Math.PI * 2;
		return {
			x: earthPosition.x + Math.cos(angle) * issOrbitRadius,
			y: earthPosition.y + Math.sin(angle) * issOrbitRadius * 0.4, // Inclined orbit
			z: earthPosition.z + Math.sin(angle) * issOrbitRadius
		};
	});

	// ISS rotation (faces Earth)
	const issRotation = $derived.by(() => {
		const angle = elapsedTime * issOrbitSpeed * Math.PI * 2;
		return [0, -angle, 0] as [number, number, number];
	});

	// Voyager position (beyond Jupiter, traveling outward)
	const voyagerPosition = $derived.by(() => {
		// Position beyond Jupiter, slowly moving outward
		const baseDistance = 300; // Base distance from Jupiter
		const travelOffset = scrollProgress * 200; // Moves outward as we scroll
		return {
			x: jupiterPosition.x + baseDistance + travelOffset,
			y: jupiterPosition.y + 50,
			z: jupiterPosition.z - 100
		};
	});

	// Voyager rotation (faces the sun/origin)
	const voyagerRotation = $derived.by(() => {
		// Point antenna toward the sun (origin)
		const angle = Math.atan2(voyagerPosition.z, voyagerPosition.x);
		return [0, angle + Math.PI, 0] as [number, number, number];
	});

	// Comet parameters
	const cometOrbitRadius = 400;
	const cometSpeed = 0.1;

	const cometPosition = $derived.by(() => {
		const angle = cometPhase * Math.PI * 2;
		const eccentricity = 0.7; // Elliptical orbit
		const r = cometOrbitRadius * (1 - eccentricity * eccentricity) / (1 + eccentricity * Math.cos(angle));
		return {
			x: Math.cos(angle) * r,
			y: Math.sin(angle * 0.3) * 100, // Inclined
			z: Math.sin(angle) * r
		};
	});

	// Comet tail direction (points away from sun)
	const cometTailDirection = $derived.by(() => {
		const dist = Math.sqrt(
			cometPosition.x * cometPosition.x +
			cometPosition.y * cometPosition.y +
			cometPosition.z * cometPosition.z
		);
		return {
			x: cometPosition.x / dist,
			y: cometPosition.y / dist,
			z: cometPosition.z / dist
		};
	});
	//#endregion

	//#region Animation Loop
	useTask((delta) => {
		if (!animate) return;

		elapsedTime += delta;
		cometPhase += delta * cometSpeed;

		// Random comet appearance
		if (!cometVisible && Math.random() < 0.0005) {
			cometVisible = true;
			cometPhase = Math.random(); // Random starting position
		}

		// Comet disappears after one orbit section
		if (cometVisible && cometPhase > 0.3) {
			cometVisible = false;
			cometPhase = 0;
		}

		if (debug) {
			console.log('Easter Eggs:', {
				issVisible,
				voyagerVisible,
				cometVisible
			});
		}
	});
	//#endregion
</script>

<!-- ISS (International Space Station) -->
{#if issVisible}
	<T.Group
		position={[issPosition.x, issPosition.y, issPosition.z]}
		rotation={issRotation}
		scale={[0.3, 0.3, 0.3]}
	>
		<!-- Main Truss (horizontal beam) -->
		<T.Mesh>
			<T.BoxGeometry args={[4, 0.2, 0.2]} />
			<T.MeshStandardMaterial
				color="#c0c0c0"
				metalness={0.8}
				roughness={0.3}
			/>
		</T.Mesh>

		<!-- Solar Panel Arrays (4 pairs) -->
		{#each [-1.5, -0.5, 0.5, 1.5] as panelX}
			<!-- Top panel -->
			<T.Mesh position={[panelX, 0.6, 0]}>
				<T.BoxGeometry args={[0.5, 0.02, 1.2]} />
				<T.MeshStandardMaterial
					color="#1a237e"
					metalness={0.2}
					roughness={0.8}
					emissive="#0d1b5e"
					emissiveIntensity={0.2}
				/>
			</T.Mesh>
			<!-- Bottom panel -->
			<T.Mesh position={[panelX, -0.6, 0]}>
				<T.BoxGeometry args={[0.5, 0.02, 1.2]} />
				<T.MeshStandardMaterial
					color="#1a237e"
					metalness={0.2}
					roughness={0.8}
					emissive="#0d1b5e"
					emissiveIntensity={0.2}
				/>
			</T.Mesh>
		{/each}

		<!-- Pressurized Modules (center) -->
		{#each [-0.3, 0, 0.3] as moduleZ}
			<T.Mesh position={[0, 0, moduleZ]}>
				<T.CylinderGeometry args={[0.15, 0.15, 0.8, 8]} />
				<T.MeshStandardMaterial
					color="#f5f5f5"
					metalness={0.6}
					roughness={0.4}
				/>
			</T.Mesh>
		{/each}

		<!-- Radiator panels (white) -->
		<T.Mesh position={[0.8, 0, 0.5]} rotation={[0, 0, Math.PI / 2]}>
			<T.BoxGeometry args={[0.4, 0.02, 0.6]} />
			<T.MeshStandardMaterial
				color="#ffffff"
				metalness={0.1}
				roughness={0.9}
			/>
		</T.Mesh>
		<T.Mesh position={[-0.8, 0, 0.5]} rotation={[0, 0, Math.PI / 2]}>
			<T.BoxGeometry args={[0.4, 0.02, 0.6]} />
			<T.MeshStandardMaterial
				color="#ffffff"
				metalness={0.1}
				roughness={0.9}
			/>
		</T.Mesh>

		<!-- Small light -->
		<T.PointLight
			color="#ffffff"
			intensity={0.5}
			distance={20}
			decay={2}
		/>
	</T.Group>
{/if}

<!-- Voyager Probe -->
{#if voyagerVisible}
	<T.Group
		position={[voyagerPosition.x, voyagerPosition.y, voyagerPosition.z]}
		rotation={voyagerRotation}
		scale={[1.5, 1.5, 1.5]}
	>
		<!-- Main Bus (body) -->
		<T.Mesh>
			<T.BoxGeometry args={[0.5, 0.3, 0.4]} />
			<T.MeshStandardMaterial
				color="#d4a574"
				metalness={0.3}
				roughness={0.7}
			/>
		</T.Mesh>

		<!-- High-Gain Antenna (large dish) -->
		<T.Group position={[0, 0.5, 0]} rotation={[Math.PI / 6, 0, 0]}>
			<T.Mesh>
				<T.ConeGeometry args={[0.8, 0.3, 32]} />
				<T.MeshStandardMaterial
					color="#f5f5f5"
					metalness={0.5}
					roughness={0.5}
					side={2}
				/>
			</T.Mesh>
			<!-- Feed horn -->
			<T.Mesh position={[0, 0.4, 0]}>
				<T.CylinderGeometry args={[0.05, 0.05, 0.3, 8]} />
				<T.MeshStandardMaterial
					color="#808080"
					metalness={0.8}
					roughness={0.2}
				/>
			</T.Mesh>
		</T.Group>

		<!-- RTG Booms (power source) -->
		{#each [1, -1] as side}
			<T.Group position={[side * 0.6, 0, 0]} rotation={[0, 0, side * Math.PI / 8]}>
				<!-- Boom arm -->
				<T.Mesh position={[side * 0.4, 0, 0]}>
					<T.CylinderGeometry args={[0.02, 0.02, 0.8, 6]} />
					<T.MeshStandardMaterial color="#808080" metalness={0.7} roughness={0.3} />
				</T.Mesh>
				<!-- RTG unit -->
				<T.Mesh position={[side * 0.8, 0, 0]}>
					<T.CylinderGeometry args={[0.08, 0.08, 0.2, 8]} />
					<T.MeshStandardMaterial
						color="#2d2d2d"
						metalness={0.9}
						roughness={0.2}
						emissive="#330000"
						emissiveIntensity={0.3}
					/>
				</T.Mesh>
			</T.Group>
		{/each}

		<!-- Science boom (magnetometer) -->
		<T.Mesh position={[0, -0.1, -0.8]} rotation={[Math.PI / 2, 0, 0]}>
			<T.CylinderGeometry args={[0.01, 0.01, 1.2, 6]} />
			<T.MeshStandardMaterial color="#c0c0c0" metalness={0.6} roughness={0.4} />
		</T.Mesh>

		<!-- Scan platform -->
		<T.Mesh position={[0, -0.1, -0.3]}>
			<T.BoxGeometry args={[0.15, 0.1, 0.15]} />
			<T.MeshStandardMaterial color="#404040" metalness={0.5} roughness={0.5} />
		</T.Mesh>

		<!-- Golden Record disc -->
		<T.Mesh position={[0, 0.17, 0]} rotation={[Math.PI / 2, 0, 0]}>
			<T.CircleGeometry args={[0.15, 32]} />
			<T.MeshStandardMaterial
				color="#d4af37"
				metalness={0.9}
				roughness={0.1}
				emissive="#aa8800"
				emissiveIntensity={0.1}
			/>
		</T.Mesh>
	</T.Group>
{/if}

<!-- Comet -->
{#if cometVisible}
	<T.Group
		position={[cometPosition.x, cometPosition.y, cometPosition.z]}
	>
		<!-- Nucleus (rocky core) -->
		<T.Mesh>
			<T.IcosahedronGeometry args={[2, 1]} />
			<T.MeshStandardMaterial
				color="#2d2d2d"
				metalness={0.1}
				roughness={0.9}
			/>
		</T.Mesh>

		<!-- Coma (glowing gas cloud around nucleus) -->
		<T.Sprite scale={[15, 15, 1]}>
			<T.SpriteMaterial
				color="#88ccff"
				transparent
				opacity={0.4}
				blending={AdditiveBlending}
				depthWrite={false}
			/>
		</T.Sprite>

		<!-- Ion tail (blue, straight, points away from sun) -->
		<T.Group position={[
			cometTailDirection.x * 30,
			cometTailDirection.y * 30,
			cometTailDirection.z * 30
		]}>
			<T.Sprite scale={[8, 60, 1]}>
				<T.SpriteMaterial
					color="#4488ff"
					transparent
					opacity={0.3}
					blending={AdditiveBlending}
					depthWrite={false}
				/>
			</T.Sprite>
		</T.Group>

		<!-- Dust tail (yellowish, curved slightly) -->
		<T.Group position={[
			cometTailDirection.x * 25 + 5,
			cometTailDirection.y * 25,
			cometTailDirection.z * 25 + 5
		]}>
			<T.Sprite scale={[12, 50, 1]}>
				<T.SpriteMaterial
					color="#ffdd88"
					transparent
					opacity={0.25}
					blending={AdditiveBlending}
					depthWrite={false}
				/>
			</T.Sprite>
		</T.Group>

		<!-- Point light for glow effect -->
		<T.PointLight
			color="#88ccff"
			intensity={2}
			distance={100}
			decay={2}
		/>
	</T.Group>
{/if}
