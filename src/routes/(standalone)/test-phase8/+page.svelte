<script lang="ts">
	/**
	 * Phase 8 Test Page: Rocket & Effects
	 * Tests Rocket component with heat effects, engine exhaust, and launch/landing animations.
	 */
	import { Canvas } from '$lib/components/solar-system';
	import PerformanceTracker from '$lib/components/solar-system/PerformanceTracker.svelte';
	import CameraController from '$lib/components/solar-system/CameraController.svelte';
	import Rocket from '$lib/components/solar-system/Rocket.svelte';
	import Planet from '$lib/components/solar-system/Planet.svelte';
	import Moon from '$lib/components/solar-system/Moon.svelte';
	import SaturnRings from '$lib/components/solar-system/SaturnRings.svelte';
	import AsteroidBelt from '$lib/components/solar-system/AsteroidBelt.svelte';
	import OrbitPath from '$lib/components/solar-system/OrbitPath.svelte';
	import Skybox from '$lib/components/solar-system/Skybox.svelte';
	import Starfield from '$lib/components/solar-system/Starfield.svelte';
	import Sun from '$lib/components/solar-system/Sun.svelte';

	import { PerformanceMonitor, type PerformanceMetrics } from '$lib/utils/performance-monitor';
	import type { DeviceProfile, DeviceTier, TextureResolution, JourneyPhase } from '$lib/types/solar-system';
	import { T } from '@threlte/core';

	// Data imports
	import { getAllPlanets } from '$lib/data/planets';
	import { getMoonsForPlanet } from '$lib/data/moons';
	import { DEFAULT_JOURNEY_ROUTE } from '$lib/stores/journey.svelte';
	import {
		getPlanetPosition,
		getPlanetRadius,
		getCurrentJulianDate
	} from '$lib/utils/orbital-mechanics';

	//#region Performance State
	const monitor = new PerformanceMonitor({
		initialTier: 'medium',
		onQualityChange: (p) => {
			profile = p;
		}
	});

	let metrics = $state<PerformanceMetrics>(monitor.getMetrics());
	let profile = $state<DeviceProfile>(monitor.getProfile());

	function updateMetrics() {
		metrics = monitor.getMetrics();
	}

	function setTier(tier: DeviceTier) {
		monitor.setTier(tier);
		profile = monitor.getProfile();
	}
	//#endregion

	//#region Journey State Simulation
	let scrollProgress = $state(0);
	let simulationTime = $state(Date.now());
	let julianDate = $state(getCurrentJulianDate());
	let animate = $state(true);
	let rocketScale = $state(1.0);
	let showRocket = $state(true);
	let debugRocket = $state(false);

	// Phase thresholds
	const PHASE_THRESHOLDS = {
		landed: 0.0,
		heating: 0.1,
		liftoff: 0.2,
		cruise: 0.3,
		approach: 0.7,
		landing: 0.9
	};

	// Calculate which stop we're in
	const currentStopIndex = $derived.by(() => {
		for (let i = 0; i < DEFAULT_JOURNEY_ROUTE.length; i++) {
			const stop = DEFAULT_JOURNEY_ROUTE[i];
			if (scrollProgress >= stop.scrollStart && scrollProgress < stop.scrollEnd) {
				return i;
			}
		}
		return DEFAULT_JOURNEY_ROUTE.length - 1;
	});

	const currentStop = $derived(DEFAULT_JOURNEY_ROUTE[currentStopIndex]);
	const isLastStop = $derived(currentStopIndex === DEFAULT_JOURNEY_ROUTE.length - 1);

	const progressInStop = $derived.by(() => {
		const stopRange = currentStop.scrollEnd - currentStop.scrollStart;
		if (stopRange <= 0) return 0;
		return Math.max(0, Math.min(1, (scrollProgress - currentStop.scrollStart) / stopRange));
	});

	const phase = $derived.by((): JourneyPhase => {
		if (progressInStop <= PHASE_THRESHOLDS.heating) return 'LANDED_ORIGIN';
		if (progressInStop < PHASE_THRESHOLDS.liftoff) return 'HEATING';
		if (progressInStop < PHASE_THRESHOLDS.cruise) return 'LIFTOFF';
		if (progressInStop < PHASE_THRESHOLDS.approach) return 'CRUISE';
		if (progressInStop < PHASE_THRESHOLDS.landing) return 'APPROACH';
		if (isLastStop || progressInStop >= 0.95) return 'LANDED_DEST';
		return 'LANDING';
	});

	const phaseProgress = $derived.by(() => {
		switch (phase) {
			case 'HEATING':
				return (progressInStop - PHASE_THRESHOLDS.heating) / (PHASE_THRESHOLDS.liftoff - PHASE_THRESHOLDS.heating);
			case 'LIFTOFF':
				return (progressInStop - PHASE_THRESHOLDS.liftoff) / (PHASE_THRESHOLDS.cruise - PHASE_THRESHOLDS.liftoff);
			case 'CRUISE':
				return (progressInStop - PHASE_THRESHOLDS.cruise) / (PHASE_THRESHOLDS.approach - PHASE_THRESHOLDS.cruise);
			case 'APPROACH':
				return (progressInStop - PHASE_THRESHOLDS.approach) / (PHASE_THRESHOLDS.landing - PHASE_THRESHOLDS.approach);
			case 'LANDING':
				return (progressInStop - PHASE_THRESHOLDS.landing) / (1.0 - PHASE_THRESHOLDS.landing);
			default:
				return 1;
		}
	});

	// Heat calculation
	const heatIntensity = $derived.by(() => {
		switch (phase) {
			case 'LANDED_ORIGIN':
			case 'LANDED_DEST':
				return 0;
			case 'HEATING':
				return phaseProgress;
			case 'LIFTOFF':
				return 1.0;
			case 'CRUISE':
				return Math.max(0.2, 1.0 - phaseProgress * 0.8);
			case 'APPROACH':
				return 0.3;
			case 'LANDING':
				return 0.1 * (1 - phaseProgress);
			default:
				return 0;
		}
	});

	// Camera shake during heating
	const cameraShakeIntensity = $derived(phase === 'HEATING' ? phaseProgress * 0.03 : 0);

	// Is rocket visible (not during landed at destination for final stop)
	const isRocketVisible = $derived(showRocket && (phase !== 'LANDED_DEST' || !isLastStop));
	//#endregion

	//#region Scene State
	let showSkybox = $state(true);
	let showStarfield = $state(true);
	let showSun = $state(true);
	let showPlanets = $state(true);
	let showMoons = $state(false);
	let showOrbits = $state(true);
	let showAsteroidBelt = $state(false);
	//#endregion

	//#region Derived Data
	const planets = $derived(getAllPlanets());

	const planetPositions = $derived.by(() => {
		const positions: Record<string, { x: number; y: number; z: number }> = {};
		for (const planet of planets) {
			positions[planet.id] = getPlanetPosition(planet.id, julianDate);
		}
		return positions;
	});

	const effectiveTextureRes = $derived<TextureResolution>(profile.textureResolution);
	//#endregion

	//#region Display Helpers
	const fpsColor = $derived(
		metrics.fps >= 58 ? '#00ff88' : metrics.fps >= 28 ? '#ffaa00' : '#ff4444'
	);

	const phaseColor = $derived.by(() => {
		switch (phase) {
			case 'LANDED_ORIGIN':
			case 'LANDED_DEST':
				return '#00ff88';
			case 'HEATING':
				return '#ff6600';
			case 'LIFTOFF':
				return '#ff0066';
			case 'CRUISE':
				return '#4a9eff';
			case 'APPROACH':
				return '#ffaa00';
			case 'LANDING':
				return '#00ffaa';
			default:
				return '#ffffff';
		}
	});

	const heatColor = $derived.by(() => {
		if (heatIntensity <= 0) return '#c0c0c0';
		if (heatIntensity < 0.3) return '#ff6600';
		if (heatIntensity < 0.6) return '#ff3300';
		if (heatIntensity < 0.8) return '#ff0000';
		if (heatIntensity < 0.95) return '#ff6666';
		return '#ffccaa';
	});
	//#endregion

	//#region Auto-Scroll Animation
	let autoScroll = $state(false);
	let autoScrollSpeed = $state(0.03);

	$effect(() => {
		if (!autoScroll || !animate) return;

		const interval = setInterval(() => {
			scrollProgress = (scrollProgress + autoScrollSpeed * 0.01) % 1;
		}, 16);

		return () => clearInterval(interval);
	});
	//#endregion
