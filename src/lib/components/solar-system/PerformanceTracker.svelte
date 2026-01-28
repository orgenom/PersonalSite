<script lang="ts">
	/**
	 * Performance tracking component that runs in the Threlte render loop.
	 * Must be placed inside a Canvas context.
	 */
	import { useTask } from '@threlte/core';
	import type { PerformanceMonitor } from '$lib/utils/performance-monitor';

	interface Props {
		monitor: PerformanceMonitor;
		onUpdate?: () => void;
	}

	let { monitor, onUpdate }: Props = $props();

	// Run performance tracking in render loop
	useTask(() => {
		if (monitor.beginFrame()) {
			monitor.endFrame();
			onUpdate?.();
		}
	});
</script>
