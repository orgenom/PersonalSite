<script lang="ts">
	/**
	 * Phase 6 Test Page: Celestial Bodies
	 * Tests Planet, Atmosphere, Moon, SaturnRings, AsteroidBelt, OrbitPath, CustomDestination.
	 */
	import { Canvas } from '$lib/components/solar-system';
	import PerformanceTracker from '$lib/components/solar-system/PerformanceTracker.svelte';
	import Planet from '$lib/components/solar-system/Planet.svelte';
	import Moon from '$lib/components/solar-system/Moon.svelte';
	import SaturnRings from '$lib/components/solar-system/SaturnRings.svelte';
	import AsteroidBelt from '$lib/components/solar-system/AsteroidBelt.svelte';
	import OrbitPath from '$lib/components/solar-system/OrbitPath.svelte';
	import CustomDestination from '$lib/components/solar-system/CustomDestination.svelte';
	import Skybox from '$lib/components/solar-system/Skybox.svelte';
	import Starfield from '$lib/components/solar-system/Starfield.svelte';
	import Sun from '$lib/components/solar-system/Sun.svelte';

	import { PerformanceMonitor, type PerformanceMetrics } from '$lib/utils/performance-monitor';
	import type { DeviceProfile, DeviceTier, TextureResolution } from '$lib/types/solar-system';
	import { T } from '@threlte/core';

	// Data imports
	import { getAllPlanets, PLANETS } from '$lib/data/planets';
	import { getMoonsForPlanet } from '$lib/data/moons';
	import { CUSTOM_DESTINATIONS } from '$lib/data/custom-destinations';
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

	//#region Scene State
	let showSkybox = $state(true);
	let showStarfield = $state(true);
	let showSun = $state(true);
	let showPlanets = $state(true);
	let showMoons = $state(true);
	let showOrbits = $state(true);
	let showAsteroidBelt = $state(true);
	let showDestinations = $state(true);
	let showAtmospheres = $state(true);

	let simulationTime = $state(Date.now());
	let julianDate = $state(getCurrentJulianDate());
	let animate = $state(true);

	// Camera
	let cameraDistance = $state(150);
	let cameraHeight = $state(50);
	let cameraTarget = $state<string>('overview');

	// Selected planet for focus
	let selectedPlanet = $state<string | null>(null);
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

	// Saturn data for rings
	const saturnPos = $derived(planetPositions.saturn);
	const saturnRadius = $derived(getPlanetRadius('saturn'));

	// Camera position based on target
	const cameraPosition = $derived.by((): [number, number, number] => {
		if (cameraTarget === 'overview') {
			return [0, cameraHeight, cameraDistance];
		}
		const pos = planetPositions[cameraTarget];
		if (pos) {
			const planetRadius = getPlanetRadius(cameraTarget);
			return [
				pos.x + planetRadius * 5,
				pos.y + planetRadius * 2,
				pos.z + planetRadius * 5
			];
		}
		return [0, cameraHeight, cameraDistance];
	});

	const cameraLookAt = $derived.by((): [number, number, number] => {
		if (cameraTarget === 'overview') {
			return [0, 0, 0];
		}
		const pos = planetPositions[cameraTarget];
		return pos ? [pos.x, pos.y, pos.z] : [0, 0, 0];
	});
	//#endregion

	//#region Computed
	const fpsColor = $derived(
		metrics.fps >= 58 ? '#00ff88' : metrics.fps >= 28 ? '#ffaa00' : '#ff4444'
	);

	const effectiveTextureRes = $derived<TextureResolution>(profile.textureResolution);
	//#endregion

	//#region Handlers
	function handlePlanetClick(planetId: string) {
		selectedPlanet = planetId;
		cameraTarget = planetId;
	}

	function handleDestinationClick(dest: typeof CUSTOM_DESTINATIONS[0]) {
		console.log('Clicked destination:', dest.name, dest.content);
	}
	//#endregion
</script>

