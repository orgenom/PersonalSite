<script lang="ts">
	/**
	 * Main scene component that composes the entire solar system.
	 *
	 * Responsibilities:
	 * - Renders all celestial bodies (Sun, planets, moons, asteroid belt)
	 * - Handles post-processing effects (bloom)
	 * - Manages lighting setup
	 * - Passes device profile to all components
	 * - Coordinates with journey state for visibility and animations
	 */
	import { T, useThrelte, useTask } from '@threlte/core';
	import { onDestroy, onMount } from 'svelte';
	import {
		EffectComposer,
		EffectPass,
		RenderPass,
		BloomEffect,
		ToneMappingEffect,
		ToneMappingMode
	} from 'postprocessing';
	import { HalfFloatType } from 'three';

	// Components
	import Skybox from './Skybox.svelte';
	import Starfield from './Starfield.svelte';
	import Sun from './Sun.svelte';
	import Planet from './Planet.svelte';
	import Moon from './Moon.svelte';
	import SaturnRings from './SaturnRings.svelte';
	import AsteroidBelt from './AsteroidBelt.svelte';
	import OrbitPath from './OrbitPath.svelte';
	import CustomDestination from './CustomDestination.svelte';
	import EasterEggs from './EasterEggs.svelte';
	import Rocket from './Rocket.svelte';
	import CameraController from './CameraController.svelte';
	import PerformanceTracker from './PerformanceTracker.svelte';
	import DebugPath from './DebugPath.svelte';

	// Data
	import { PLANETS, getAllPlanets } from '$lib/data/planets';
	import { getMoonsForPlanet } from '$lib/data/moons';
	import { CUSTOM_DESTINATIONS, getVisibleDestinations } from '$lib/data/custom-destinations';
	import { DEFAULT_JOURNEY_ROUTE } from '$lib/data/journey-route';

	// Utilities
	import {
		getPlanetPosition,
		getPlanetRadius,
		getCurrentJulianDate
	} from '$lib/utils/orbital-mechanics';
	import { PerformanceMonitor } from '$lib/utils/performance-monitor';

	// Types
	import type {
		DeviceProfile,
		TextureResolution,
		JourneyPhase,
		JourneyStop,
		Position3D,
		MoonData,
		CustomDestination as CustomDestinationType
	} from '$lib/types/solar-system';

	//#region Props
	interface Props {
		/** Device profile for quality settings */
		profile?: DeviceProfile;
		/** Current scroll progress (0-1) */
		scrollProgress?: number;
		/** Current journey phase */
		phase?: JourneyPhase;
		/** Progress within the current phase (0-1) */
		phaseProgress?: number;
		/** Heat intensity (0-1) */
		heatIntensity?: number;
		/** Camera shake intensity */
		cameraShakeIntensity?: number;
		/** Current simulation time in ms */
		simulationTime?: number;
		/** Override star count */
		starCount?: number;
		/** Override texture resolution */
		textureResolution?: TextureResolution;
		/** Whether bloom is enabled */
		bloomEnabled?: boolean;
		/** Bloom intensity */
		bloomIntensity?: number;
		/** Bloom threshold */
		bloomThreshold?: number;
		/** Whether to show the skybox */
		showSkybox?: boolean;
		/** Whether to show stars */
		showStarfield?: boolean;
		/** Whether to show the sun */
		showSun?: boolean;
		/** Whether to show planets */
		showPlanets?: boolean;
		/** Whether to show moons */
		showMoons?: boolean;
		/** Whether to show orbit paths */
		showOrbits?: boolean;
		/** Whether to show the asteroid belt */
		showAsteroidBelt?: boolean;
		/** Whether to show custom destinations */
		showCustomDestinations?: boolean;
		/** Whether to show easter eggs */
		showEasterEggs?: boolean;
		/** Whether to show the rocket */
		showRocket?: boolean;
		/** Whether to use the camera controller */
		useCameraController?: boolean;
		/** Whether to show FPS counter */
		showFpsCounter?: boolean;
		/** Whether to show debug path visualization */
		showDebugPath?: boolean;
		/** Journey route configuration */
		journeyRoute?: JourneyStop[];
		/** Debug mode */
		debug?: boolean;
	}

	let {
		profile,
		scrollProgress = 0,
		phase = 'LANDED_ORIGIN',
		phaseProgress = 0,
		heatIntensity = 0,
		cameraShakeIntensity = 0,
		simulationTime = Date.now(),
		starCount,
		textureResolution,
		bloomEnabled = true,
		bloomIntensity = 0.5,
		bloomThreshold = 0.85,
		showSkybox = true,
		showStarfield = true,
		showSun = true,
		showPlanets = true,
		showMoons = true,
		showOrbits = false,
		showAsteroidBelt = true,
		showCustomDestinations = true,
		showEasterEggs = true,
		showRocket = true,
		useCameraController = true,
		showFpsCounter = false,
		showDebugPath = false,
		journeyRoute = DEFAULT_JOURNEY_ROUTE,
		debug = false
	}: Props = $props();
	//#endregion

	//#region Computed Profile Values
	const effectiveStarCount = $derived(starCount ?? profile?.starCount ?? 2000);
	const effectiveTextureRes = $derived(textureResolution ?? profile?.textureResolution ?? '2k');
	const effectiveBloomEnabled = $derived(bloomEnabled && (profile?.bloomEnabled ?? true));
	const prefersReducedMotion = $derived(profile?.prefersReducedMotion ?? false);
	const effectiveShadowsEnabled = $derived(profile?.shadowsEnabled ?? false);
	const effectiveAtmosphereEnabled = $derived(profile?.atmosphereEnabled ?? true);
	const effectiveAsteroidCount = $derived(profile?.asteroidCount ?? 1500);
	// Lens flare enabled on medium+ devices when not in reduced motion mode
	const effectiveLensflareEnabled = $derived(
		!prefersReducedMotion && (profile?.tier === 'medium' || profile?.tier === 'high')
	);
	//#endregion

	//#region Julian Date
	const julianDate = $derived(getCurrentJulianDate());
	//#endregion

	//#region Planet Positions
	const allPlanets = getAllPlanets();

	// Calculate all planet positions reactively
	const planetPositions = $derived.by(() => {
		const positions: Record<string, Position3D> = {};
		for (const planet of allPlanets) {
			positions[planet.id] = getPlanetPosition(planet.id, julianDate);
		}
		return positions;
	});

	// Get planet radii
	const planetRadii = $derived.by(() => {
		const radii: Record<string, number> = {};
		for (const planet of allPlanets) {
			radii[planet.id] = getPlanetRadius(planet.id);
		}
		return radii;
	});

	// Get moons for each planet
	const moonsByPlanet = $derived.by(() => {
		const moons: Record<string, MoonData[]> = {};
		for (const planet of allPlanets) {
			moons[planet.id] = getMoonsForPlanet(planet.id);
		}
		return moons;
	});

	// Get visible custom destinations
	const visibleDestinations = $derived(getVisibleDestinations(scrollProgress));
	//#endregion

	//#region Post-Processing Setup
	const { renderer, scene, camera, size, autoRender } = useThrelte();

	let composer: EffectComposer | null = $state(null);
	let bloomEffect: BloomEffect | null = $state(null);

	/**
	 * Initializes the post-processing composer.
	 */
	function initComposer() {
		if (!renderer || !scene || !camera.current) return;

		// Dispose existing composer
		if (composer) {
			composer.dispose();
		}

		// Create new composer with multisampling for quality
		composer = new EffectComposer(renderer, {
			frameBufferType: HalfFloatType,
			multisampling: profile?.antialiasing ? 4 : 0
		});

		// Render pass (renders the scene)
		const renderPass = new RenderPass(scene, camera.current);
		composer.addPass(renderPass);

		// Bloom effect
		if (effectiveBloomEnabled) {
			bloomEffect = new BloomEffect({
				intensity: bloomIntensity,
				luminanceThreshold: bloomThreshold,
				luminanceSmoothing: 0.025,
				mipmapBlur: true
			});

			// Tone mapping for HDR handling
			const toneMappingEffect = new ToneMappingEffect({
				mode: ToneMappingMode.ACES_FILMIC
			});

			const effectPass = new EffectPass(camera.current, bloomEffect, toneMappingEffect);
			composer.addPass(effectPass);
		}

		// Set initial size
		composer.setSize(size.current.width, size.current.height);
	}

	// Initialize composer when camera is ready
	$effect(() => {
		if (camera.current && renderer && scene) {
			initComposer();
		}
	});

	// Handle size changes
	$effect(() => {
		if (composer && size.current) {
			composer.setSize(size.current.width, size.current.height);
		}
	});

	// Update bloom intensity dynamically
	$effect(() => {
		if (bloomEffect) {
			bloomEffect.intensity = bloomIntensity;
		}
	});

	// Clean up on destroy
	onDestroy(() => {
		if (composer) {
			composer.dispose();
			composer = null;
		}
	});
	//#endregion

	//#region Custom Render Loop
	// Use custom render loop for post-processing when bloom is enabled
	// Disable autoRender when we're handling rendering ourselves
	$effect(() => {
		if (effectiveBloomEnabled && autoRender) {
			autoRender.set(false);
		} else if (!effectiveBloomEnabled && autoRender) {
			autoRender.set(true);
		}
	});

	// Render with composer in the task loop
	useTask((delta) => {
		if (composer && effectiveBloomEnabled) {
			composer.render(delta);
		}
	});
	//#endregion

	//#region Performance Monitor
	let performanceMonitor: PerformanceMonitor | null = $state(null);
	let fps = $state(60);

	onMount(() => {
		if (showFpsCounter) {
			performanceMonitor = new PerformanceMonitor({
				initialTier: profile?.tier ?? 'medium',
				onQualityChange: (newProfile) => {
					if (debug) {
						console.log('Quality changed:', newProfile.tier);
					}
				}
			});
		}
	});

	function handlePerformanceUpdate() {
		if (performanceMonitor) {
			fps = performanceMonitor.getMetrics().fps;
		}
	}
	//#endregion

	//#region Interaction Handlers
	function handlePlanetClick(planetId: string) {
		if (debug) {
			console.log('Planet clicked:', planetId);
		}
	}

	function handlePlanetHover(planetId: string, hovering: boolean) {
		if (debug) {
			console.log('Planet hover:', planetId, hovering);
		}
	}

	function handleDestinationClick(destination: CustomDestinationType) {
		if (debug) {
			console.log('Destination clicked:', destination.id);
		}
		// Navigate to destination content
		if (destination.content.route) {
			// Internal navigation
			window.location.href = destination.content.route;
		} else if (destination.content.url) {
			// External link
			window.open(destination.content.url, '_blank');
		}
	}

	function handleMoonClick(moonId: string) {
		if (debug) {
			console.log('Moon clicked:', moonId);
		}
	}
	//#endregion
