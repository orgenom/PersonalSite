<script lang="ts">
	/**
	 * Phase 9 Test Page - Easter Eggs
	 * Tests ISS, Voyager, and Comet components.
	 */
	import { Canvas, Scene, EasterEggs, Planet, CameraController } from '$lib/components/solar-system';
	import { getDeviceProfile } from '$lib/utils/device-profile';
	import { getCurrentJulianDate, getPlanetPosition, getPlanetRadius } from '$lib/utils/orbital-mechanics';
	import { DEFAULT_JOURNEY_ROUTE } from '$lib/stores/journey.svelte';
	import type { JourneyPhase, DeviceProfile } from '$lib/types/solar-system';

	//#region State
	let scrollProgress = $state(0);
	let autoScroll = $state(false);
	let autoScrollSpeed = $state(0.001);
	let profile = $state<DeviceProfile | undefined>(undefined);
	let julianDate = $state(getCurrentJulianDate());
	let debugMode = $state(false);
	let showPlanets = $state(true);
	let forceISSVisible = $state(false);
	let forceVoyagerVisible = $state(false);
	let forceCometVisible = $state(false);
	//#endregion

	//#region Derived
	const currentPhase = $derived.by((): JourneyPhase => {
		if (scrollProgress < 0.1) return 'LANDED_ORIGIN';
		if (scrollProgress < 0.2) return 'HEATING';
		if (scrollProgress < 0.3) return 'LIFTOFF';
		if (scrollProgress < 0.7) return 'CRUISE';
		if (scrollProgress < 0.9) return 'APPROACH';
		if (scrollProgress < 0.95) return 'LANDING';
		return 'LANDED_DEST';
	});

	// Earth position for display
	const earthPos = $derived(getPlanetPosition('earth', julianDate));
	const earthRadius = $derived(getPlanetRadius('earth'));

	// Jupiter position for display
	const jupiterPos = $derived(getPlanetPosition('jupiter', julianDate));
	const jupiterRadius = $derived(getPlanetRadius('jupiter'));

	// ISS should be visible
	const issExpectedVisible = $derived(scrollProgress < 0.25 && currentPhase !== 'CRUISE');

	// Voyager should be visible
	const voyagerExpectedVisible = $derived(scrollProgress > 0.45 && scrollProgress < 0.8);
	//#endregion

	//#region Lifecycle
	$effect(() => {
		profile = getDeviceProfile();
	});

	// Auto-scroll animation
	$effect(() => {
		if (!autoScroll) return;

		const interval = setInterval(() => {
			scrollProgress = (scrollProgress + autoScrollSpeed) % 1;
		}, 16);

		return () => clearInterval(interval);
	});
	//#endregion

	//#region Quick Jump Phases
	const quickJumps = [
		{ label: 'Near Earth (ISS visible)', progress: 0.05 },
		{ label: 'Leaving Earth', progress: 0.2 },
		{ label: 'Mars approach', progress: 0.35 },
		{ label: 'Jupiter cruise (Voyager visible)', progress: 0.55 },
		{ label: 'Saturn approach', progress: 0.8 },
		{ label: 'Saturn landed', progress: 0.98 }
	];
	//#endregion
</script>

<svelte:head>
	<title>Phase 9 Test - Easter Eggs</title>
</svelte:head>

