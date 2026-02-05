<script lang="ts">
	/**
	 * Performance Debugging Component for Phase 5
	 * Helps identify performance bottlenecks by toggling individual features
	 */
	import { Canvas, Skybox, Starfield, Sun } from '$lib/components/solar-system';
	import PerformanceTracker from '$lib/components/solar-system/PerformanceTracker.svelte';
	import WebGLStats, { type WebGLStats as WebGLStatsType } from '$lib/components/solar-system/WebGLStats.svelte';
	import { PerformanceMonitor, type PerformanceMetrics } from '$lib/utils/performance-monitor';
	import type { DeviceProfile } from '$lib/types/solar-system';
	import { T } from '@threlte/core';

	//#region Performance State
	const monitor = new PerformanceMonitor({
		initialTier: 'medium',
		onQualityChange: (p) => { profile = p; },
		onActiveChange: (a) => { isActive = a; }
	});

	let metrics = $state<PerformanceMetrics>(monitor.getMetrics());
	let profile = $state<DeviceProfile>(monitor.getProfile());
	let isActive = $state(true);
	let webglStats = $state<WebGLStatsType>({
		calls: 0,
		triangles: 0,
		points: 0,
		lines: 0,
		geometries: 0,
		textures: 0,
		programs: 0
	});

	function updateMetrics() {
		metrics = monitor.getMetrics();
	}

	function updateWebGLStats(stats: WebGLStatsType) {
		webglStats = stats;
	}
	//#endregion

	//#region Baseline Measurements
	interface Measurement {
		label: string;
		fps: number;
		frameTime: number;
		timestamp: number;
	}

	let measurements = $state<Measurement[]>([]);
	let isRecording = $state(false);
	let recordingTimer: ReturnType<typeof setTimeout> | null = null;

	function startMeasurement(label: string) {
		if (isRecording) return;
		isRecording = true;
		
		// Wait 2 seconds for FPS to stabilize, then record
		recordingTimer = setTimeout(() => {
			measurements.push({
				label,
				fps: metrics.fps,
				frameTime: metrics.frameTime,
				timestamp: Date.now()
			});
			isRecording = false;
		}, 2000);
	}

	function clearMeasurements() {
		measurements = [];
	}
	//#endregion

	//#region Component Toggles
	let showSkybox = $state(true);
	let showStarfield = $state(true);
	let showSun = $state(true);
	let showGrid = $state(true);
	let showLights = $state(true);

	// Skybox settings (only 4k texture exists)
	const skyboxPath = '/textures/skybox/milky-way-4k.webp';

	// Starfield settings
	let starCount = $state(2000);
	let starTwinkle = $state(true);

	// Sun settings
	let sunGlow = $state(true);
	let sunLensflare = $state(false);
	let sunAnimate = $state(true);

	// Canvas settings
	let antialiasing = $state(false);
	let logarithmicDepthBuffer = $state(true);

	// Grid settings
	let gridSize = $state(10000);
	let gridDivisions = $state(100);
	//#endregion

	//#region Derived Values
	const fpsColor = $derived(
		metrics.fps >= 58 ? '#00ff88' : metrics.fps >= 28 ? '#ffaa00' : '#ff4444'
	);

	// Calculate impact of each feature based on measurements
	const featureImpacts = $derived.by(() => {
		if (measurements.length === 0) return [];
		const baseline = measurements[0];
		return measurements.slice(1).map(m => ({
			label: m.label,
			fpsDelta: m.fps - baseline.fps,
			frameTimeDelta: m.frameTime - baseline.frameTime
		}));
	});
	//#endregion
</script>