</script>

<!-- Ambient light for minimal fill (space should be dark) -->
<T.AmbientLight intensity={0.03} color="#ffffff" />

<!-- Optional: Hemisphere light for subtle top/bottom color difference -->
<T.HemisphereLight
	skyColor="#111133"
	groundColor="#000000"
	intensity={0.02}
/>

<!-- Space environment -->
{#if showSkybox}
	<Skybox animate={!prefersReducedMotion} />
{/if}

{#if showStarfield}
	<Starfield
		count={effectiveStarCount}
		twinkle={!prefersReducedMotion}
		{prefersReducedMotion}
	/>
{/if}

{#if showSun}
	<Sun
		textureResolution={effectiveTextureRes}
		animate={!prefersReducedMotion}
		{prefersReducedMotion}
		showLensflare={effectiveLensflareEnabled}
	/>
{/if}

<!-- Planets -->
{#if showPlanets}
	{#each allPlanets as planet (planet.id)}
		{@const position = planetPositions[planet.id]}
		{@const radius = planetRadii[planet.id]}

		<Planet
			planetId={planet.id}
			{position}
			textureResolution={effectiveTextureRes}
			showAtmosphere={effectiveAtmosphereEnabled}
			animate={!prefersReducedMotion}
			{prefersReducedMotion}
			onClick={handlePlanetClick}
			onHover={handlePlanetHover}
		/>

		<!-- Saturn's rings -->
		{#if planet.id === 'saturn'}
			<T.Group position={[position.x, position.y, position.z]}>
				<SaturnRings
					saturnRadius={radius}
					textureResolution={effectiveTextureRes}
				/>
			</T.Group>
		{/if}

		<!-- Moons for this planet -->
		{#if showMoons}
			{@const moons = moonsByPlanet[planet.id]}
			{#each moons as moon (moon.id)}
				<Moon
					{moon}
					parentPosition={position}
					{simulationTime}
					textureResolution={effectiveTextureRes === '4k' ? '2k' : '1k'}
					animate={!prefersReducedMotion}
					{prefersReducedMotion}
					onClick={handleMoonClick}
				/>
			{/each}
		{/if}

		<!-- Orbit path for this planet -->
		{#if showOrbits}
			<OrbitPath
				planetId={planet.id}
				{julianDate}
				visible={true}
			/>
		{/if}
	{/each}
{/if}

<!-- Asteroid Belt -->
{#if showAsteroidBelt}
	<AsteroidBelt
		count={effectiveAsteroidCount}
		animate={!prefersReducedMotion}
		{prefersReducedMotion}
	/>
{/if}

<!-- Custom Destinations -->
{#if showCustomDestinations}
	{#each visibleDestinations as destination (destination.id)}
		<CustomDestination
			{destination}
			{simulationTime}
			{julianDate}
			animate={!prefersReducedMotion}
			{prefersReducedMotion}
			onClick={handleDestinationClick}
		/>
	{/each}
{/if}

<!-- Easter Eggs -->
{#if showEasterEggs}
	<EasterEggs
		{scrollProgress}
		{phase}
		{julianDate}
		animate={!prefersReducedMotion}
		{debug}
	/>
{/if}

<!-- Rocket -->
{#if showRocket}
	<Rocket
		{scrollProgress}
		{phase}
		{phaseProgress}
		{heatIntensity}
		{journeyRoute}
		{julianDate}
		animate={!prefersReducedMotion}
		{prefersReducedMotion}
		visible={phase !== 'LANDED_ORIGIN' && phase !== 'LANDED_DEST'}
		{debug}
	/>
{/if}

<!-- Debug Path Visualization -->
{#if showDebugPath || debug}
	<DebugPath
		{journeyRoute}
		{scrollProgress}
		{julianDate}
		visible={showDebugPath || debug}
	/>
{/if}

<!-- Camera Controller -->
{#if useCameraController}
	<CameraController
		{scrollProgress}
		{phase}
		{phaseProgress}
		{journeyRoute}
		{simulationTime}
		{julianDate}
		{cameraShakeIntensity}
		enableShake={!prefersReducedMotion}
		animate={!prefersReducedMotion}
		{debug}
	/>
{:else}
	<!-- Default camera (for testing without scroll) -->
	<T.PerspectiveCamera
		makeDefault
		position={[0, 500, 2000]}
		fov={60}
		near={0.1}
		far={1000000}
	/>
{/if}

<!-- Performance Tracker -->
{#if showFpsCounter && performanceMonitor}
	<PerformanceTracker
		monitor={performanceMonitor}
		onUpdate={handlePerformanceUpdate}
	/>
{/if}

<!-- Debug: FPS Counter Overlay -->
{#if showFpsCounter && debug}
	<T.Group position={[0, 0, 0]}>
		<!-- FPS is displayed in the UI layer, not in 3D -->
	</T.Group>
{/if}