<div class="test-container">
	<!-- Debug Panel -->
	<div class="debug-panel">
		<h2>Phase 9: Easter Eggs Test</h2>

		<!-- Journey Progress -->
		<div class="control-group">
			<label>
				Journey Progress: {(scrollProgress * 100).toFixed(1)}%
				<input
					type="range"
					min="0"
					max="1"
					step="0.001"
					bind:value={scrollProgress}
				/>
			</label>
		</div>

		<!-- Quick Jump -->
		<div class="control-group">
			<label>Quick Jump:</label>
			<div class="quick-jumps">
				{#each quickJumps as jump}
					<button onclick={() => (scrollProgress = jump.progress)}>
						{jump.label}
					</button>
				{/each}
			</div>
		</div>

		<!-- Auto Scroll -->
		<div class="control-group">
			<label>
				<input type="checkbox" bind:checked={autoScroll} />
				Auto Scroll
			</label>
			{#if autoScroll}
				<label>
					Speed: {(autoScrollSpeed * 1000).toFixed(1)}
					<input
						type="range"
						min="0.0001"
						max="0.005"
						step="0.0001"
						bind:value={autoScrollSpeed}
					/>
				</label>
			{/if}
		</div>

		<!-- Easter Egg Status -->
		<div class="control-group status-group">
			<h3>Easter Egg Status</h3>

			<div class="status-item" class:visible={issExpectedVisible}>
				<span class="indicator"></span>
				<span>ISS (near Earth)</span>
				<span class="visibility">{issExpectedVisible ? 'Visible' : 'Hidden'}</span>
			</div>

			<div class="status-item" class:visible={voyagerExpectedVisible}>
				<span class="indicator"></span>
				<span>Voyager (Jupiter-Saturn)</span>
				<span class="visibility">{voyagerExpectedVisible ? 'Visible' : 'Hidden'}</span>
			</div>

			<div class="status-item comet">
				<span class="indicator"></span>
				<span>Comet</span>
				<span class="visibility">Random</span>
			</div>
		</div>

		<!-- Current State -->
		<div class="control-group">
			<h3>Current State</h3>
			<div class="state-info">
				<div><strong>Phase:</strong> {currentPhase}</div>
				<div><strong>Earth Visible:</strong> {scrollProgress < 0.3 ? 'Yes' : 'Distant'}</div>
				<div><strong>Jupiter Visible:</strong> {scrollProgress > 0.4 && scrollProgress < 0.65 ? 'Yes' : 'Distant'}</div>
			</div>
		</div>

		<!-- Toggles -->
		<div class="control-group">
			<label>
				<input type="checkbox" bind:checked={showPlanets} />
				Show Planets
			</label>
			<label>
				<input type="checkbox" bind:checked={debugMode} />
				Debug Logging
			</label>
		</div>

		<!-- Info -->
		<div class="control-group info">
			<h3>Easter Egg Info</h3>
			<ul>
				<li><strong>ISS:</strong> Orbits Earth, visible when near Earth (0-25%)</li>
				<li><strong>Voyager:</strong> Beyond Jupiter, visible during cruise (45-80%)</li>
				<li><strong>Comet:</strong> Randomly appears during journey</li>
			</ul>
		</div>
	</div>

	<!-- 3D Canvas -->
	<div class="canvas-container">
		<Canvas>
			<Scene
				profile={profile}
				bloomEnabled={true}
				bloomIntensity={0.6}
				showSkybox={true}
				showStarfield={true}
				showSun={true}
			/>

			<!-- Planets for reference -->
			{#if showPlanets}
				<Planet
					planetId="earth"
					position={earthPos}
					radius={earthRadius}
					textureResolution="2k"
				/>
				<Planet
					planetId="jupiter"
					position={jupiterPos}
					radius={jupiterRadius}
					textureResolution="2k"
				/>
			{/if}

			<!-- Easter Eggs Component -->
			<EasterEggs
				{scrollProgress}
				phase={currentPhase}
				{julianDate}
				animate={true}
				debug={debugMode}
			/>

			<!-- Camera -->
			<CameraController
				{scrollProgress}
				phase={currentPhase}
				phaseProgress={0.5}
				journeyRoute={DEFAULT_JOURNEY_ROUTE}
				simulationTime={Date.now()}
				{julianDate}
				enableShake={false}
			/>
		</Canvas>
	</div>
</div>

<style>
	.test-container {
		display: flex;
		width: 100%;
		height: 100vh;
		background: #000;
		color: #fff;
		font-family: system-ui, -apple-system, sans-serif;
	}

	.debug-panel {
		width: 350px;
		padding: 1rem;
		background: rgba(0, 0, 0, 0.9);
		border-right: 1px solid #333;
		overflow-y: auto;
	}

	.debug-panel h2 {
		margin: 0 0 1rem;
		font-size: 1.2rem;
		color: #4fc3f7;
	}

	.debug-panel h3 {
		margin: 0 0 0.5rem;
		font-size: 0.9rem;
		color: #81c784;
	}

	.control-group {
		margin-bottom: 1rem;
		padding-bottom: 1rem;
		border-bottom: 1px solid #333;
	}

	.control-group label {
		display: block;
		margin-bottom: 0.5rem;
		font-size: 0.85rem;
	}

	.control-group input[type="range"] {
		width: 100%;
		margin-top: 0.25rem;
	}

	.control-group input[type="checkbox"] {
		margin-right: 0.5rem;
	}

	.quick-jumps {
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem;
		margin-top: 0.5rem;
	}

	.quick-jumps button {
		padding: 0.25rem 0.5rem;
		font-size: 0.7rem;
		background: #333;
		color: #fff;
		border: 1px solid #555;
		border-radius: 3px;
		cursor: pointer;
	}

	.quick-jumps button:hover {
		background: #444;
	}

	.status-group {
		background: rgba(255, 255, 255, 0.05);
		padding: 0.75rem;
		border-radius: 4px;
	}

	.status-item {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 0;
		border-bottom: 1px solid #222;
	}

	.status-item:last-child {
		border-bottom: none;
	}

	.status-item .indicator {
		width: 10px;
		height: 10px;
		border-radius: 50%;
		background: #555;
		transition: background 0.3s;
	}

	.status-item.visible .indicator {
		background: #4caf50;
		box-shadow: 0 0 8px #4caf50;
	}

	.status-item.comet .indicator {
		background: #ff9800;
		animation: pulse 2s infinite;
	}

	@keyframes pulse {
		0%, 100% { opacity: 0.5; }
		50% { opacity: 1; }
	}

	.status-item .visibility {
		margin-left: auto;
		font-size: 0.75rem;
		color: #888;
	}

	.status-item.visible .visibility {
		color: #4caf50;
	}

	.state-info {
		font-size: 0.8rem;
		line-height: 1.6;
	}

	.info ul {
		margin: 0;
		padding-left: 1.2rem;
		font-size: 0.75rem;
		line-height: 1.8;
		color: #aaa;
	}

	.canvas-container {
		flex: 1;
		height: 100%;
	}
</style>
