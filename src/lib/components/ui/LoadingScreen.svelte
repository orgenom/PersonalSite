<script lang="ts">
	/**
	 * Loading Screen Component
	 * Displayed while textures and 3D assets are loading.
	 */
	import { fade, scale } from 'svelte/transition';
	import { cubicOut, elasticOut } from 'svelte/easing';
	import { onMount } from 'svelte';

	//#region Props
	interface Props {
		/** Whether loading screen is visible */
		visible: boolean;
		/** Optional loading progress (0-100) */
		progress?: number;
		/** Optional loading message */
		message?: string;
	}

	let { visible, progress = -1, message = 'Preparing for launch...' }: Props = $props();
	//#endregion

	//#region State
	let dots = $state('');
	let rocketPosition = $state(0);
	//#endregion

	//#region Derived
	const showProgress = $derived(progress >= 0);
	const displayProgress = $derived(Math.round(Math.max(0, Math.min(100, progress))));
	//#endregion

	//#region Animation
	onMount(() => {
		// Animated dots
		const dotsInterval = setInterval(() => {
			dots = dots.length >= 3 ? '' : dots + '.';
		}, 400);

		// Rocket animation
		const rocketInterval = setInterval(() => {
			rocketPosition = (rocketPosition + 1) % 100;
		}, 50);

		return () => {
			clearInterval(dotsInterval);
			clearInterval(rocketInterval);
		};
	});
	//#endregion
</script>