</script>

<div class="test-container">
	<div class="canvas-wrapper">
		<Canvas initialTier={profile.tier}>
			<PerformanceTracker {monitor} onUpdate={updateMetrics} />

			<!-- Camera Controller -->
			<CameraController
				{scrollProgress}
				{phase}
				{phaseProgress}
				journeyRoute={DEFAULT_JOURNEY_ROUTE}
				{simulationTime}
				{julianDate}
				{cameraShakeIntensity}
				enableShake={true}
				baseFov={60}
				smoothing={0.1}
				{animate}
			/>

			<!-- Ambient light -->
			<T.AmbientLight intensity={0.05} />

			<!-- Space environment -->
			{#if showSkybox}
				<Skybox animate={animate && !profile.prefersReducedMotion} />
			{/if}

			{#if showStarfield}
				<Starfield
					count={profile.starCount}
					twinkle={animate && !profile.prefersReducedMotion}
				/>
			{/if}

			{#if showSun}
				<Sun
					textureResolution={effectiveTextureRes}
					animate={animate && !profile.prefersReducedMotion}
				/>
			{/if}

			<!-- Orbit paths -->
			{#if showOrbits}
				{#each ['earth', 'mars', 'jupiter', 'saturn'] as planetId}
					<OrbitPath
						{planetId}
						{julianDate}
						color="#333333"
						opacity={0.3}
					/>
				{/each}
			{/if}

			<!-- Asteroid belt -->
			{#if showAsteroidBelt}
				<AsteroidBelt
					count={profile.asteroidCount}
					animate={animate && !profile.prefersReducedMotion}
				/>
			{/if}

			<!-- Planets -->
			{#if showPlanets}
				{#each planets as planet}
					{@const pos = planetPositions[planet.id]}
					<Planet
						planetId={planet.id}
						position={pos}
						textureResolution={effectiveTextureRes}
						showAtmosphere={profile.atmosphereEnabled}
						animate={animate && !profile.prefersReducedMotion}
					/>

					<!-- Saturn's rings -->
					{#if planet.id === 'saturn'}
						<T.Group position={[pos.x, pos.y, pos.z]}>
							<SaturnRings
								saturnRadius={getPlanetRadius('saturn')}
								textureResolution={effectiveTextureRes}
							/>
						</T.Group>
					{/if}

					<!-- Moons for this planet -->
					{#if showMoons}
						{#each getMoonsForPlanet(planet.id) as moon}
							<Moon
								{moon}
								parentPosition={pos}
								{simulationTime}
								textureResolution="1k"
								animate={animate && !profile.prefersReducedMotion}
							/>
						{/each}
					{/if}
				{/each}
			{/if}

			<!-- Rocket -->
			<Rocket
				{scrollProgress}
				{phase}
				{phaseProgress}
				{heatIntensity}
				journeyRoute={DEFAULT_JOURNEY_ROUTE}
				{julianDate}
				scale={rocketScale}
				{animate}
				visible={isRocketVisible}
				debug={debugRocket}
			/>
		</Canvas>
	</div>

	<!-- Debug Panel -->
	<div class="debug-panel">
		<h2>Phase 8: Rocket & Effects</h2>

		<div class="section">
			<h3>Performance</h3>
			<p>
				<strong>FPS:</strong>
				<span class="fps-value" style="color: {fpsColor}">{metrics.fps.toFixed(1)}</span>
				<span class="tier-badge tier-{profile.tier}">{profile.tier}</span>
			</p>
		</div>

		<div class="section">
			<h3>Journey Progress</h3>
			<div class="slider-row">
				<input
					type="range"
					min="0"
					max="1"
					step="0.001"
					bind:value={scrollProgress}
					disabled={autoScroll}
				/>
				<span>{(scrollProgress * 100).toFixed(1)}%</span>
			</div>
			<label class="toggle">
				<input type="checkbox" bind:checked={autoScroll} />
				<span>Auto-Scroll</span>
			</label>
			{#if autoScroll}
				<div class="slider-row">
					<span style="min-width: 50px">Speed:</span>
					<input
						type="range"
						min="0.01"
						max="0.2"
						step="0.01"
						bind:value={autoScrollSpeed}
					/>
					<span>{autoScrollSpeed.toFixed(2)}</span>
				</div>
			{/if}
		</div>

		<div class="section">
			<h3>Current Phase</h3>
			<p>
				<span class="phase-badge" style="background: {phaseColor}">{phase}</span>
			</p>
			<p><strong>Stop:</strong> {currentStop.planet} ({currentStop.section})</p>
			<p><strong>Progress in Stop:</strong> {(progressInStop * 100).toFixed(1)}%</p>
			<p><strong>Phase Progress:</strong> {(phaseProgress * 100).toFixed(1)}%</p>
		</div>

		<div class="section">
			<h3>Rocket State</h3>
			<p>
				<strong>Heat:</strong>
				<span class="heat-bar">
					<span class="heat-fill" style="width: {heatIntensity * 100}%; background: {heatColor}"></span>
				</span>
				<span>{(heatIntensity * 100).toFixed(0)}%</span>
			</p>
			<p><strong>Heat Color:</strong> <span class="color-swatch" style="background: {heatColor}"></span> {heatColor}</p>
			<p><strong>Visible:</strong> {isRocketVisible ? 'Yes' : 'No'}</p>
			<label class="toggle">
				<input type="checkbox" bind:checked={showRocket} />
				<span>Show Rocket</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={debugRocket} />
				<span>Debug Logging</span>
			</label>
		</div>

		<div class="section">
			<h3>Rocket Scale</h3>
			<div class="slider-row">
				<input
					type="range"
					min="0.5"
					max="3"
					step="0.1"
					bind:value={rocketScale}
				/>
				<span>{rocketScale.toFixed(1)}x</span>
			</div>
		</div>

		<div class="section">
			<h3>Quality Tier</h3>
			<div class="tier-buttons">
				<button class:active={profile.tier === 'low'} onclick={() => setTier('low')}>Low</button>
				<button class:active={profile.tier === 'medium'} onclick={() => setTier('medium')}>Med</button>
				<button class:active={profile.tier === 'high'} onclick={() => setTier('high')}>High</button>
			</div>
		</div>

		<div class="section">
			<h3>Components</h3>
			<label class="toggle">
				<input type="checkbox" bind:checked={showSkybox} />
				<span>Skybox</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showStarfield} />
				<span>Starfield</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showSun} />
				<span>Sun</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showPlanets} />
				<span>Planets</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showMoons} />
				<span>Moons</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showOrbits} />
				<span>Orbit Paths</span>
			</label>
			<label class="toggle">
				<input type="checkbox" bind:checked={showAsteroidBelt} />
				<span>Asteroid Belt</span>
			</label>
		</div>

		<div class="section">
			<h3>Animation</h3>
			<label class="toggle">
				<input type="checkbox" bind:checked={animate} />
				<span>Enable Animations</span>
			</label>
		</div>

		<div class="section">
			<h3>Phase Quick Jump</h3>
			<div class="phase-buttons">
				<button onclick={() => (scrollProgress = 0.0)}>Landed (Earth)</button>
				<button onclick={() => (scrollProgress = 0.04)}>Heating</button>
				<button onclick={() => (scrollProgress = 0.06)}>Liftoff</button>
				<button onclick={() => (scrollProgress = 0.12)}>Cruise</button>
				<button onclick={() => (scrollProgress = 0.20)}>Approach</button>
				<button onclick={() => (scrollProgress = 0.24)}>Landing</button>
				<button onclick={() => (scrollProgress = 0.26)}>Landed (Mars)</button>
				<button onclick={() => (scrollProgress = 0.5)}>Jupiter</button>
				<button onclick={() => (scrollProgress = 0.75)}>Saturn</button>
			</div>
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
		color: #ff6600;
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
		display: flex;
		align-items: center;
		gap: 8px;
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

	.tier-low { background: #ff4444; }
	.tier-medium { background: #ffaa00; color: #000; }
	.tier-high { background: #00ff88; color: #000; }

	.phase-badge {
		display: inline-block;
		padding: 4px 12px;
		border-radius: 4px;
		font-size: 12px;
		font-weight: 600;
		color: #000;
	}

	.heat-bar {
		flex: 1;
		height: 8px;
		background: rgba(255, 255, 255, 0.1);
		border-radius: 4px;
		overflow: hidden;
	}

	.heat-fill {
		height: 100%;
		transition: width 0.1s, background 0.2s;
	}

	.color-swatch {
		display: inline-block;
		width: 16px;
		height: 16px;
		border-radius: 3px;
		border: 1px solid rgba(255, 255, 255, 0.3);
	}

	.tier-buttons, .phase-buttons {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
	}

	.tier-buttons button, .phase-buttons button {
		flex: 1;
		min-width: 50px;
		padding: 6px 8px;
		font-size: 10px;
		background: rgba(255, 255, 255, 0.1);
		border: 1px solid rgba(255, 255, 255, 0.2);
		color: #fff;
		border-radius: 4px;
		cursor: pointer;
		transition: all 0.15s;
	}

	.phase-buttons button {
		min-width: 80px;
	}

	.tier-buttons button:hover, .phase-buttons button:hover {
		background: rgba(255, 255, 255, 0.2);
	}

	.tier-buttons button.active {
		background: #4a9eff;
		border-color: #4a9eff;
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
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.slider-row input[type='range'] {
		flex: 1;
		height: 6px;
		-webkit-appearance: none;
		appearance: none;
		background: rgba(255, 255, 255, 0.1);
		border-radius: 3px;
	}

	.slider-row input[type='range']::-webkit-slider-thumb {
		-webkit-appearance: none;
		width: 14px;
		height: 14px;
		background: #4a9eff;
		border-radius: 50%;
		cursor: pointer;
	}

	.slider-row span {
		min-width: 40px;
		text-align: right;
		color: #888;
	}
</style>