<div class="test-container">
	<div class="canvas-wrapper">
		<Canvas initialTier={profile.tier}>
			<PerformanceTracker {monitor} onUpdate={updateMetrics} />

			<!-- Camera -->
			<T.PerspectiveCamera
				makeDefault
				position={cameraPosition}
				fov={60}
				near={0.1}
				far={1000000}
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
						showAtmosphere={showAtmospheres && profile.atmosphereEnabled}
						animate={animate && !profile.prefersReducedMotion}
						onClick={handlePlanetClick}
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

			<!-- Custom destinations -->
			{#if showDestinations}
				{#each CUSTOM_DESTINATIONS as dest}
					<CustomDestination
						destination={dest}
						{simulationTime}
						{julianDate}
						animate={animate && !profile.prefersReducedMotion}
						onClick={handleDestinationClick}
					/>
				{/each}
			{/if}
		</Canvas>
	</div>

	<!-- Debug Panel -->
	<div class="debug-panel">
		<h2>Phase 6: Celestial Bodies</h2>

		<div class="section">
			<h3>Performance</h3>
			<p>
				<strong>FPS:</strong>
				<span class="fps-value" style="color: {fpsColor}">{metrics.fps.toFixed(1)}</span>
				<span class="tier-badge tier-{profile.tier}">{profile.tier}</span>
			</p>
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
				<input type="checkbox" bind:checked={showAtmospheres} />
				<span>Atmospheres</span>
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
			<label class="toggle">
				<input type="checkbox" bind:checked={showDestinations} />
				<span>Custom Destinations</span>
			</label>
		</div>

		<div class="section">
			<h3>Camera Target</h3>
			<div class="planet-buttons">
				<button
					class:active={cameraTarget === 'overview'}
					onclick={() => (cameraTarget = 'overview')}
				>
					Overview
				</button>
				{#each ['earth', 'mars', 'jupiter', 'saturn'] as planetId}
					<button
						class:active={cameraTarget === planetId}
						onclick={() => (cameraTarget = planetId)}
					>
						{planetId.charAt(0).toUpperCase() + planetId.slice(1)}
					</button>
				{/each}
			</div>
		</div>

		<div class="section">
			<h3>Camera Distance</h3>
			<div class="slider-row">
				<input
					type="range"
					min="20"
					max="300"
					step="10"
					bind:value={cameraDistance}
				/>
				<span>{cameraDistance}</span>
			</div>
		</div>

		<div class="section">
			<h3>Animation</h3>
			<label class="toggle">
				<input type="checkbox" bind:checked={animate} />
				<span>Enable Animations</span>
			</label>
		</div>

		<div class="section">
			<h3>Stats</h3>
			<p><strong>Planets:</strong> {planets.length}</p>
			<p><strong>Asteroids:</strong> {profile.asteroidCount}</p>
			<p><strong>Stars:</strong> {profile.starCount}</p>
			<p><strong>Textures:</strong> {profile.textureResolution}</p>
		</div>

		{#if selectedPlanet}
			<div class="section">
				<h3>Selected: {selectedPlanet}</h3>
				<p><strong>Moons:</strong> {getMoonsForPlanet(selectedPlanet).length}</p>
				<p><strong>Has Rings:</strong> {PLANETS[selectedPlanet]?.physical.hasRings ? 'Yes' : 'No'}</p>
				<p><strong>Has Atmosphere:</strong> {PLANETS[selectedPlanet]?.physical.hasAtmosphere ? 'Yes' : 'No'}</p>
			</div>
		{/if}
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
		width: 260px;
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

	.tier-buttons, .planet-buttons {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
	}

	.tier-buttons button, .planet-buttons button {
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

	.tier-buttons button:hover, .planet-buttons button:hover {
		background: rgba(255, 255, 255, 0.2);
	}

	.tier-buttons button.active, .planet-buttons button.active {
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
		min-width: 30px;
		text-align: right;
		color: #888;
	}
</style>
