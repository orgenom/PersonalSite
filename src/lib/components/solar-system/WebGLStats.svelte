<script lang="ts" module>
	/**
	 * WebGL Stats type - exported at module level for importing elsewhere.
	 */
	export interface WebGLStats {
		calls: number;
		triangles: number;
		points: number;
		lines: number;
		geometries: number;
		textures: number;
		programs: number;
	}
</script>

<script lang="ts">
	/**
	 * WebGL Stats component - displays renderer info for debugging.
	 * Shows draw calls, triangles, textures, and memory usage.
	 */
	import { useThrelte, useTask } from '@threlte/core';

	//#region Props
	interface Props {
		/** Callback to report stats */
		onStats?: (stats: WebGLStats) => void;
	}

	let { onStats }: Props = $props();
	//#endregion

	//#region State
	const { renderer } = useThrelte();

	let stats = $state<WebGLStats>({
		calls: 0,
		triangles: 0,
		points: 0,
		lines: 0,
		geometries: 0,
		textures: 0,
		programs: 0
	});
	//#endregion

	//#region Stats Collection
	useTask(() => {
		if (!renderer) return;

		const info = renderer.info;
		
		stats = {
			calls: info.render.calls,
			triangles: info.render.triangles,
			points: info.render.points,
			lines: info.render.lines,
			geometries: info.memory.geometries,
			textures: info.memory.textures,
			programs: info.programs?.length ?? 0
		};

		onStats?.(stats);

		// Reset per-frame counters (calls, triangles, etc. accumulate)
		info.reset();
	});
	//#endregion
</script>

<!-- This component is headless - it only collects data -->
