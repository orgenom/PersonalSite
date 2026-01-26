<script lang="ts">
	/**
	 * NightSky component creates a twinkling stars effect.
	 * Ported from the original night-sky.js to use Svelte's lifecycle.
	 */
	import { onMount } from 'svelte';

	//#region Props
	interface Props {
		starCount?: number;
	}
	let { starCount = 300 }: Props = $props();
	//#endregion

	//#region State
	interface Star {
		id: number;
		left: string;
		top: string;
		size: number;
		duration: number;
		delay: number;
		opacity: number;
	}

	let stars: Star[] = $state([]);
	//#endregion

	//#region Lifecycle
	onMount(() => {
		stars = Array.from({ length: starCount }, (_, i) => ({
			id: i,
			left: `${Math.random() * 100}%`,
			top: `${Math.random() * 100}%`,
			size: Math.random() * 2 + 1,
			duration: Math.random() * 4 + 2,
			delay: Math.random() * 3,
			opacity: Math.random() * 0.5 + 0.3
		}));
	});
	//#endregion
</script>

<div class="stars">
	{#each stars as star (star.id)}
		<div
			class="star"
			style="
				left: {star.left};
				top: {star.top};
				width: {star.size}px;
				height: {star.size}px;
				--duration: {star.duration}s;
				animation-delay: {star.delay}s;
				opacity: {star.opacity};
			"
		></div>
	{/each}
</div>

<style>
	.stars {
		position: fixed;
		top: 0;
		left: 0;
		width: 100%;
		height: 100%;
		pointer-events: none;
		z-index: 0;
	}

	.star {
		position: absolute;
		background: white;
		border-radius: 50%;
		animation: twinkle var(--duration) infinite;
	}

	@keyframes twinkle {
		0%,
		100% {
			opacity: 0.3;
			transform: scale(1);
		}
		50% {
			opacity: 1;
			transform: scale(1.2);
		}
	}
</style>
