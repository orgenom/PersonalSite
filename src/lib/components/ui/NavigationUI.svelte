<script lang="ts">
	/**
	 * Navigation UI Component
	 * Displays planet progress indicators and navigation controls.
	 */
	import { fade, fly } from 'svelte/transition';
	import { cubicOut } from 'svelte/easing';
	import { onMount } from 'svelte';
	import { scrollToStop } from '$lib/utils/scroll-engine';
	import type { JourneyStop, JourneyPhase } from '$lib/types/solar-system';

	//#region Props
	interface Props {
		/** Current scroll progress (0-1) */
		scrollProgress: number;
		/** Current journey stop index */
		currentStopIndex: number;
		/** Journey route configuration */
		journeyRoute: JourneyStop[];
		/** Current journey phase */
		phase: JourneyPhase;
	}

	let { scrollProgress, currentStopIndex, journeyRoute, phase }: Props = $props();
	//#endregion

	//#region State
	let showScrollHint = $state(true);
	let hasScrolled = $state(false);
	//#endregion

	//#region Derived
	const isLanded = $derived(phase === 'LANDED_ORIGIN' || phase === 'LANDED_DEST');
	const currentPlanet = $derived(journeyRoute[currentStopIndex]?.planet ?? 'earth');
	const currentSection = $derived(journeyRoute[currentStopIndex]?.section ?? 'about');

	// Planet display names
	const planetNames: Record<string, string> = {
		earth: 'Earth',
		mars: 'Mars',
		jupiter: 'Jupiter',
		saturn: 'Saturn',
		mercury: 'Mercury',
		venus: 'Venus',
		uranus: 'Uranus',
		neptune: 'Neptune'
	};

	// Planet colors for indicators
	const planetColors: Record<string, string> = {
		earth: '#4fc3f7',
		mars: '#ff6b35',
		jupiter: '#d4a373',
		saturn: '#f4d19b',
		mercury: '#b0b0b0',
		venus: '#e8c89f',
		uranus: '#a8e6cf',
		neptune: '#5d9cec'
	};

	// Phase display text
	const phaseText: Record<JourneyPhase, string> = {
		LANDED_ORIGIN: 'Landed',
		HEATING: 'Preparing for launch...',
		LIFTOFF: 'Liftoff!',
		CRUISE: 'En route...',
		APPROACH: 'Approaching destination',
		LANDING: 'Landing sequence',
		LANDED_DEST: 'Landed'
	};
	//#endregion

	//#region Lifecycle
	onMount(() => {
		// Hide scroll hint after user scrolls
		const handleScroll = () => {
			if (!hasScrolled && scrollProgress > 0.01) {
				hasScrolled = true;
				setTimeout(() => {
					showScrollHint = false;
				}, 1000);
			}
		};

		// Also hide after 8 seconds regardless
		const timeout = setTimeout(() => {
			showScrollHint = false;
		}, 8000);

		window.addEventListener('scroll', handleScroll, { passive: true });
		return () => {
			window.removeEventListener('scroll', handleScroll);
			clearTimeout(timeout);
		};
	});
	//#endregion

	//#region Handlers
	function handleStopClick(index: number) {
		scrollToStop(index);
	}

	function handleKeyDown(e: KeyboardEvent, index: number) {
		if (e.key === 'Enter' || e.key === ' ') {
			e.preventDefault();
			handleStopClick(index);
		}
	}
	//#endregion
</script>

