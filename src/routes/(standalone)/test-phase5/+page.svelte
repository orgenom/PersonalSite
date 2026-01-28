<script lang="ts">
	/**
	 * Phase 5 Test Page: Space Environment
	 * Tests Skybox, Starfield, Sun, and Bloom post-processing.
	 */
	import { Canvas, Scene, Skybox, Starfield, Sun } from '$lib/components/solar-system';
	import PerformanceTracker from '$lib/components/solar-system/PerformanceTracker.svelte';
	import { PerformanceMonitor, type PerformanceMetrics } from '$lib/utils/performance-monitor';
	import type { DeviceProfile, DeviceTier } from '$lib/types/solar-system';
	import { T, useThrelte } from '@threlte/core';

	//#region Performance State
	const monitor = new PerformanceMonitor({
		initialTier: 'medium',
		onQualityChange: (p) => {
			profile = p;
		},
		onActiveChange: (a) => {
			isActive = a;
		}
	});

	let metrics = $state<PerformanceMetrics>(monitor.getMetrics());
	let profile = $state<DeviceProfile>(monitor.getProfile());
	let isActive = $state(true);

	function updateMetrics() {
		metrics = monitor.getMetrics();
	}

	function setTier(tier: DeviceTier) {
		monitor.setTier(tier);
		profile = monitor.getProfile();
	}
	//#endregion

	//#region Component State
	let showSkybox = $state(true);
	let showStarfield = $state(true);
	let showSun = $state(true);
	let bloomEnabled = $state(true);
	let bloomIntensity = $state(0.5);
	let bloomThreshold = $state(0.85);
	let starCount = $state(2000);
	let cameraDistance = $state(2000);
	let cameraHeight = $state(500);
	let autoRotate = $state(true);

	// Derive effective values based on profile
	const effectiveStarCount = $derived(
		profile.tier === 'low' ? Math.min(500, starCount) :
		profile.tier === 'medium' ? Math.min(2000, starCount) :
		starCount
	);
	//#endregion

	//#region Computed
	const fpsColor = $derived(
		metrics.fps >= 58 ? '#00ff88' : metrics.fps >= 28 ? '#ffaa00' : '#ff4444'
	);
	//#endregion
</script>

