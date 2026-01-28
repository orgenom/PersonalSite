<script lang="ts">
	/**
	 * Project detail page component.
	 * Displays detailed information about a specific project.
	 */
	import TechIcon from '$lib/components/TechIcon.svelte';

	//#region Props
	interface Props {
		data: import('./$types').PageData;
	}
	let { data }: Props = $props();
	//#endregion

	//#region Derived
	const project = $derived(data.project);
	//#endregion
</script>

<svelte:head>
	<title>{project.title}</title>
</svelte:head>

<article class="project-detail">
	<header class="project-detail__header red-palette-card">
		<h1 class="tomorrow-extrabold">{project.title}</h1>

		<div class="project-detail__meta">
			{#if project.techStack.length > 0}
				<div class="project-detail__tech">
					{#each project.techStack as tech}
						<TechIcon {tech} size={24} />
					{/each}
				</div>
			{/if}

			<div class="project-detail__links">
				{#if project.repoUrl}
					<a href={project.repoUrl} target="_blank" rel="noopener" class="project-detail__link">
						<img src="/svg/github.svg" alt="" width="20" height="20" />
						Repository
					</a>
				{/if}
				{#if project.liveUrl}
					<a href={project.liveUrl} target="_blank" rel="noopener" class="project-detail__link">
						<img src="/svg/link.svg" alt="" width="20" height="20" />
						Live Demo
					</a>
				{/if}
			</div>
		</div>
	</header>

	<div class="project-detail__content black-palette-card">
		{#each project.description as section}
			<section class="project-detail__section">
				{#if section.title}
					<h2 class="tomorrow-bold">{section.title}</h2>
				{/if}
				<p class="tomorrow-regular">{section.body}</p>
			</section>
		{/each}
	</div>

	<footer class="project-detail__footer">
		<a href="/" class="project-detail__back red-palette-card tomorrow-bold">← Back to Home</a>
	</footer>
</article>

<style>
	.project-detail {
		max-width: 800px;
		margin: 0 auto;
		padding: 2rem;
	}

	.project-detail__header {
		padding: 1.5rem;
		margin-bottom: 2rem;
	}

	.project-detail__header h1 {
		margin: 0 0 1rem;
		color: #000;
		text-shadow: 1px 1px 0 #310909;
	}

	.project-detail__meta {
		display: flex;
		flex-wrap: wrap;
		gap: 1rem;
		align-items: center;
		justify-content: space-between;
	}

	.project-detail__tech {
		display: flex;
		gap: 0.5rem;
		flex-wrap: wrap;
	}

	.project-detail__links {
		display: flex;
		gap: 1rem;
	}

	.project-detail__link {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		color: #000;
		text-decoration: none;
		font-family: 'Tomorrow', sans-serif;
		font-weight: 600;
		padding: 0.5rem 1rem;
		background: rgba(255, 255, 255, 0.2);
		border-radius: 4px;
		transition: background 0.2s ease;
	}

	.project-detail__link:hover {
		background: rgba(255, 255, 255, 0.3);
	}

	.project-detail__content {
		padding: 2rem;
	}

	.project-detail__section {
		margin-bottom: 1.5rem;
	}

	.project-detail__section:last-child {
		margin-bottom: 0;
	}

	.project-detail__section h2 {
		color: #c50000;
		text-shadow: 2px 2px 0 #310909;
		margin: 0 0 0.5rem;
	}

	.project-detail__section p {
		margin: 0;
		line-height: 1.6;
		text-shadow: 1px 1px 0 #660d0d;
	}

	.project-detail__footer {
		margin-top: 2rem;
		text-align: center;
	}

	.project-detail__back {
		display: inline-block;
		padding: 0.75rem 1.5rem;
		color: #000;
		text-decoration: none;
		border-radius: 4px;
		transition: transform 0.15s ease;
	}

	.project-detail__back:hover {
		transform: translateY(-2px);
	}
</style>
