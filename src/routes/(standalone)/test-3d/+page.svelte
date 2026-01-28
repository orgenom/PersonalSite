<script lang="ts">
	import { T, Canvas, useTask } from '@threlte/core';
	import { journey } from '$lib/stores/journey.svelte';
	import { PerformanceMonitor, type PerformanceMetrics } from '$lib/utils/performance-monitor';
	import PerformanceTracker from '$lib/components/solar-system/PerformanceTracker.svelte';
	import type { DeviceProfile, DeviceTier, Position3D } from '$lib/types/solar-system';
	import { onMount } from 'svelte';
	import { WebGLRenderer, Vector3, BufferGeometry, Line, LineBasicMaterial } from 'three';

	// Phase 3 imports
	import { PLANETS, getAllPlanets } from '$lib/data/planets';
	import {
		getPlanetPosition,
		getPlanetRadius,
		getOrbitPath,
		getCurrentJulianDate,
		dateToJulian
	} from '$lib/utils/orbital-mechanics';
	import { getMoonsForPlanet, scaleMoonRadius, scaleMoonOrbitalRadius } from '$lib/data/moons';
	import { DEFAULT_JOURNEY_ROUTE } from '$lib/data/journey-route';
	import { CUSTOM_DESTINATIONS, calculateDestinationPosition } from '$lib/data/custom-destinations';
	import {
		createMultiStopPath,
		getRocketTransform,
		scrollToPathProgress,
		getPathVector3s
	} from '$lib/utils/spline-path';

	// Phase 4 imports - Scroll Engine
	import {
		createScrollEngine,
		destroyScrollEngine,
		scrollToProgress,
		scrollToStop,
		scrollToNextStop,
		scrollToPrevStop,
		prefersReducedMotion,
		preventPullToRefresh,
		preventOverscroll,
		type ScrollEngineState
	} from '$lib/utils/scroll-engine';

	//#region State
	let showOrbits = $state(true);
	let showMoons = $state(true);
	let showPath = $state(true);
	let showDestinations = $state(true);
	let simulationTime = $state(Date.now());
	let snapEnabled = $state(false);

	// Scroll engine state
	let scrollEngineState = $state<ScrollEngineState | null>(null);
	let scrollEngineReady = $state(false);

	// Performance monitoring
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
	//#endregion

	//#region Phase 3 Data
	const julianDate = getCurrentJulianDate();

	// Planet positions (scaled for visualization)
	const planetPositions = $derived.by(() => {
		const positions: Record<string, Position3D> = {};
		for (const planet of getAllPlanets()) {
			positions[planet.id] = getPlanetPosition(planet.id, julianDate);
		}
		return positions;
	});

	// Journey path
	const pathResult = $derived(createMultiStopPath(DEFAULT_JOURNEY_ROUTE, julianDate));

	// Rocket transform based on scroll
	const rocketTransform = $derived.by(() => {
		const pathProgress = scrollToPathProgress(journey.scrollProgress, DEFAULT_JOURNEY_ROUTE);
		return getRocketTransform(pathResult.curve, pathProgress);
	});

	// Path points for visualization
	const pathPoints = $derived(getPathVector3s(pathResult.curve, 200));

	// Custom destination positions
	const destinationPositions = $derived.by(() => {
		const positions: Record<string, Position3D> = {};
		for (const dest of CUSTOM_DESTINATIONS) {
			positions[dest.id] = calculateDestinationPosition(dest, simulationTime, julianDate);
		}
		return positions;
	});
	//#endregion

	//#region Lifecycle
	onMount(() => {
		// Initialize scroll engine (Phase 4)
		scrollEngineState = createScrollEngine({
			journeyContainerId: 'journey-container',
			smoothScrolling: !prefersReducedMotion(),
			lerp: 0.1,
			smoothWheel: true,
			smoothTouch: true,
			touchMultiplier: 2,
			scrub: 1.5,
			snapEnabled: snapEnabled,
			onProgress: (progress) => {
				// Progress is handled internally by scroll engine
			},
			onReady: () => {
				scrollEngineReady = true;
			}
		});

		// Prevent pull-to-refresh on mobile
		const cleanupPullToRefresh = preventPullToRefresh();
		const cleanupOverscroll = preventOverscroll();

		// Performance monitoring visibility
		const handleVisibility = () => {
			monitor.setPageVisible(!document.hidden);
			isActive = monitor.shouldRender();
		};
		document.addEventListener('visibilitychange', handleVisibility);
		monitor.setPageVisible(!document.hidden);

		return () => {
			destroyScrollEngine();
			cleanupPullToRefresh();
			cleanupOverscroll();
			document.removeEventListener('visibilitychange', handleVisibility);
		};
	});

	function createRenderer(canvas: HTMLCanvasElement): WebGLRenderer {
		return new WebGLRenderer({
			canvas,
			logarithmicDepthBuffer: true,
			antialias: profile.antialiasing,
			powerPreference: 'high-performance'
		});
	}

	function setTier(tier: DeviceTier) {
		monitor.setTier(tier);
		profile = monitor.getProfile();
	}

	// Reinitialize scroll engine when snap is toggled
	function toggleSnap() {
		snapEnabled = !snapEnabled;
		destroyScrollEngine();
		scrollEngineState = createScrollEngine({
			journeyContainerId: 'journey-container',
			smoothScrolling: !prefersReducedMotion(),
			snapEnabled: snapEnabled,
			onReady: () => {
				scrollEngineReady = true;
			}
		});
	}
	//#endregion

	//#region Derived
	const fpsColor = $derived(
		metrics.fps >= 58 ? '#00ff88' : metrics.fps >= 28 ? '#ffaa00' : '#ff4444'
	);
	//#endregion

	// Planet colors for fallback rendering
	const PLANET_COLORS: Record<string, string> = {
		mercury: '#8C7853',
		venus: '#E6C229',
		earth: '#4A90D9',
		mars: '#C1440E',
		jupiter: '#D4A574',
		saturn: '#E3C586',
		uranus: '#B5E3E3',
		neptune: '#5B5DDF'
	};