{#if visible}
	<div
		class="loading-screen"
		transition:fade={{ duration: 600, easing: cubicOut }}
		role="progressbar"
		aria-label="Loading solar system"
		aria-valuenow={showProgress ? displayProgress : undefined}
		aria-valuemin={showProgress ? 0 : undefined}
		aria-valuemax={showProgress ? 100 : undefined}
	>
		<!-- Background stars -->
		<div class="stars-bg"></div>

		<!-- Main content -->
		<div class="loading-content" transition:scale={{ start: 0.9, duration: 400, easing: cubicOut }}>
			<!-- Animated rocket icon -->
			<div class="rocket-container">
				<svg
					class="rocket-icon"
					viewBox="0 0 64 64"
					fill="none"
					xmlns="http://www.w3.org/2000/svg"
					style="transform: translateY({Math.sin(rocketPosition * 0.1) * 5}px)"
				>
					<!-- Rocket body -->
					<path
						d="M32 8 L38 24 L38 44 L32 52 L26 44 L26 24 Z"
						fill="#e0e0e0"
						stroke="#fff"
						stroke-width="1"
					/>
					<!-- Nose cone -->
					<path
						d="M32 8 L38 24 L26 24 Z"
						fill="#ff6b35"
					/>
					<!-- Window -->
					<circle cx="32" cy="30" r="4" fill="#4fc3f7" stroke="#fff" stroke-width="1" />
					<!-- Fins -->
					<path d="M26 40 L20 50 L26 48 Z" fill="#ff6b35" />
					<path d="M38 40 L44 50 L38 48 Z" fill="#ff6b35" />
					<!-- Engine glow -->
					<ellipse cx="32" cy="54" rx="4" ry="6" fill="#ff9800" opacity="0.8">
						<animate attributeName="opacity" values="0.6;1;0.6" dur="0.3s" repeatCount="indefinite" />
						<animate attributeName="ry" values="6;8;6" dur="0.2s" repeatCount="indefinite" />
					</ellipse>
					<ellipse cx="32" cy="54" rx="2" ry="4" fill="#fff" opacity="0.9">
						<animate attributeName="opacity" values="0.7;1;0.7" dur="0.2s" repeatCount="indefinite" />
					</ellipse>
				</svg>

				<!-- Exhaust trail -->
				<div class="exhaust-trail">
					{#each Array(5) as _, i}
						<span
							class="exhaust-particle"
							style="
								animation-delay: {i * 0.1}s;
								left: {48 + Math.random() * 4 - 2}%;
							"
						></span>
					{/each}
				</div>
			</div>

			<!-- Loading text -->
			<div class="loading-text">
				<h1 class="title">Solar System</h1>
				<p class="message">{message}{dots}</p>
			</div>

			<!-- Progress bar (if progress provided) -->
			{#if showProgress}
				<div class="progress-container" transition:fade={{ duration: 200 }}>
					<div class="progress-bar">
						<div class="progress-fill" style="width: {displayProgress}%"></div>
					</div>
					<span class="progress-text">{displayProgress}%</span>
				</div>
			{:else}
				<!-- Simple spinner when no progress available -->
				<div class="spinner-container">
					<div class="spinner"></div>
				</div>
			{/if}

			<!-- Fun loading tips -->
			<p class="loading-tip">
				<span class="tip-icon">&#9733;</span>
				The journey ahead covers {(4.5).toLocaleString()} billion km
			</p>
		</div>
	</div>
{/if}

<style>
	.loading-screen {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		background: #000;
		z-index: 9999;
	}

	/* Starry background */
	.stars-bg {
		position: absolute;
		inset: 0;
		background-image:
			radial-gradient(1px 1px at 20% 30%, white, transparent),
			radial-gradient(1px 1px at 40% 70%, rgba(255, 255, 255, 0.8), transparent),
			radial-gradient(1px 1px at 50% 50%, rgba(255, 255, 255, 0.6), transparent),
			radial-gradient(2px 2px at 60% 20%, white, transparent),
			radial-gradient(1px 1px at 80% 60%, rgba(255, 255, 255, 0.7), transparent),
			radial-gradient(1px 1px at 10% 90%, rgba(255, 255, 255, 0.5), transparent),
			radial-gradient(1px 1px at 90% 10%, white, transparent),
			radial-gradient(1px 1px at 30% 80%, rgba(255, 255, 255, 0.6), transparent),
			radial-gradient(2px 2px at 70% 40%, rgba(255, 255, 255, 0.9), transparent);
		background-size: 200px 200px;
		animation: twinkle 4s ease-in-out infinite;
		opacity: 0.5;
	}

	@keyframes twinkle {
		0%, 100% { opacity: 0.5; }
		50% { opacity: 0.8; }
	}

	.loading-content {
		position: relative;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 1.5rem;
		padding: 2rem;
		z-index: 1;
	}

	/* Rocket animation */
	.rocket-container {
		position: relative;
		width: 80px;
		height: 100px;
		margin-bottom: 0.5rem;
	}

	.rocket-icon {
		width: 64px;
		height: 64px;
		position: absolute;
		top: 0;
		left: 50%;
		transform: translateX(-50%);
		filter: drop-shadow(0 0 10px rgba(255, 107, 53, 0.5));
	}

	.exhaust-trail {
		position: absolute;
		bottom: -10px;
		left: 0;
		right: 0;
		height: 40px;
		overflow: hidden;
	}

	.exhaust-particle {
		position: absolute;
		width: 4px;
		height: 4px;
		background: #ff9800;
		border-radius: 50%;
		animation: exhaust 0.5s ease-out infinite;
	}

	@keyframes exhaust {
		0% {
			top: 0;
			opacity: 1;
			transform: scale(1);
		}
		100% {
			top: 40px;
			opacity: 0;
			transform: scale(0.3);
		}
	}

	/* Text */
	.loading-text {
		text-align: center;
	}

	.title {
		margin: 0 0 0.5rem;
		font-size: 1.75rem;
		font-weight: 700;
		color: #fff;
		letter-spacing: 0.1em;
		text-transform: uppercase;
	}

	.message {
		margin: 0;
		font-size: 0.9rem;
		color: rgba(255, 255, 255, 0.7);
		min-width: 180px;
	}

	/* Progress bar */
	.progress-container {
		display: flex;
		align-items: center;
		gap: 1rem;
		width: 200px;
	}

	.progress-bar {
		flex: 1;
		height: 4px;
		background: rgba(255, 255, 255, 0.1);
		border-radius: 2px;
		overflow: hidden;
	}

	.progress-fill {
		height: 100%;
		background: linear-gradient(90deg, #4fc3f7, #ff6b35);
		border-radius: 2px;
		transition: width 0.3s ease;
	}

	.progress-text {
		font-size: 0.75rem;
		color: rgba(255, 255, 255, 0.6);
		font-variant-numeric: tabular-nums;
		min-width: 3ch;
	}

	/* Spinner fallback */
	.spinner-container {
		height: 32px;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.spinner {
		width: 24px;
		height: 24px;
		border: 2px solid rgba(255, 255, 255, 0.1);
		border-top-color: #4fc3f7;
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
	}

	@keyframes spin {
		to { transform: rotate(360deg); }
	}

	/* Loading tip */
	.loading-tip {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		margin: 0;
		margin-top: 1rem;
		font-size: 0.75rem;
		color: rgba(255, 255, 255, 0.4);
	}

	.tip-icon {
		color: #f4d19b;
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.title {
			font-size: 1.5rem;
		}

		.progress-container {
			width: 160px;
		}
	}
</style>
