<script lang="ts">
	/**
	 * About Section - Displayed when landed on Earth.
	 * Contains bio, introduction, and personal highlights.
	 */
	import { fade, fly } from 'svelte/transition';
	import { cubicOut } from 'svelte/easing';

	//#region Props
	interface Props {
		/** Whether this section is visible */
		visible: boolean;
	}

	let { visible }: Props = $props();
	//#endregion
</script>

{#if visible}
	<section
		class="about-section"
		transition:fade={{ duration: 400, easing: cubicOut }}
		aria-label="About Me"
	>
		<div class="content-panel" transition:fly={{ y: 30, duration: 500, delay: 100, easing: cubicOut }}>
			<div class="section-badge">
				<span class="planet-indicator earth"></span>
				<span class="location">Earth</span>
			</div>

			<h1 class="section-title">About Me</h1>

			<div class="bio">
				<p class="intro">
					Welcome to my corner of the solar system. I'm a developer who loves
					building creative, immersive experiences on the web.
				</p>

				<p>
					With a passion for blending technology and design, I create applications
					that are both functional and delightful to use. From interactive 3D
					visualizations to robust backend systems, I enjoy tackling challenges
					across the full stack.
				</p>
			</div>

			<div class="highlights">
				<h2>Highlights</h2>
				<ul>
					<li>Full-stack developer with 5+ years of experience</li>
					<li>Passionate about WebGL, Three.js, and creative coding</li>
					<li>Open source contributor and community advocate</li>
					<li>Lifelong learner and space enthusiast</li>
				</ul>
			</div>

			<div class="scroll-hint">
				<span class="arrow">&#8595;</span>
				<span>Scroll to explore</span>
			</div>
		</div>
	</section>
{/if}

<style>
	.about-section {
		position: absolute;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 2rem;
	}

	.content-panel {
		max-width: 600px;
		padding: 2.5rem;
		background: rgba(0, 0, 0, 0.75);
		backdrop-filter: blur(20px);
		-webkit-backdrop-filter: blur(20px);
		border-radius: 1rem;
		border: 1px solid rgba(255, 255, 255, 0.1);
		box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
	}

	.section-badge {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		margin-bottom: 1rem;
		font-size: 0.75rem;
		text-transform: uppercase;
		letter-spacing: 0.1em;
		color: rgba(255, 255, 255, 0.6);
	}

	.planet-indicator {
		width: 12px;
		height: 12px;
		border-radius: 50%;
	}

	.planet-indicator.earth {
		background: linear-gradient(135deg, #4fc3f7, #1e88e5);
		box-shadow: 0 0 8px rgba(79, 195, 247, 0.5);
	}

	.section-title {
		margin: 0 0 1.5rem;
		font-size: 2.5rem;
		font-weight: 700;
		color: #fff;
		line-height: 1.2;
	}

	.bio {
		margin-bottom: 1.5rem;
	}

	.bio p {
		margin: 0 0 1rem;
		font-size: 1rem;
		line-height: 1.7;
		color: rgba(255, 255, 255, 0.85);
	}

	.bio .intro {
		font-size: 1.125rem;
		color: #fff;
	}

	.highlights h2 {
		margin: 0 0 0.75rem;
		font-size: 1rem;
		font-weight: 600;
		color: rgba(255, 255, 255, 0.9);
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.highlights ul {
		margin: 0;
		padding: 0 0 0 1.25rem;
		list-style: none;
	}

	.highlights li {
		position: relative;
		margin-bottom: 0.5rem;
		font-size: 0.9rem;
		color: rgba(255, 255, 255, 0.75);
		line-height: 1.5;
	}

	.highlights li::before {
		content: '';
		position: absolute;
		left: -1rem;
		top: 0.6rem;
		width: 4px;
		height: 4px;
		background: #4fc3f7;
		border-radius: 50%;
	}

	.scroll-hint {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		margin-top: 2rem;
		padding-top: 1.5rem;
		border-top: 1px solid rgba(255, 255, 255, 0.1);
		font-size: 0.8rem;
		color: rgba(255, 255, 255, 0.5);
	}

	.scroll-hint .arrow {
		animation: bounce 2s infinite;
	}

	@keyframes bounce {
		0%, 20%, 50%, 80%, 100% {
			transform: translateY(0);
		}
		40% {
			transform: translateY(6px);
		}
		60% {
			transform: translateY(3px);
		}
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.about-section {
			padding: 1rem;
			align-items: flex-start;
			padding-top: 4rem;
		}

		.content-panel {
			padding: 1.5rem;
			max-width: 100%;
		}

		.section-title {
			font-size: 2rem;
		}

		.bio p {
			font-size: 0.9rem;
		}

		.bio .intro {
			font-size: 1rem;
		}
	}
</style>
