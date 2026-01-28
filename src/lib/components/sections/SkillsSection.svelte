<script lang="ts">
	/**
	 * Skills Section - Displayed when landed on Jupiter.
	 * Showcases technical skills organized by category.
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

	//#region Placeholder Skills
	// Placeholder data - will be replaced with real content in Phase 13
	const skillCategories = [
		{
			name: 'Frontend',
			skills: ['Svelte/SvelteKit', 'React', 'TypeScript', 'Three.js', 'CSS/Tailwind']
		},
		{
			name: 'Backend',
			skills: ['Node.js', 'Python', 'PostgreSQL', 'Redis', 'GraphQL']
		},
		{
			name: 'DevOps',
			skills: ['Docker', 'AWS', 'CI/CD', 'Linux', 'Monitoring']
		},
		{
			name: 'Creative',
			skills: ['WebGL', 'GLSL Shaders', 'Animation', 'UI/UX Design', 'Figma']
		}
	];
	//#endregion
</script>

{#if visible}
	<section
		class="skills-section"
		transition:fade={{ duration: 400, easing: cubicOut }}
		aria-label="Skills"
	>
		<div class="content-panel" transition:fly={{ y: 30, duration: 500, delay: 100, easing: cubicOut }}>
			<div class="section-badge">
				<span class="planet-indicator jupiter"></span>
				<span class="location">Jupiter</span>
			</div>

			<h1 class="section-title">Skills</h1>

			<p class="section-intro">
				Technologies and tools I work with daily. Always learning and expanding
				my toolkit.
			</p>

			<div class="skills-grid">
				{#each skillCategories as category, i}
					<div
						class="skill-category"
						transition:fly={{ y: 20, duration: 400, delay: 150 + i * 100, easing: cubicOut }}
					>
						<h2 class="category-title">{category.name}</h2>
						<ul class="skill-list">
							{#each category.skills as skill}
								<li class="skill-item">{skill}</li>
							{/each}
						</ul>
					</div>
				{/each}
			</div>

			<div class="extras">
				<h2 class="extras-title">Also experienced with</h2>
				<p class="extras-list">
					Git, REST APIs, WebSockets, OAuth, Testing, Accessibility, Performance
					Optimization, Responsive Design, SEO
				</p>
			</div>
		</div>
	</section>
{/if}

<style>
	.skills-section {
		position: absolute;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 2rem;
	}

	.content-panel {
		max-width: 750px;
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

	.planet-indicator.jupiter {
		background: linear-gradient(135deg, #d4a373, #a67b5b, #c4956a);
		box-shadow: 0 0 8px rgba(212, 163, 115, 0.5);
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

	.skills-grid {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 1.5rem;
		margin-bottom: 2rem;
	}

	.skill-category {
		padding: 1.25rem;
		background: rgba(255, 255, 255, 0.05);
		border-radius: 0.75rem;
		border: 1px solid rgba(255, 255, 255, 0.08);
	}

	.category-title {
		margin: 0 0 0.75rem;
		font-size: 0.9rem;
		font-weight: 600;
		color: #d4a373;
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.skill-list {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	.skill-item {
		position: relative;
		padding: 0.35rem 0 0.35rem 1rem;
		font-size: 0.9rem;
		color: rgba(255, 255, 255, 0.85);
	}

	.skill-item::before {
		content: '';
		position: absolute;
		left: 0;
		top: 50%;
		transform: translateY(-50%);
		width: 4px;
		height: 4px;
		background: #d4a373;
		border-radius: 50%;
	}

	.extras {
		padding-top: 1.5rem;
		border-top: 1px solid rgba(255, 255, 255, 0.1);
	}

	.extras-title {
		margin: 0 0 0.5rem;
		font-size: 0.8rem;
		font-weight: 600;
		color: rgba(255, 255, 255, 0.6);
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.extras-list {
		margin: 0;
		font-size: 0.85rem;
		line-height: 1.6;
		color: rgba(255, 255, 255, 0.6);
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.skills-section {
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

		.skills-grid {
			grid-template-columns: 1fr;
		}
	}
</style>