<div class="test-container">
	<div class="canvas-wrapper">
		<Canvas initialTier="medium" onReady={() => console.log('Canvas ready!')}>
			<PerformanceTracker {monitor} onUpdate={updateMetrics} />
			<WebGLStats onStats={updateWebGLStats} />

			<!-- Camera -->
			<T.PerspectiveCamera
				makeDefault
				position={[0, 500, 2000]}
				fov={60}
				near={0.1}
				far={1000000}
			/>

			<!-- Lights -->
			{#if showLights}
				<T.AmbientLight intensity={0.03} color="#ffffff" />
			{/if}

			<!-- Components -->
			{#if showSkybox}
				<Skybox
					texturePath={skyboxPath}
					animate={false}
				/>
			{/if}

			{#if showStarfield}
				<Starfield
					count={starCount}
					twinkle={starTwinkle}
					prefersReducedMotion={!starTwinkle}
				/>
			{/if}

			{#if showSun}
				<Sun
					radius={200}
					lightIntensity={3.0}
					textureResolution={profile.textureResolution}
					showGlow={sunGlow}
					showLensflare={sunLensflare}
					animate={sunAnimate}
					prefersReducedMotion={!sunAnimate}
				/>
			{/if}

			{#if showGrid}
				<T.GridHelper args={[gridSize, gridDivisions, '#222', '#111']} />
			{/if}
		</Canvas>
	</div>

	<!-- Debug Panel -->
	<div class="debug-panel">
		<h2>🔍 Performance Debugger</h2>

		<!-- Real-time Stats -->
		<div class="section">
			<h3>Current Performance</h3>
			<p>
				<strong>FPS:</strong>
				<span class="fps-value" style="color: {fpsColor}">
					{metrics.fps.toFixed(1)}
				</span>
			</p>
			<p><strong>Frame Time:</strong> {metrics.frameTime.toFixed(2)}ms</p>
			<p><strong>Stable:</strong> {metrics.isStable ? 'Yes' : 'No'}</p>
			<p><strong>Dropped Frames:</strong> {metrics.droppedFrames}</p>
		</div>

		<!-- WebGL Stats -->
		<div class="section webgl-stats">
			<h3>🎮 WebGL Renderer Stats</h3>
			<div class="stats-grid">
				<div class="stat">
					<span class="stat-label">Draw Calls</span>
					<span class="stat-value" class:warning={webglStats.calls > 50} class:bad={webglStats.calls > 100}>
						{webglStats.calls}
					</span>
				</div>
				<div class="stat">
					<span class="stat-label">Triangles</span>
					<span class="stat-value" class:warning={webglStats.triangles > 50000} class:bad={webglStats.triangles > 100000}>
						{webglStats.triangles.toLocaleString()}
					</span>
				</div>
				<div class="stat">
					<span class="stat-label">Points</span>
					<span class="stat-value">
						{webglStats.points.toLocaleString()}
					</span>
				</div>
				<div class="stat">
					<span class="stat-label">Lines</span>
					<span class="stat-value">
						{webglStats.lines.toLocaleString()}
					</span>
				</div>
				<div class="stat">
					<span class="stat-label">Geometries</span>
					<span class="stat-value" class:warning={webglStats.geometries > 20}>
						{webglStats.geometries}
					</span>
				</div>
				<div class="stat">
					<span class="stat-label">Textures</span>
					<span class="stat-value" class:warning={webglStats.textures > 10}>
						{webglStats.textures}
					</span>
				</div>
			</div>
		</div>

		<!-- Measurement Recording -->
		<div class="section">
			<h3>Baseline Measurements</h3>
			<div class="button-group">
				<button
					onclick={() => startMeasurement('Baseline (All On)')}
					disabled={isRecording}
				>
					{isRecording ? 'Recording...' : 'Record Baseline'}
				</button>
				<button onclick={clearMeasurements}>Clear</button>
			</div>
			{#if measurements.length > 0}
				<div class="measurements">
					{#each measurements as m, i}
						<div class="measurement" class:baseline={i === 0}>
							<div class="m-label">{m.label}</div>
							<div class="m-fps">{m.fps.toFixed(1)} FPS</div>
							<div class="m-time">{m.frameTime.toFixed(2)}ms</div>
						</div>
					{/each}
				</div>
			{/if}
			{#if featureImpacts.length > 0}
				<div class="impacts">
					<h4>Impact Analysis</h4>
					{#each featureImpacts as impact}
						<div class="impact-row">
							<span class="impact-label">{impact.label}:</span>
							<span class="impact-fps" class:negative={impact.fpsDelta < 0}>
								{impact.fpsDelta > 0 ? '+' : ''}{impact.fpsDelta.toFixed(1)} FPS
							</span>
							<span class="impact-time" class:negative={impact.frameTimeDelta > 0}>
								{impact.frameTimeDelta > 0 ? '+' : ''}{impact.frameTimeDelta.toFixed(2)}ms
							</span>
						</div>
					{/each}
				</div>
			{/if}
		</div>

		<!-- Component Toggles -->
		<div class="section">
			<h3>Components</h3>
			<label class="toggle">
				<input type="checkbox" bind:checked={showSkybox} />
				<span>Skybox (Milky Way)</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showStarfield} />
				<span>Starfield ({starCount} stars)</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showSun} />
				<span>Sun (with effects)</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showGrid} />
				<span>Grid Helper</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showLights} />
				<span>Ambient Light</span>
			</label>
		</div>

		<!-- Skybox Settings -->
		{#if showSkybox}
			<div class="section">
				<h3>Skybox</h3>
				<p class="info">Using 4K texture (only resolution available)</p>
				<button
					class="measure-btn"
					onclick={() => startMeasurement('Skybox 4k')}
					disabled={isRecording}
				>
					Measure Impact
				</button>
			</div>
		{/if}

		<!-- Starfield Settings -->
		{#if showStarfield}
			<div class="section">
				<h3>Starfield</h3>
				<div class="slider-row">
					<label for="star-count">Count: {starCount}</label>
					<input
						id="star-count"
						type="range"
						min="0"
						max="10000"
						step="500"
						bind:value={starCount}
					/>
				</div>
				<label class="toggle">
					<input type="checkbox" bind:checked={starTwinkle} />
					<span>Twinkle Animation</span>
				</label>
				<button
					class="measure-btn"
					onclick={() => startMeasurement(`Stars: ${starCount}${starTwinkle ? ' (twinkle)' : ''}`)}
					disabled={isRecording}
				>
					Measure Impact
				</button>
			</div>
		{/if}

		<!-- Sun Settings -->
		{#if showSun}
			<div class="section">
				<h3>Sun</h3>
				<label class="toggle">
					<input type="checkbox" bind:checked={sunGlow} />
					<span>Glow Sprite</span>
				</label>
				<label class="toggle">
					<input type="checkbox" bind:checked={sunLensflare} />
					<span>Lens Flare</span>
				</label>
				<label class="toggle">
					<input type="checkbox" bind:checked={sunAnimate} />
					<span>Pulse Animation</span>
				</label>
				<button
					class="measure-btn"
					onclick={() => startMeasurement(`Sun (glow:${sunGlow}, flare:${sunLensflare})`)}
					disabled={isRecording}
				>
					Measure Impact
				</button>
			</div>
		{/if}

		<!-- Grid Settings -->
		{#if showGrid}
			<div class="section">
				<h3>Grid Helper</h3>
				<div class="slider-row">
					<label for="grid-size">Size: {gridSize}</label>
					<input
						id="grid-size"
						type="range"
						min="1000"
						max="50000"
						step="1000"
						bind:value={gridSize}
					/>
				</div>
				<div class="slider-row">
					<label for="grid-divisions">Divisions: {gridDivisions}</label>
					<input
						id="grid-divisions"
						type="range"
						min="10"
						max="200"
						step="10"
						bind:value={gridDivisions}
					/>
				</div>
				<p class="info">Vertices: {(gridDivisions + 1) * 4}</p>
				<button
					class="measure-btn"
					onclick={() => startMeasurement(`Grid ${gridSize}/${gridDivisions}`)}
					disabled={isRecording}
				>
					Measure Impact
				</button>
			</div>
		{/if}

		<!-- Test Scenarios -->
		<div class="section">
			<h3>Quick Tests</h3>
			<button class="test-btn" onclick={() => {
				showSkybox = false;
				showStarfield = false;
				showSun = false;
				showGrid = false;
			}}>
				Empty Scene
			</button>
			<button class="test-btn" onclick={() => {
				showSkybox = true;
				showStarfield = false;
				showSun = false;
				showGrid = false;
			}}>
				Skybox Only
			</button>
			<button class="test-btn" onclick={() => {
				showSkybox = false;
				showStarfield = true;
				showSun = false;
				showGrid = false;
			}}>
				Stars Only
			</button>
			<button class="test-btn" onclick={() => {
				showSkybox = false;
				showStarfield = false;
				showSun = true;
				showGrid = false;
			}}>
				Sun Only
			</button>
		</div>

		<!-- Browser Info -->
		<div class="section">
			<h3>System Info</h3>
			<p><strong>User Agent:</strong> {navigator.userAgent.split(' ').slice(-2).join(' ')}</p>
			<p><strong>Pixel Ratio:</strong> {window.devicePixelRatio}x</p>
			<p><strong>Screen:</strong> {window.screen.width}x{window.screen.height}</p>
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
		width: 320px;
		max-height: calc(100vh - 40px);
		overflow-y: auto;
		background: rgba(0, 0, 0, 0.95);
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
	}

	.section h3 {
		margin: 0 0 8px 0;
		font-size: 10px;
		color: #888;
		text-transform: uppercase;
		letter-spacing: 0.5px;
	}

	.section h4 {
		margin: 12px 0 6px 0;
		font-size: 10px;
		color: #4a9eff;
	}

	.section p {
		margin: 4px 0;
		line-height: 1.4;
	}

	.fps-value {
		font-weight: bold;
		font-size: 1.4em;
	}

	.button-group {
		display: flex;
		gap: 6px;
		margin-bottom: 8px;
	}

	button {
		padding: 6px 10px;
		font-size: 11px;
		background: rgba(255, 255, 255, 0.1);
		border: 1px solid rgba(255, 255, 255, 0.2);
		color: #fff;
		border-radius: 4px;
		cursor: pointer;
		transition: all 0.15s;
	}

	button:hover:not(:disabled) {
		background: rgba(255, 255, 255, 0.2);
	}

	button:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.measure-btn, .test-btn {
		width: 100%;
		margin-top: 6px;
		background: rgba(74, 158, 255, 0.2);
		border-color: rgba(74, 158, 255, 0.4);
	}

	.test-btn {
		background: rgba(255, 170, 0, 0.2);
		border-color: rgba(255, 170, 0, 0.4);
	}

	.measurements {
		margin-top: 8px;
		max-height: 200px;
		overflow-y: auto;
	}

	.measurement {
		display: grid;
		grid-template-columns: 1fr auto auto;
		gap: 8px;
		padding: 6px;
		margin-bottom: 4px;
		background: rgba(255, 255, 255, 0.05);
		border-radius: 4px;
		font-size: 11px;
	}

	.measurement.baseline {
		background: rgba(0, 255, 136, 0.1);
		border: 1px solid rgba(0, 255, 136, 0.3);
	}

	.m-label {
		font-weight: 500;
	}

	.m-fps {
		color: #00ff88;
	}

	.m-time {
		color: #4a9eff;
	}

	.impacts {
		margin-top: 8px;
	}

	.impact-row {
		display: grid;
		grid-template-columns: 1fr auto auto;
		gap: 8px;
		padding: 4px;
		font-size: 10px;
	}

	.impact-fps, .impact-time {
		font-weight: 600;
	}

	.impact-fps.negative, .impact-time.negative {
		color: #ff4444;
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
		margin: 4px 0;
	}

	/* WebGL Stats */
	.webgl-stats {
		background: rgba(74, 158, 255, 0.08);
		border: 1px solid rgba(74, 158, 255, 0.2);
	}

	.stats-grid {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 8px;
	}

	.stat {
		display: flex;
		flex-direction: column;
		background: rgba(0, 0, 0, 0.2);
		padding: 6px;
		border-radius: 4px;
	}

	.stat-label {
		font-size: 9px;
		color: #888;
		text-transform: uppercase;
	}

	.stat-value {
		font-size: 14px;
		font-weight: bold;
		color: #4a9eff;
		font-family: monospace;
	}

	.stat-value.warning {
		color: #ffaa00;
	}

	.stat-value.bad {
		color: #ff4444;
	}
</style>
