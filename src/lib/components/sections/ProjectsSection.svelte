<script lang="ts">
	/**
	 * Projects Section - Displayed when landed on Mars.
	 * Showcases portfolio projects with links and descriptions.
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

	//#region Placeholder Projects
	// Placeholder data - will be replaced with real content in Phase 13
	const projects = [
		{
			id: '1',
			title: 'Solar System Explorer',
			description: 'An interactive 3D visualization of our solar system built with Three.js and Svelte.',
			tags: ['Three.js', 'Svelte', 'WebGL'],
			url: '#'
		},
		{
			id: '2',
			title: 'Data Dashboard',
			description: 'Real-time analytics dashboard with beautiful charts and responsive design.',
			tags: ['React', 'D3.js', 'Node.js'],
			url: '#'
		},
		{
			id: '3',
			title: 'E-commerce Platform',
			description: 'Full-featured online store with inventory management and payment processing.',
			tags: ['SvelteKit', 'Stripe', 'PostgreSQL'],
			url: '#'
		}
	];
	//#endregion
</script>

{#if visible}
	<section
		class="projects-section"
		transition:fade={{ duration: 400, easing: cubicOut }}
		aria-label="Projects"
	>
		<div class="content-panel" transition:fly={{ y: 30, duration: 500, delay: 100, easing: cubicOut }}>
			<div class="section-badge">
				<span class="planet-indicator mars"></span>
				<span class="location">Mars</span>
			</div>

			<h1 class="section-title">Projects</h1>

			<p class="section-intro">
				A collection of work I'm proud of. Each project represents a unique challenge
				and learning experience.
			</p>

			<div class="projects-grid">
				{#each projects as project, i}
					<article
						class="project-card"
						transition:fly={{ y: 20, duration: 400, delay: 150 + i * 100, easing: cubicOut }}
					>
						<h2 class="project-title">{project.title}</h2>
						<p class="project-description">{project.description}</p>

						<div class="project-tags">
							{#each project.tags as tag}
								<span class="tag">{tag}</span>
							{/each}
						</div>

						<a href={project.url} class="project-link">
							View Project
							<span class="arrow">&rarr;</span>
						</a>
					</article>
				{/each}
			</div>
		</div>
	</section>
{/if}

<style>
	.projects-section {
		position: absolute;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 2rem;
	}

	.content-panel {
		max-width: 800px;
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

	.planet-indicator.mars {
		background: linear-gradient(135deg, #ff6b35, #c1440e);
		box-shadow: 0 0 8px rgba(255, 107, 53, 0.5);
	}

	.section-title {
		margin: 0 0 1rem;
		font-size: 2.5rem;
		font-weight: 700;
		color: #fff;
		line-height: 1.2;
	}

	.section-intro {
		margin: 0 0 2rem;
		font-size: 1rem;
		line-height: 1.6;
		color: rgba(255, 255, 255, 0.75);
	}

	.projects-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
		gap: 1.25rem;
	}

	.project-card {
		padding: 1.25rem;
		background: rgba(255, 255, 255, 0.05);
		border-radius: 0.75rem;
		border: 1px solid rgba(255, 255, 255, 0.08);
		transition: all 0.3s ease;
	}

	.project-card:hover {
		background: rgba(255, 255, 255, 0.08);
		border-color: rgba(255, 107, 53, 0.3);
		transform: translateY(-2px);
	}

	.project-title {
		margin: 0 0 0.5rem;
		font-size: 1.125rem;
		font-weight: 600;
		color: #fff;
	}

	.project-description {
		margin: 0 0 1rem;
		font-size: 0.85rem;
		line-height: 1.5;
		color: rgba(255, 255, 255, 0.7);
	}

	.project-tags {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
		margin-bottom: 1rem;
	}

	.tag {
		padding: 0.2rem 0.5rem;
		font-size: 0.7rem;
		background: rgba(255, 107, 53, 0.2);
		color: #ff8c5a;
		border-radius: 0.25rem;
	}

	.project-link {
		display: inline-flex;
		align-items: center;
		gap: 0.25rem;
		font-size: 0.85rem;
		font-weight: 500;
		color: #ff6b35;
		text-decoration: none;
		transition: gap 0.2s ease;
	}

	.project-link:hover {
		gap: 0.5rem;
	}

	.project-link .arrow {
		transition: transform 0.2s ease;
	}

	.project-link:hover .arrow {
		transform: translateX(2px);
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.projects-section {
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

		.projects-grid {
			grid-template-columns: 1fr;
		}
	}
</style>