</script>

<!-- Scrollable container with ID for ScrollTrigger -->
<div id="journey-container" class="scroll-container">
	<!-- Fixed 3D Canvas -->
	<div class="canvas-wrapper">
		<Canvas {createRenderer} shadows={profile.shadowsEnabled}>
			<!-- Performance tracking -->
			<PerformanceTracker {monitor} onUpdate={updateMetrics} />

			<!-- Camera - zoomed out to see solar system -->
			<T.PerspectiveCamera makeDefault position={[0, 80, 150]} fov={60} />

			<!-- Lights -->
			<T.AmbientLight intensity={0.2} />

			<!-- Sun at origin -->
			<T.Mesh position={[0, 0, 0]}>
				<T.SphereGeometry args={[3, 32, 32]} />
				<T.MeshBasicMaterial color="#FFF5E0" />
			</T.Mesh>
			<T.PointLight position={[0, 0, 0]} color="#FFF5E0" intensity={2} distance={500} />

			<!-- Planets -->
			{#each getAllPlanets() as planet}
				{@const pos = planetPositions[planet.id]}
				{@const radius = getPlanetRadius(planet.id)}
				<T.Mesh position={[pos.x, pos.y, pos.z]}>
					<T.SphereGeometry args={[radius, 32, 32]} />
					<T.MeshStandardMaterial color={PLANET_COLORS[planet.id] ?? '#888'} />
				</T.Mesh>

				<!-- Planet label -->
				<T.Group position={[pos.x, pos.y + radius + 1, pos.z]}>
					<!-- Label sprite would go here -->
				</T.Group>

				<!-- Moons for this planet -->
				{#if showMoons}
					{#each getMoonsForPlanet(planet.id) as moon}
						{@const moonRadius = scaleMoonRadius(moon.radius)}
						{@const orbitRadius = scaleMoonOrbitalRadius(moon.orbitalRadius, planet.id)}
						{@const angle = (simulationTime / (moon.orbitalPeriod * 86400000)) * Math.PI * 2}
						<T.Mesh
							position={[
								pos.x + Math.cos(angle) * orbitRadius,
								pos.y,
								pos.z + Math.sin(angle) * orbitRadius
							]}
						>
							<T.SphereGeometry args={[Math.max(0.1, moonRadius), 16, 16]} />
							<T.MeshStandardMaterial color="#aaa" />
						</T.Mesh>
					{/each}
				{/if}
			{/each}

			<!-- Orbit indicators (simplified - just dots along orbit) -->
			{#if showOrbits}
				{#each ['earth', 'mars', 'jupiter', 'saturn'] as planetId}
					{@const orbitPoints = getOrbitPath(planetId, 32, julianDate)}
					{#each orbitPoints as point, i}
						{#if i % 4 === 0}
							<T.Mesh position={[point.x, point.y, point.z]}>
								<T.SphereGeometry args={[0.15, 4, 4]} />
								<T.MeshBasicMaterial color="#333" transparent opacity={0.4} />
							</T.Mesh>
						{/if}
					{/each}
				{/each}
			{/if}

			<!-- Journey spline path (waypoints only for simplicity) -->
			{#if showPath}
				<!-- Path waypoints as spheres -->
				{#each pathResult.waypoints as waypoint, i}
					<T.Mesh position={[waypoint.x, waypoint.y, waypoint.z]}>
						<T.SphereGeometry args={[0.4, 8, 8]} />
						<T.MeshBasicMaterial
							color={pathResult.planetPoints.some(
								(p) => p.x === waypoint.x && p.z === waypoint.z
							)
								? '#ffaa00'
								: '#00ff88'}
							transparent
							opacity={0.7}
						/>
					</T.Mesh>
				{/each}

				<!-- Path line segments between waypoints -->
				{#each pathPoints as point, i}
					{#if i % 10 === 0}
						<T.Mesh position={[point.x, point.y, point.z]}>
							<T.SphereGeometry args={[0.1, 4, 4]} />
							<T.MeshBasicMaterial color="#00ff88" transparent opacity={0.5} />
						</T.Mesh>
					{/if}
				{/each}
			{/if}

			<!-- Rocket -->
			<T.Group
				position={[rocketTransform.position.x, rocketTransform.position.y, rocketTransform.position.z]}
			>
				<T.Mesh>
					<T.ConeGeometry args={[0.5, 2, 8]} />
					<T.MeshStandardMaterial
						color="#silver"
						emissive={journey.emissiveColor}
						emissiveIntensity={journey.rocketHeat}
					/>
				</T.Mesh>
				<!-- Engine glow -->
				{#if journey.rocketHeat > 0}
					<T.PointLight
						position={[0, -1.5, 0]}
						color="#ff4400"
						intensity={journey.rocketHeat * 3}
						distance={5}
					/>
				{/if}
			</T.Group>

			<!-- Custom destinations -->
			{#if showDestinations}
				{#each CUSTOM_DESTINATIONS as dest}
					{@const pos = destinationPositions[dest.id]}
					{#if dest.type === 'portal'}
						<T.Mesh position={[pos.x, pos.y, pos.z]} rotation={[Math.PI / 2, 0, 0]}>
							<T.TorusGeometry args={[dest.radius, 0.15, 16, 32]} />
							<T.MeshBasicMaterial color={dest.color} transparent opacity={0.8} />
						</T.Mesh>
						<T.PointLight position={[pos.x, pos.y, pos.z]} color={dest.color} intensity={1} distance={10} />
					{:else if dest.type === 'station'}
						<T.Mesh position={[pos.x, pos.y, pos.z]}>
							<T.CylinderGeometry args={[0.2, 0.2, 0.8, 8]} />
							<T.MeshStandardMaterial color={dest.color ?? '#888'} metalness={0.8} />
						</T.Mesh>
					{:else}
						<T.Mesh position={[pos.x, pos.y, pos.z]}>
							<T.SphereGeometry args={[dest.radius, 16, 16]} />
							<T.MeshStandardMaterial color={dest.color ?? '#8B4513'} />
						</T.Mesh>
					{/if}
				{/each}
			{/if}

			<!-- Simple starfield -->
			{#each { length: Math.min(profile.starCount, 500) } as _, i}
				<T.Mesh
					position={[
						(Math.random() - 0.5) * 400,
						(Math.random() - 0.5) * 200,
						-100 - Math.random() * 200
					]}
				>
					<T.SphereGeometry args={[0.1 + Math.random() * 0.15, 4, 4]} />
					<T.MeshBasicMaterial color="#ffffff" />
				</T.Mesh>
			{/each}
		</Canvas>
	</div>

	<!-- Debug overlay -->
	<div class="debug-overlay">
		<h2>Phase 4: Scroll Engine Test</h2>

		<div class="debug-section">
			<h3>Scroll Engine</h3>
			<p>
				<strong>Status:</strong>
				<span class="status-badge" class:ready={scrollEngineReady}>
					{scrollEngineReady ? 'Ready' : 'Initializing...'}
				</span>
			</p>
			<p><strong>Smooth:</strong> {scrollEngineState?.isSmoothEnabled ? 'Yes' : 'No'}</p>
			<p><strong>Reduced Motion:</strong> {scrollEngineState?.prefersReducedMotion ? 'Yes' : 'No'}</p>
			<p><strong>Lenis:</strong> {scrollEngineState?.lenis ? 'Active' : 'Disabled'}</p>
		</div>

		<div class="debug-section">
			<h3>Performance</h3>
			<p>
				<strong>FPS:</strong>
				<span class="fps-value" style="color: {fpsColor}">{metrics.fps.toFixed(1)}</span>
				<span class="tier-badge tier-{profile.tier}">{profile.tier}</span>
			</p>
		</div>

		<div class="debug-section">
			<h3>Journey State</h3>
			<div class="progress-bar">
				<div class="progress-fill" style="width: {journey.scrollProgress * 100}%"></div>
			</div>
			<p><strong>Progress:</strong> {journey.scrollProgress.toFixed(3)}</p>
			<p><strong>Phase:</strong> <span class="phase-badge">{journey.phase}</span></p>
			<p><strong>Planet:</strong> {journey.currentStop.planet}</p>
			<p><strong>Section:</strong> {journey.currentSection}</p>
			<p><strong>Heat:</strong> {journey.rocketHeat.toFixed(2)}</p>
		</div>

		<div class="debug-section">
			<h3>Navigation</h3>
			<div class="nav-buttons">
				<button onclick={() => scrollToPrevStop()} disabled={journey.currentStopIndex === 0}>
					Prev
				</button>
				<button onclick={() => scrollToNextStop()} disabled={journey.isLastStop}>
					Next
				</button>
			</div>
			<div class="stop-buttons">
				{#each DEFAULT_JOURNEY_ROUTE as stop, i}
					<button
						class:active={journey.currentStopIndex === i}
						onclick={() => scrollToStop(i)}
						title={stop.section}
					>
						{stop.planet.charAt(0).toUpperCase()}
					</button>
				{/each}
			</div>
			<div class="toggle-row">
				<label>
					<input type="checkbox" checked={snapEnabled} onchange={() => toggleSnap()} />
					Snap to planets
				</label>
			</div>
		</div>

		<div class="debug-section">
			<h3>Orbital Mechanics</h3>
			<p><strong>Julian Date:</strong> {julianDate.toFixed(2)}</p>
			<p><strong>Earth pos:</strong> ({planetPositions.earth?.x.toFixed(1)}, {planetPositions.earth?.z.toFixed(1)})</p>
			<p><strong>Mars pos:</strong> ({planetPositions.mars?.x.toFixed(1)}, {planetPositions.mars?.z.toFixed(1)})</p>
		</div>

		<div class="debug-section">
			<h3>Spline Path</h3>
			<p><strong>Path length:</strong> {pathResult.length.toFixed(1)} units</p>
			<p><strong>Waypoints:</strong> {pathResult.waypoints.length}</p>
			<p>
				<strong>Rocket:</strong> ({rocketTransform.position.x.toFixed(1)}, {rocketTransform.position.y.toFixed(1)}, {rocketTransform.position.z.toFixed(1)})
			</p>
		</div>

		<div class="debug-section">
			<h3>Visibility Toggles</h3>
			<div class="toggle-row">
				<label>
					<input type="checkbox" bind:checked={showOrbits} />
					Orbits
				</label>
				<label>
					<input type="checkbox" bind:checked={showMoons} />
					Moons
				</label>
			</div>
			<div class="toggle-row">
				<label>
					<input type="checkbox" bind:checked={showPath} />
					Path
				</label>
				<label>
					<input type="checkbox" bind:checked={showDestinations} />
					Destinations
				</label>
			</div>
		</div>

		<div class="debug-section">
			<h3>Quality</h3>
			<div class="tier-buttons">
				<button class:active={profile.tier === 'low'} onclick={() => setTier('low')}>Low</button>
				<button class:active={profile.tier === 'medium'} onclick={() => setTier('medium')}>Med</button>
				<button class:active={profile.tier === 'high'} onclick={() => setTier('high')}>High</button>
			</div>
		</div>

		<p class="scroll-hint">Scroll or use arrow keys to navigate</p>
	</div>
</div>

<style>
	/* Reset for standalone page */
	:global(html) {
		height: auto;
		overflow-y: scroll;
	}

	:global(body) {
		margin: 0;
		padding: 0;
		min-height: 100vh;
		background: #000;
		color: #fff;
		font-family: system-ui, -apple-system, sans-serif;
	}

	.scroll-container {
		height: 500vh;
		position: relative;
	}

	.canvas-wrapper {
		position: fixed;
		inset: 0;
		background: #000;
	}

	.debug-overlay {
		position: fixed;
		top: 20px;
		left: 20px;
		background: rgba(0, 0, 0, 0.9);
		color: white;
		padding: 20px;
		border-radius: 12px;
		font-family: system-ui, -apple-system, sans-serif;
		font-size: 12px;
		max-width: 260px;
		z-index: 100;
		backdrop-filter: blur(10px);
		border: 1px solid rgba(255, 255, 255, 0.1);
		max-height: calc(100vh - 40px);
		overflow-y: auto;
	}

	.debug-overlay h2 {
		margin: 0 0 14px 0;
		font-size: 14px;
		color: #00ff88;
	}

	.debug-section {
		margin-bottom: 12px;
		padding-bottom: 12px;
		border-bottom: 1px solid rgba(255, 255, 255, 0.1);
	}

	.debug-section:last-of-type {
		border-bottom: none;
		margin-bottom: 8px;
		padding-bottom: 0;
	}

	.debug-section h3 {
		margin: 0 0 6px 0;
		font-size: 10px;
		color: #888;
		text-transform: uppercase;
		letter-spacing: 0.5px;
	}

	.debug-overlay p {
		margin: 2px 0;
		line-height: 1.4;
	}

	.debug-overlay strong {
		color: #aaa;
	}

	.fps-value {
		font-weight: bold;
		font-size: 1.1em;
	}

	.tier-badge {
		display: inline-block;
		padding: 1px 6px;
		border-radius: 3px;
		font-size: 10px;
		font-weight: 600;
		margin-left: 6px;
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
	}

	.tier-buttons button {
		flex: 1;
		padding: 5px 8px;
		font-size: 10px;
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

	.progress-bar {
		width: 100%;
		height: 6px;
		background: rgba(255, 255, 255, 0.1);
		border-radius: 3px;
		overflow: hidden;
		margin-bottom: 6px;
	}

	.progress-fill {
		height: 100%;
		background: linear-gradient(90deg, #4a9eff, #00ff88);
		border-radius: 3px;
		transition: width 0.1s ease-out;
	}

	.phase-badge {
		display: inline-block;
		padding: 1px 6px;
		background: #4a9eff;
		border-radius: 3px;
		font-size: 10px;
		font-weight: 600;
	}

	.toggle-row {
		display: flex;
		gap: 12px;
		margin: 4px 0;
	}

	.toggle-row label {
		display: flex;
		align-items: center;
		gap: 4px;
		cursor: pointer;
		font-size: 11px;
	}

	.toggle-row input[type='checkbox'] {
		width: 14px;
		height: 14px;
		cursor: pointer;
	}

	.scroll-hint {
		margin-top: 8px;
		color: #666;
		font-style: italic;
		text-align: center;
		font-size: 10px;
	}

	.status-badge {
		display: inline-block;
		padding: 1px 6px;
		border-radius: 3px;
		font-size: 10px;
		font-weight: 600;
		background: #ff4444;
	}

	.status-badge.ready {
		background: #00ff88;
		color: #000;
	}

	.nav-buttons {
		display: flex;
		gap: 6px;
		margin-bottom: 8px;
	}

	.nav-buttons button {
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

	.nav-buttons button:hover:not(:disabled) {
		background: rgba(255, 255, 255, 0.2);
	}

	.nav-buttons button:disabled {
		opacity: 0.3;
		cursor: not-allowed;
	}

	.stop-buttons {
		display: flex;
		gap: 4px;
		margin-bottom: 8px;
	}

	.stop-buttons button {
		flex: 1;
		padding: 6px 0;
		font-size: 10px;
		font-weight: 600;
		background: rgba(255, 255, 255, 0.1);
		border: 1px solid rgba(255, 255, 255, 0.2);
		color: #fff;
		border-radius: 4px;
		cursor: pointer;
		transition: all 0.15s;
	}

	.stop-buttons button:hover {
		background: rgba(255, 255, 255, 0.2);
	}

	.stop-buttons button.active {
		background: #4a9eff;
		border-color: #4a9eff;
	}
</style>
