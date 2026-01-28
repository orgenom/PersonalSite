<script lang="ts">
	/**
	 * OrbitPath component - visualizes a planet's orbital path around the Sun.
	 * Generates an ellipse from Keplerian elements.
	 */
	import { T } from '@threlte/core';
	import {
		BufferGeometry,
		Float32BufferAttribute,
		LineBasicMaterial,
		LineDashedMaterial,
		Color,
		type Line
	} from 'three';
	import { getOrbitPath } from '$lib/utils/orbital-mechanics';
	import { getCurrentJulianDate } from '$lib/utils/orbital-mechanics';

	//#region Props
	interface Props {
		/** Planet identifier */
		planetId: string;
		/** Line color */
		color?: string;
		/** Line opacity */
		opacity?: number;
		/** Whether to use dashed line */
		dashed?: boolean;
		/** Dash size (if dashed) */
		dashSize?: number;
		/** Gap size (if dashed) */
		gapSize?: number;
		/** Number of segments in the orbit */
		segments?: number;
		/** Whether the orbit is visible */
		visible?: boolean;
		/** Julian date for orbit calculation */
		julianDate?: number;
	}

	let {
		planetId,
		color = '#444444',
		opacity = 0.4,
		dashed = true,
		dashSize = 2,
		gapSize = 1,
		segments = 128,
		visible = true,
		julianDate
	}: Props = $props();
	//#endregion

	//#region State
	let lineRef = $state<Line | undefined>(undefined);
	//#endregion

	//#region Geometry Generation
	const geometry = $derived.by(() => {
		const jd = julianDate ?? getCurrentJulianDate();
		const orbitPoints = getOrbitPath(planetId, segments, jd);

		// Create positions array
		const positions: number[] = [];
		for (const point of orbitPoints) {
			positions.push(point.x, point.y, point.z);
		}

		// Close the loop by adding the first point again
		if (orbitPoints.length > 0) {
			positions.push(orbitPoints[0].x, orbitPoints[0].y, orbitPoints[0].z);
		}

		const geo = new BufferGeometry();
		geo.setAttribute('position', new Float32BufferAttribute(positions, 3));

		return geo;
	});
	//#endregion

	//#region Material
	const material = $derived.by(() => {
		if (dashed) {
			return new LineDashedMaterial({
				color: new Color(color),
				opacity,
				transparent: true,
				dashSize,
				gapSize,
				depthWrite: false
			});
		} else {
			return new LineBasicMaterial({
				color: new Color(color),
				opacity,
				transparent: true,
				depthWrite: false
			});
		}
	});

	// Compute line distances for dashed lines
	$effect(() => {
		if (lineRef && dashed) {
			lineRef.computeLineDistances();
		}
	});
	//#endregion
</script>

{#if visible}
	<T.Line bind:ref={lineRef} {geometry} {material} />
{/if}
