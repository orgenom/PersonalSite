<script lang="ts">
	/**
	 * Threlte Canvas wrapper with adaptive performance-based quality.
	 * Monitors actual FPS and adjusts quality dynamically.
	 */
	import { Canvas } from '@threlte/core';
	import { WebGLRenderer } from 'three';
	import { onMount, untrack } from 'svelte';
	import { PerformanceMonitor } from '$lib/utils/performance-monitor';
	import { journey } from '$lib/stores/journey.svelte';
	import type { DeviceProfile, DeviceTier } from '$lib/types/solar-system';

	//#region Props
	interface Props {
		/** Optional callback when canvas is ready */
		onReady?: () => void;
		/** Initial quality tier (defaults to medium, then adapts) */
		initialTier?: DeviceTier;
		/** Render mode: 'always' for animations, 'on-demand' for static scenes */
		renderMode?: 'always' | 'on-demand' | 'manual';
		/** Children to render inside the Canvas */
		children?: import('svelte').Snippet;
	}

	let { onReady, initialTier = 'medium', renderMode = 'always', children }: Props = $props();
	//#endregion

	//#region State
	let isLoading = $state(true);
	let hasError = $state(false);
	let errorMessage = $state('');
	let isContextLost = $state(false);
	let canvasElement = $state<HTMLCanvasElement | null>(null);

	// Performance monitor instance (uses initial tier value - constructor runs once)
	const monitor = new PerformanceMonitor({
		initialTier: untrack(() => initialTier),
		onQualityChange: (p) => { profile = p; },
		onActiveChange: (a) => { isActive = a; }
	});

	let profile = $state<DeviceProfile>(monitor.getProfile());
	let isActive = $state(true);

	// Export for parent components to access
	export const performanceMonitor = monitor;
	//#endregion

	//#region Lifecycle
	onMount(() => {
		isLoading = false;

		// Page Visibility API - pause when tab is hidden
		const handleVisibilityChange = () => {
			monitor.setPageVisible(!document.hidden);
			isActive = monitor.shouldRender();
		};
		document.addEventListener('visibilitychange', handleVisibilityChange);

		// Initialize visibility state
		monitor.setPageVisible(!document.hidden);

		// Mark journey as initialized
		journey.setInitialized(true);
		onReady?.();

		return () => {
			document.removeEventListener('visibilitychange', handleVisibilityChange);
		};
	});
	//#endregion

	//#region Renderer Factory
	/**
	 * Creates a custom WebGL renderer with solar system optimizations.
	 */
	function createRenderer(canvas: HTMLCanvasElement): WebGLRenderer {
		canvasElement = canvas;
		const currentProfile = monitor.getProfile();

		const renderer = new WebGLRenderer({
			canvas,
			// Required for extreme scale differences (sun to rocket)
			logarithmicDepthBuffer: true,
			// Antialiasing based on current quality tier
			antialias: currentProfile.antialiasing,
			// Power preference - always high performance, we'll throttle via FPS
			powerPreference: 'high-performance',
			// Other settings
			preserveDrawingBuffer: false,
			alpha: false,
			depth: true,
			stencil: false,
			failIfMajorPerformanceCaveat: false
		});

		// Handle context loss
		canvas.addEventListener('webglcontextlost', handleContextLost);
		canvas.addEventListener('webglcontextrestored', handleContextRestored);

		return renderer;
	}

	/**
	 * Handle WebGL context loss.
	 */
	function handleContextLost(event: Event) {
		event.preventDefault();
		isContextLost = true;
		hasError = true;
		errorMessage = 'WebGL context was lost. Please refresh the page.';
		monitor.setActive(false);
		isActive = false;
		console.error('WebGL context lost');
	}

	/**
	 * Handle WebGL context restoration.
	 */
	function handleContextRestored() {
		isContextLost = false;
		hasError = false;
		errorMessage = '';
		monitor.setActive(true);
		monitor.reset();
		isActive = true;
		console.log('WebGL context restored');
	}
	//#endregion
</script>

<div
	class="canvas-container"
	role="img"
	aria-label="3D Solar System visualization"
>
	{#if isLoading}
		<!-- Loading state -->
		<div class="loading-overlay">
			<div class="loading-spinner"></div>
			<p class="loading-text">Initializing solar system...</p>
		</div>
	{:else if hasError}
		<!-- Error state -->
		<div class="error-overlay">
			<div class="error-icon">!</div>
			<p class="error-title">Unable to load 3D visualization</p>
			<p class="error-message">{errorMessage}</p>
			{#if isContextLost}
				<button class="retry-button" onclick={() => window.location.reload()}>
					Refresh Page
				</button>
			{/if}
		</div>
	{:else}
		<!-- Canvas ready -->
		<Canvas
			createRenderer={createRenderer}
			shadows={profile.shadowsEnabled}
			{renderMode}
		>
			{@render children?.()}
		</Canvas>
	{/if}
</div>

<style>
	.canvas-container {
		position: fixed;
		inset: 0;
		width: 100%;
		height: 100%;
		background-color: #000;
		overflow: hidden;
	}

	.loading-overlay,
	.error-overlay {
		position: absolute;
		inset: 0;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		background-color: #000;
		color: #fff;
		font-family: system-ui, -apple-system, sans-serif;
	}

	.loading-spinner {
		width: 48px;
		height: 48px;
		border: 3px solid rgba(255, 255, 255, 0.2);
		border-top-color: #fff;
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.loading-text {
		margin-top: 1rem;
		font-size: 0.875rem;
		opacity: 0.7;
	}

	.error-icon {
		font-size: 3rem;
		margin-bottom: 1rem;
	}

	.error-title {
		font-size: 1.25rem;
		font-weight: 600;
		margin-bottom: 0.5rem;
	}

	.error-message {
		font-size: 0.875rem;
		opacity: 0.7;
		max-width: 300px;
		text-align: center;
	}

	.retry-button {
		margin-top: 1.5rem;
		padding: 0.75rem 1.5rem;
		background-color: #3b82f6;
		color: white;
		border: none;
		border-radius: 0.5rem;
		font-size: 0.875rem;
		font-weight: 500;
		cursor: pointer;
		transition: background-color 0.2s;
	}

	.retry-button:hover {
		background-color: #2563eb;
	}

	.retry-button:focus {
		outline: 2px solid #60a5fa;
		outline-offset: 2px;
	}
</style>