<div class="test-container">
	<!-- Fixed Canvas -->
	<div class="canvas-wrapper">
		<Canvas
			initialTier={profile.tier}
			onReady={() => console.log('Canvas ready!')}
		>
			<PerformanceTracker {monitor} onUpdate={updateMetrics} />

			<!-- Camera with adjustable distance -->
			<T.PerspectiveCamera
				makeDefault
				position={[0, cameraHeight, cameraDistance]}
				fov={60}
				near={0.1}
				far={1000000}
			/>

			<!-- Ambient light (minimal for space) -->
			<T.AmbientLight intensity={0.03} color="#ffffff" />

			<!-- Phase 5 Components -->
			{#if showSkybox}
				<Skybox animate={autoRotate && !profile.prefersReducedMotion} />
			{/if}

			{#if showStarfield}
				<Starfield
					count={effectiveStarCount}
					twinkle={autoRotate && !profile.prefersReducedMotion}
					prefersReducedMotion={profile.prefersReducedMotion}
				/>
			{/if}

			{#if showSun}
				<Sun
					radius={200}
					lightIntensity={3.0}
					textureResolution={profile.textureResolution}
					animate={autoRotate && !profile.prefersReducedMotion}
					prefersReducedMotion={profile.prefersReducedMotion}
				/>
			{/if}

			<!-- Reference grid for scale -->
			<T.GridHelper args={[10000, 100, '#222', '#111']} />
		</Canvas>
	</div>

	<!-- Debug Panel -->
	<div class="debug-panel">
		<h2>Phase 5: Space Environment</h2>

		<div class="section">
			<h3>Performance</h3>
			<p>
				<strong>FPS:</strong>
				<span class="fps-value" style="color: {fpsColor}">{metrics.fps.toFixed(1)}</span>
				<span class="tier-badge tier-{profile.tier}">{profile.tier}</span>
			</p>
			<p><strong>Frame Time:</strong> {metrics.frameTime.toFixed(2)}ms</p>
			<p><strong>Stable:</strong> {metrics.isStable ? 'Yes' : 'No'}</p>
		</div>

		<div class="section">
			<h3>Quality Tier</h3>
			<div class="tier-buttons">
				<button class:active={profile.tier === 'low'} onclick={() => setTier('low')}>Low</button>
				<button class:active={profile.tier === 'medium'} onclick={() => setTier('medium')}>Med</button>
				<button class:active={profile.tier === 'high'} onclick={() => setTier('high')}>High</button>
			</div>
			<p class="tier-info">
				Stars: {profile.starCount} | Textures: {profile.textureResolution}
			</p>
		</div>

		<div class="section">
			<h3>Components</h3>
			<label class="toggle">
				<input type="checkbox" bind:checked={showSkybox} />
				<span>Skybox (Milky Way)</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showStarfield} />
				<span>Starfield ({effectiveStarCount} stars)</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showSun} />
				<span>Sun (with glow)</span>
			</label>
		</div>

		<div class="section">
			<h3>Post-Processing</h3>
			<label class="toggle">
				<input type="checkbox" bind:checked={bloomEnabled} />
				<span>Bloom Effect</span>
			</label>
			{#if bloomEnabled}
				<div class="slider-row">
					<label for="bloom-intensity">Intensity: {bloomIntensity.toFixed(2)}</label>
					<input id="bloom-intensity" type="range" min="0" max="2" step="0.05" bind:value={bloomIntensity} />
				</div>
				<div class="slider-row">
					<label for="bloom-threshold">Threshold: {bloomThreshold.toFixed(2)}</label>
					<input id="bloom-threshold" type="range" min="0" max="1" step="0.05" bind:value={bloomThreshold} />
				</div>
			{/if}
		</div>

		<div class="section">
			<h3>Camera</h3>
			<div class="slider-row">
				<label for="camera-distance">Distance: {cameraDistance}</label>
				<input id="camera-distance" type="range" min="500" max="10000" step="100" bind:value={cameraDistance} />
			</div>
			<div class="slider-row">
				<label for="camera-height">Height: {cameraHeight}</label>
				<input id="camera-height" type="range" min="0" max="2000" step="50" bind:value={cameraHeight} />
			</div>
		</div>

		<div class="section">
			<h3>Animation</h3>
			<label class="toggle">
				<input type="checkbox" bind:checked={autoRotate} />
				<span>Enable Animations</span>
			</label>
			<p class="info">Reduced Motion: {profile.prefersReducedMotion ? 'Yes' : 'No'}</p>
		</div>

		<div class="section">
			<h3>Star Count Override</h3>
			<div class="slider-row">
				<label for="star-count">Stars: {starCount}</label>
				<input id="star-count" type="range" min="100" max="10000" step="100" bind:value={starCount} />
			</div>
			<p class="info">Effective: {effectiveStarCount} (limited by tier)</p>
		</div>
	</div>
</div>

<style>
	.test-container {
		width: 100%;
		height: 100vh;
		overflow: hidden;
		position: relative;
	}

	.canvas-wrapper {
		position: fixed;
		inset: 0;
		background: #000;
	}

	.debug-panel {
		position: fixed;
		top: 20px;
		left: 20px;
		width: 280px;
		max-height: calc(100vh - 40px);
		overflow-y: auto;
		background: rgba(0, 0, 0, 0.9);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: 12px;
		padding: 16px;
		font-family: system-ui, -apple-system, sans-serif;
		font-size: 12px;
		color: #fff;
		backdrop-filter: blur(10px);
		z-index: 100;
	}

	.debug-panel h2 {
		margin: 0 0 16px 0;
		font-size: 14px;
		color: #00ff88;
	}

	.section {
		margin-bottom: 16px;
		padding-bottom: 12px;
		border-bottom: 1px solid rgba(255, 255, 255, 0.1);
	}

	.section:last-child {
		border-bottom: none;
		margin-bottom: 0;
		padding-bottom: 0;
	}

	.section h3 {
		margin: 0 0 8px 0;
		font-size: 10px;
		color: #888;
		text-transform: uppercase;
		letter-spacing: 0.5px;
	}

	.section p {
		margin: 4px 0;
		line-height: 1.4;
	}

	.section strong {
		color: #aaa;
	}

	.fps-value {
		font-weight: bold;
		font-size: 1.2em;
	}

	.tier-badge {
		display: inline-block;
		padding: 2px 8px;
		border-radius: 4px;
		font-size: 10px;
		font-weight: 600;
		margin-left: 8px;
	}

	.tier-low {
		background: #ff4444;
	}

	.tier-medium {
		background: #ffaa00;
		color: #000;
	}

	.tier-high {
		background: #00ff88;
		color: #000;
	}

	.tier-buttons {
		display: flex;
		gap: 6px;
		margin-bottom: 8px;
	}

	.tier-buttons button {
		flex: 1;
		padding: 6px 10px;
		font-size: 11px;
		background: rgba(255, 255, 255, 0.1);
		border: 1px solid rgba(255, 255, 255, 0.2);
		color: #fff;
		border-radius: 4px;
		cursor: pointer;
		transition: all 0.15s;
	}

	.tier-buttons button:hover {
		background: rgba(255, 255, 255, 0.2);
	}

	.tier-buttons button.active {
		background: #4a9eff;
		border-color: #4a9eff;
	}

	.tier-info {
		color: #666;
		font-size: 10px;
		margin: 0;
	}

	.toggle {
		display: flex;
		align-items: center;
		gap: 8px;
		margin: 6px 0;
		cursor: pointer;
	}

	.toggle input[type='checkbox'] {
		width: 16px;
		height: 16px;
		cursor: pointer;
	}

	.slider-row {
		margin: 8px 0;
	}

	.slider-row label {
		display: block;
		font-size: 11px;
		color: #aaa;
		margin-bottom: 4px;
	}

	.slider-row input[type='range'] {
		width: 100%;
		height: 6px;
		-webkit-appearance: none;
		background: rgba(255, 255, 255, 0.1);
		border-radius: 3px;
		outline: none;
	}

	.slider-row input[type='range']::-webkit-slider-thumb {
		-webkit-appearance: none;
		width: 14px;
		height: 14px;
		background: #4a9eff;
		border-radius: 50%;
		cursor: pointer;
	}

	.info {
		color: #666;
		font-size: 10px;
		margin: 4px 0 0 0;
	}
</style>
