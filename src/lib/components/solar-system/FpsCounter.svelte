<script lang="ts">
	/**
	 * FPS Counter component - displays performance metrics overlay.
	 * This is a UI component (not a 3D component) that should be rendered
	 * on top of the canvas in the DOM.
	 */
	import { onMount, onDestroy } from 'svelte';

	//#region Props
	interface Props {
		/** Position on screen */
		position?: 'top-left' | 'top-right' | 'bottom-left' | 'bottom-right';
		/** Whether to show detailed metrics */
		detailed?: boolean;
		/** Update interval in ms */
		updateInterval?: number;
	}

	let {
		position = 'top-right',
		detailed = false,
		updateInterval = 100
	}: Props = $props();
	//#endregion

	//#region State
	let fps = $state(60);
	let frameTime = $state(16.67);
	let frames = $state(0);
	let lastTime = $state(performance.now());
	let rafId: number | null = $state(null);
	let intervalId: ReturnType<typeof setInterval> | null = $state(null);
	//#endregion

	//#region FPS Calculation
	function calculateFps() {
		const now = performance.now();
		const delta = now - lastTime;

		if (delta >= 1000) {
			fps = Math.round((frames * 1000) / delta);
			frameTime = Math.round((delta / frames) * 100) / 100;
			frames = 0;
			lastTime = now;
		}
	}

	function countFrame() {
		frames++;
		rafId = requestAnimationFrame(countFrame);
	}
	//#endregion

	//#region Lifecycle
	onMount(() => {
		// Start counting frames
		rafId = requestAnimationFrame(countFrame);

		// Update display periodically
		intervalId = setInterval(calculateFps, updateInterval);
	});

	onDestroy(() => {
		if (rafId !== null) {
			cancelAnimationFrame(rafId);
		}
		if (intervalId !== null) {
			clearInterval(intervalId);
		}
	});
	//#endregion

	//#region Computed
	const positionClasses = $derived.by(() => {
		switch (position) {
			case 'top-left':
				return 'top-4 left-4';
			case 'top-right':
				return 'top-4 right-4';
			case 'bottom-left':
				return 'bottom-4 left-4';
			case 'bottom-right':
				return 'bottom-4 right-4';
			default:
				return 'top-4 right-4';
		}
	});

	const fpsColor = $derived.by(() => {
		if (fps >= 55) return 'text-green-400';
		if (fps >= 30) return 'text-yellow-400';
		return 'text-red-400';
	});
	//#endregion
</script>

<div class="fixed {positionClasses} z-50 pointer-events-none">
	<div class="bg-black/70 text-white font-mono text-sm px-3 py-2 rounded-lg backdrop-blur-sm">
		<div class="flex items-center gap-2">
			<span class="text-gray-400">FPS:</span>
			<span class="{fpsColor} font-bold">{fps}</span>
		</div>

		{#if detailed}
			<div class="flex items-center gap-2 mt-1 text-xs">
				<span class="text-gray-500">Frame:</span>
				<span class="text-gray-300">{frameTime}ms</span>
			</div>
		{/if}
	</div>
</div>

<style>
	/* Ensure the counter doesn't interfere with interaction */
	.pointer-events-none {
		pointer-events: none;
	}
</style>
