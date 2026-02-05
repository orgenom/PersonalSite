<script lang="ts">
	/**
	 * 3D Solar System Scrollytelling Experience
	 * Main page integrating the scroll-driven journey with UI overlays.
	 */
	import { onMount, onDestroy } from 'svelte';
	import { Canvas, Scene, Planet, Moon, SaturnRings, AsteroidBelt, OrbitPath, CustomDestination, CameraController, Rocket, EasterEggs } from '$lib/components/solar-system';
	import { journey } from '$lib/stores/journey.svelte';
	import { createScrollEngine, destroyScrollEngine, preventOverscroll, preventPullToRefresh } from '$lib/utils/scroll-engine';
	import { PerformanceMonitor } from '$lib/utils/performance-monitor';
	import { getCurrentJulianDate, getPlanetPosition, getPlanetRadius } from '$lib/utils/orbital-mechanics';
	import { getMoonsForPlanet } from '$lib/data/moons';
	import { PLANETS } from '$lib/data/planets';
	import { CUSTOM_DESTINATIONS } from '$lib/data/custom-destinations';
	import { DEFAULT_JOURNEY_ROUTE } from '$lib/data/journey-route';
	import type { DeviceProfile, CustomDestination as CustomDestinationType } from '$lib/types/solar-system';

	// UI Components
	import LoadingScreen from '$lib/components/ui/LoadingScreen.svelte';
	import NavigationUI from '$lib/components/ui/NavigationUI.svelte';
	import DestinationPopup from '$lib/components/ui/DestinationPopup.svelte';
	import AboutSection from '$lib/components/sections/AboutSection.svelte';
	import ProjectsSection from '$lib/components/sections/ProjectsSection.svelte';
	import SkillsSection from '$lib/components/sections/SkillsSection.svelte';
	import ContactSection from '$lib/components/sections/ContactSection.svelte';

	//#region State
	// Performance monitor for adaptive quality
	const monitor = new PerformanceMonitor({
		initialTier: 'medium',
		onQualityChange: (p) => {
			profile = p;
		}
	});

	let profile = $state<DeviceProfile>(monitor.getProfile());
	let isLoading = $state(true);
	let isCanvasReady = $state(false);
	let julianDate = $state(getCurrentJulianDate());
	let simulationTime = $state(Date.now());
	let selectedDestination = $state<CustomDestinationType | null>(null);

	// Cleanup functions
	let cleanupOverscroll: (() => void) | null = null;
	let cleanupPullToRefresh: (() => void) | null = null;
	//#endregion

	//#region Derived State
	// Get journey state from store
	const currentSection = $derived(journey.currentSection);
	const isContentVisible = $derived(journey.isContentVisible);
	const phase = $derived(journey.phase);
	const scrollProgress = $derived(journey.scrollProgress);
	const progressInStop = $derived(journey.progressInStop);
	const dynamicStarCount = $derived(journey.dynamicStarCount);

	// Section visibility
	const showAbout = $derived(isContentVisible && currentSection === 'about');
	const showProjects = $derived(isContentVisible && currentSection === 'projects');
	const showSkills = $derived(isContentVisible && currentSection === 'skills');
	const showContact = $derived(isContentVisible && currentSection === 'contact');

	// Planet positions
	const planetPositions = $derived.by(() => {
		const positions: Record<string, { x: number; y: number; z: number }> = {};
		for (const planet of Object.keys(PLANETS)) {
			positions[planet] = getPlanetPosition(planet, julianDate);
		}
		return positions;
	});
	//#endregion

	//#region Lifecycle
	onMount(() => {
		// Initialize scroll engine
		createScrollEngine({
			journeyContainerId: 'journey-container',
			smoothScrolling: !profile.prefersReducedMotion,
			snapEnabled: false,
			onProgress: () => {
				// Progress is automatically synced to journey store
			},
			onReady: () => {
				// Scroll engine ready
			}
		});

		// Prevent overscroll behaviors on mobile
		cleanupOverscroll = preventOverscroll();
		cleanupPullToRefresh = preventPullToRefresh();

		// Update julian date and simulation time periodically
		const timeInterval = setInterval(() => {
			julianDate = getCurrentJulianDate();
			simulationTime = Date.now();
		}, 60000); // Update every minute

		// Simulate loading completion
		const loadingTimeout = setTimeout(() => {
			if (isCanvasReady) {
				isLoading = false;
			}
		}, 2000);

		return () => {
			clearInterval(timeInterval);
			clearTimeout(loadingTimeout);
		};
	});

	onDestroy(() => {
		destroyScrollEngine();
		cleanupOverscroll?.();
		cleanupPullToRefresh?.();
	});
	//#endregion

	//#region Handlers
	function handleCanvasReady() {
		isCanvasReady = true;
		// Small delay to ensure everything is rendered
		setTimeout(() => {
			isLoading = false;
		}, 500);
	}

	function handleDestinationClick(destination: CustomDestinationType) {
		selectedDestination = destination;
	}

	function handleClosePopup() {
		selectedDestination = null;
	}
	//#endregion