<!-- Progress indicators (left side) -->
<nav class="navigation-ui" aria-label="Journey navigation">
	<!-- Planet progress dots -->
	<div class="progress-indicators" transition:fade={{ duration: 300 }}>
		{#each journeyRoute as stop, i}
			{@const isActive = i === currentStopIndex}
			{@const isComplete = scrollProgress > stop.scrollEnd}
			{@const color = planetColors[stop.planet] || '#ffffff'}
			<button
				class="stop-indicator"
				class:active={isActive}
				class:complete={isComplete}
				style="--planet-color: {color}"
				onclick={() => handleStopClick(i)}
				onkeydown={(e) => handleKeyDown(e, i)}
				aria-label="Go to {planetNames[stop.planet] || stop.planet}"
				aria-current={isActive ? 'step' : undefined}
			>
				<span class="dot"></span>
				<span class="label">{planetNames[stop.planet] || stop.planet}</span>
			</button>

			{#if i < journeyRoute.length - 1}
				<div
					class="connector"
					style="--progress: {Math.max(0, Math.min(1, (scrollProgress - stop.scrollStart) / (stop.scrollEnd - stop.scrollStart)))}"
				></div>
			{/if}
		{/each}
	</div>

	<!-- Current location label (top) -->
	<div class="location-label" transition:fade={{ duration: 300 }}>
		<span
			class="planet-name"
			style="color: {planetColors[currentPlanet]}"
		>
			{planetNames[currentPlanet] || currentPlanet}
		</span>
		<span class="phase-status">{phaseText[phase]}</span>
	</div>

	<!-- Scroll hint (bottom, first load only) -->
	{#if showScrollHint && scrollProgress < 0.02}
		<div
			class="scroll-hint"
			transition:fly={{ y: 20, duration: 500, easing: cubicOut }}
		>
			<div class="scroll-icon">
				<span class="mouse">
					<span class="wheel"></span>
				</span>
			</div>
			<span class="hint-text">Scroll to explore</span>
		</div>
	{/if}

	<!-- Skip navigation (accessible, visible on focus) -->
	<div class="skip-nav">
		<button
			class="skip-btn"
			onclick={() => handleStopClick(journeyRoute.length - 1)}
		>
			Skip to end
		</button>
	</div>
</nav>

<style>
	.navigation-ui {
		position: fixed;
		inset: 0;
		pointer-events: none;
		z-index: 100;
	}

	/* Progress indicators - left side */
	.progress-indicators {
		position: absolute;
		left: 1.5rem;
		top: 50%;
		transform: translateY(-50%);
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: 0;
	}

	.stop-indicator {
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.5rem 0;
		background: none;
		border: none;
		cursor: pointer;
		pointer-events: auto;
		transition: all 0.3s ease;
	}

	.stop-indicator .dot {
		width: 12px;
		height: 12px;
		border-radius: 50%;
		background: rgba(255, 255, 255, 0.2);
		border: 2px solid rgba(255, 255, 255, 0.3);
		transition: all 0.3s ease;
	}

	.stop-indicator.active .dot {
		background: var(--planet-color);
		border-color: var(--planet-color);
		box-shadow: 0 0 10px var(--planet-color);
	}

	.stop-indicator.complete .dot {
		background: var(--planet-color);
		border-color: var(--planet-color);
		opacity: 0.7;
	}

	.stop-indicator .label {
		font-size: 0.7rem;
		color: rgba(255, 255, 255, 0.4);
		text-transform: uppercase;
		letter-spacing: 0.1em;
		opacity: 0;
		transform: translateX(-10px);
		transition: all 0.3s ease;
	}

	.stop-indicator:hover .label,
	.stop-indicator:focus .label,
	.stop-indicator.active .label {
		opacity: 1;
		transform: translateX(0);
		color: rgba(255, 255, 255, 0.9);
	}

	.stop-indicator:focus {
		outline: none;
	}

	.stop-indicator:focus .dot {
		outline: 2px solid var(--planet-color);
		outline-offset: 2px;
	}

	.connector {
		width: 2px;
		height: 30px;
		margin-left: 5px;
		background: linear-gradient(
			to bottom,
			var(--planet-color) calc(var(--progress) * 100%),
			rgba(255, 255, 255, 0.1) calc(var(--progress) * 100%)
		);
		border-radius: 1px;
	}

	/* Location label - top center */
	.location-label {
		position: absolute;
		top: 1.5rem;
		left: 50%;
		transform: translateX(-50%);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.25rem;
	}

	.planet-name {
		font-size: 0.9rem;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.15em;
	}

	.phase-status {
		font-size: 0.7rem;
		color: rgba(255, 255, 255, 0.5);
	}

	/* Scroll hint - bottom center */
	.scroll-hint {
		position: absolute;
		bottom: 2rem;
		left: 50%;
		transform: translateX(-50%);
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.5rem;
		pointer-events: none;
	}

	.scroll-icon {
		display: flex;
		justify-content: center;
	}

	.mouse {
		width: 24px;
		height: 38px;
		border: 2px solid rgba(255, 255, 255, 0.5);
		border-radius: 12px;
		display: flex;
		justify-content: center;
		padding-top: 6px;
	}

	.wheel {
		width: 4px;
		height: 8px;
		background: rgba(255, 255, 255, 0.7);
		border-radius: 2px;
		animation: scroll-wheel 2s ease-in-out infinite;
	}

	@keyframes scroll-wheel {
		0%, 100% {
			transform: translateY(0);
			opacity: 1;
		}
		50% {
			transform: translateY(8px);
			opacity: 0.3;
		}
	}

	.hint-text {
		font-size: 0.75rem;
		color: rgba(255, 255, 255, 0.5);
		text-transform: uppercase;
		letter-spacing: 0.1em;
	}

	/* Skip navigation - accessibility */
	.skip-nav {
		position: absolute;
		top: -100px;
		left: 50%;
		transform: translateX(-50%);
		transition: top 0.3s ease;
	}

	.skip-nav:focus-within {
		top: 1rem;
	}

	.skip-btn {
		padding: 0.75rem 1.5rem;
		background: rgba(0, 0, 0, 0.8);
		color: #fff;
		border: 1px solid rgba(255, 255, 255, 0.3);
		border-radius: 0.25rem;
		font-size: 0.85rem;
		cursor: pointer;
		pointer-events: auto;
	}

	.skip-btn:hover {
		background: rgba(255, 255, 255, 0.1);
	}

	.skip-btn:focus {
		outline: 2px solid #4fc3f7;
		outline-offset: 2px;
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.progress-indicators {
			left: 0.75rem;
		}

		.stop-indicator .label {
			display: none;
		}

		.location-label {
			top: 1rem;
		}

		.scroll-hint {
			bottom: 1.5rem;
		}
	}
</style>
