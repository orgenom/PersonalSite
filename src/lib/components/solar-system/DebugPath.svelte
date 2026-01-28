<script lang="ts">
	/**
	 * DebugPath component - visualizes the rocket's spline path for debugging.
	 *
	 * Shows:
	 * - The full CatmullRomCurve3 path as a colored line
	 * - Waypoints as spheres
	 * - Planet positions as larger spheres
	 * - Current rocket position indicator
	 */
	import { T } from '@threlte/core';
	import { Line2 } from 'three/examples/jsm/lines/Line2.js';
	import { LineMaterial } from 'three/examples/jsm/lines/LineMaterial.js';
	import { LineGeometry } from 'three/examples/jsm/lines/LineGeometry.js';
	import { Vector3, Vector2, Color, BufferGeometry, Float32BufferAttribute } from 'three';
	import type { JourneyStop } from '$lib/types/solar-system';
	import { getOrCreatePath, getPathVector3s, getRocketTransform } from '$lib/utils/spline-path';
	import { getCurrentJulianDate } from '$lib/utils/orbital-mechanics';

	//#region Props
	interface Props {
		/** Journey route configuration */
		journeyRoute: JourneyStop[];
		/** Current scroll progress (0-1) */
		scrollProgress?: number;
		/** Julian date for orbital calculations */
		julianDate?: number;
		/** Number of segments for the path line */
		pathSegments?: number;
		/** Path line color */
		pathColor?: string;
		/** Waypoint sphere color */
		waypointColor?: string;
		/** Planet marker color */
		planetColor?: string;
		/** Current position indicator color */
		currentPosColor?: string;
		/** Path line width */
		lineWidth?: number;
		/** Whether to show waypoints */
		showWaypoints?: boolean;
		/** Whether to show planet markers */
		showPlanetMarkers?: boolean;
		/** Whether to show current position */
		showCurrentPosition?: boolean;
		/** Whether the debug path is visible */
		visible?: boolean;
	}

	let {
		journeyRoute,
		scrollProgress = 0,
		julianDate,
		pathSegments = 200,
		pathColor = '#00ffff',
		waypointColor = '#ffff00',
		planetColor = '#ff00ff',
		currentPosColor = '#00ff00',
		lineWidth = 2,
		showWaypoints = true,
		showPlanetMarkers = true,
		showCurrentPosition = true,
		visible = true
	}: Props = $props();
	//#endregion

	//#region Computed Values
	const jd = $derived(julianDate ?? getCurrentJulianDate());

	// Get the path data
	const pathResult = $derived(getOrCreatePath(journeyRoute, jd));

	// Get path points for rendering
	const pathPoints = $derived(getPathVector3s(pathResult.curve, pathSegments));

	// Get current rocket transform
	const currentTransform = $derived(getRocketTransform(pathResult.curve, scrollProgress));

	// Create line geometry positions array
	const linePositions = $derived.by(() => {
		const positions: number[] = [];
		for (const point of pathPoints) {
			positions.push(point.x, point.y, point.z);
		}
		return positions;
	});

	// Create geometry for the path line
	let lineGeometry = $state<LineGeometry | null>(null);
	let lineMaterial = $state<LineMaterial | null>(null);

	$effect(() => {
		if (typeof window === 'undefined') return;

		// Create line geometry
		const geometry = new LineGeometry();
		geometry.setPositions(linePositions);
		lineGeometry = geometry;

		// Create line material
		const material = new LineMaterial({
			color: new Color(pathColor).getHex(),
			linewidth: lineWidth,
			transparent: true,
			opacity: 0.8,
			dashed: false,
			resolution: new Vector2(window.innerWidth, window.innerHeight)
		});
		lineMaterial = material;

		return () => {
			geometry.dispose();
			material.dispose();
		};
	});
	//#endregion
</script>

{#if visible}
	<!-- Path Line -->
	{#if lineGeometry && lineMaterial}
		<T.Line2
			args={[lineGeometry, lineMaterial]}
			computeLineDistances
		/>
	{/if}

	<!-- Waypoints -->
	{#if showWaypoints}
		{#each pathResult.waypoints as waypoint, i}
			<T.Mesh position={[waypoint.x, waypoint.y, waypoint.z]}>
				<T.SphereGeometry args={[5, 8, 6]} />
				<T.MeshBasicMaterial
					color={waypointColor}
					transparent
					opacity={0.6}
				/>
			</T.Mesh>
		{/each}
	{/if}

	<!-- Planet Position Markers -->
	{#if showPlanetMarkers}
		{#each pathResult.planetPoints as planetPoint, i}
			<T.Mesh position={[planetPoint.x, planetPoint.y, planetPoint.z]}>
				<T.SphereGeometry args={[15, 16, 12]} />
				<T.MeshBasicMaterial
					color={planetColor}
					transparent
					opacity={0.7}
				/>
			</T.Mesh>
			<!-- Planet label sprite could go here -->
		{/each}
	{/if}

	<!-- Current Position Indicator -->
	{#if showCurrentPosition}
		<T.Mesh
			position={[
				currentTransform.position.x,
				currentTransform.position.y,
				currentTransform.position.z
			]}
		>
			<T.SphereGeometry args={[10, 16, 12]} />
			<T.MeshBasicMaterial
				color={currentPosColor}
				transparent
				opacity={0.9}
			/>
		</T.Mesh>

		<!-- Direction indicator (shows lookAt direction) -->
		<T.ArrowHelper
			args={[
				new Vector3(
					currentTransform.lookAt.x - currentTransform.position.x,
					currentTransform.lookAt.y - currentTransform.position.y,
					currentTransform.lookAt.z - currentTransform.position.z
				).normalize(),
				new Vector3(
					currentTransform.position.x,
					currentTransform.position.y,
					currentTransform.position.z
				),
				50,
				new Color(currentPosColor).getHex()
			]}
		/>
	{/if}

	<!-- Progress markers at 25%, 50%, 75% -->
	{#each [0.25, 0.5, 0.75] as progress}
		{@const markerTransform = getRocketTransform(pathResult.curve, progress)}
		<T.Mesh
			position={[
				markerTransform.position.x,
				markerTransform.position.y,
				markerTransform.position.z
			]}
		>
			<T.BoxGeometry args={[8, 8, 8]} />
			<T.MeshBasicMaterial
				color="#ffffff"
				transparent
				opacity={0.5}
			/>
		</T.Mesh>
	{/each}
{/if}