</script>

<svelte:head>
	<title>Solar System Journey | Portfolio</title>
	<meta name="description" content="An interactive 3D solar system scrollytelling experience" />
</svelte:head>

<!-- Loading Screen -->
{#if isLoading}
	<LoadingScreen visible={isLoading} />
{/if}

<!-- Main Journey Container - Creates scroll height -->
<div id="journey-container" class="journey-container">
	<!-- Scroll spacer sections for each stop -->
	<div class="scroll-section" data-section="about"></div>
	<div class="scroll-section" data-section="projects"></div>
	<div class="scroll-section" data-section="skills"></div>
	<div class="scroll-section" data-section="contact"></div>
</div>

<!-- Fixed WebGL Canvas Layer -->
<div class="canvas-layer">
	<Canvas onReady={handleCanvasReady}>
		<Scene
			{profile}
			starCount={dynamicStarCount}
			bloomEnabled={profile.bloomEnabled}
			bloomIntensity={0.5}
			showSkybox={true}
			showStarfield={true}
			showSun={true}
		/>

		<!-- Render all planets -->
		{#each Object.keys(PLANETS) as planetId}
			{@const position = planetPositions[planetId]}
			{@const radius = getPlanetRadius(planetId)}
			{@const moons = getMoonsForPlanet(planetId)}
			<Planet
				{planetId}
				{position}
				{radius}
				textureResolution={profile.textureResolution}
				showAtmosphere={profile.atmosphereEnabled}
			/>

			<!-- Render moons for this planet -->
			{#each moons as moon}
				<Moon
					{moon}
					parentPosition={position}
					{simulationTime}
					textureResolution={profile.textureResolution}
				/>
			{/each}

			<!-- Saturn rings -->
			{#if planetId === 'saturn'}
				<SaturnRings
					saturnRadius={radius}
					textureResolution={profile.textureResolution}
				/>
			{/if}

			<!-- Orbit paths (subtle) -->
			<OrbitPath
				{planetId}
				{julianDate}
				color="#ffffff"
				opacity={0.1}
			/>
		{/each}

		<!-- Asteroid belt -->
		<AsteroidBelt
			count={profile.asteroidCount}
			animate={!profile.prefersReducedMotion}
		/>

		<!-- Custom destinations -->
		{#each CUSTOM_DESTINATIONS as destination}
			<CustomDestination
				{destination}
				{simulationTime}
				{julianDate}
				onClick={() => handleDestinationClick(destination)}
			/>
		{/each}

		<!-- Easter eggs -->
		<EasterEggs
			{scrollProgress}
			{phase}
			{julianDate}
			animate={!profile.prefersReducedMotion}
		/>

		<!-- Rocket -->
		<Rocket
			{scrollProgress}
			{phase}
			phaseProgress={progressInStop}
			heatIntensity={journey.rocketHeat}
			journeyRoute={DEFAULT_JOURNEY_ROUTE}
			{julianDate}
			visible={journey.isRocketVisible}
		/>

		<!-- Camera controller -->
		<CameraController
			{scrollProgress}
			{phase}
			phaseProgress={progressInStop}
			journeyRoute={DEFAULT_JOURNEY_ROUTE}
			{simulationTime}
			{julianDate}
			enableShake={phase === 'HEATING'}
		/>
	</Canvas>
</div>

<!-- Fixed UI Overlay Layer -->
<div class="ui-layer" class:content-visible={isContentVisible}>
	<!-- Navigation UI -->
	<NavigationUI
		{scrollProgress}
		currentStopIndex={journey.currentStopIndex}
		journeyRoute={DEFAULT_JOURNEY_ROUTE}
		{phase}
	/>

	<!-- Content Sections -->
	<div class="content-sections">
		<AboutSection visible={showAbout} />
		<ProjectsSection visible={showProjects} />
		<SkillsSection visible={showSkills} />
		<ContactSection visible={showContact} />
	</div>

	<!-- Destination Popup -->
	{#if selectedDestination}
		<DestinationPopup
			destination={selectedDestination}
			onClose={handleClosePopup}
		/>
	{/if}
</div>

<style>
	/* Journey container creates scroll height */
	.journey-container {
		position: relative;
		width: 100%;
		/* 500vh total scroll height - 125vh per section */
		height: 500vh;
		pointer-events: none;
	}

	.scroll-section {
		height: 125vh;
		pointer-events: none;
	}

	/* Fixed WebGL canvas layer */
	.canvas-layer {
		position: fixed;
		inset: 0;
		width: 100%;
		height: 100%;
		z-index: 0;
	}

	/* Fixed UI overlay layer */
	.ui-layer {
		position: fixed;
		inset: 0;
		width: 100%;
		height: 100%;
		z-index: 10;
		pointer-events: none;
	}

	/* Enable pointer events only when content is visible */
	.ui-layer.content-visible {
		pointer-events: auto;
	}

	/* Content sections container */
	.content-sections {
		position: absolute;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
	}
</style>
