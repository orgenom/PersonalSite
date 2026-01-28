<script lang="ts">
	/**
	 * Home page component - equivalent to home.html
	 * Displays the about section, projects list, and blog posts.
	 */
	import ProjectListItem from '$lib/components/ProjectListItem.svelte';
	import BlogListItem from '$lib/components/BlogListItem.svelte';
	import siteConfig from '$lib/data/site-config.json';

	//#region Props
	interface Props {
		data: import('./$types').PageData;
	}
	let { data }: Props = $props();
	//#endregion
</script>

<svelte:head>
	<title>{siteConfig.siteName}</title>
</svelte:head>

<!-- About Section -->
<section class="about">
	<img
		class="about__image"
		src={siteConfig.authorImage}
		alt="Profile picture of {siteConfig.authorName} with his father at graduation."
	/>

	<div class="about__textcontainer">
		<h2 class="about__name red-palette-card tomorrow-extrabold">{siteConfig.authorName}</h2>
		<p class="about__greeting tomorrow-medium red-palette-card">
			{siteConfig.authorGreeting}
		</p>
	</div>
</section>

<!-- Projects Section -->
<section class="projects">
	<h2 class="tomorrow-extrabold red-palette-card">Projects</h2>

	<nav class="project__list__container red-palette-card">
		{#if data.projectListItems.length > 0}
			<ul class="project__list" role="list">
				{#each data.projectListItems as item (item.project.slug)}
					<ProjectListItem {item} />
				{/each}
			</ul>
		{:else}
			<p>Stay tuned for upcoming project highlights.</p>
		{/if}
	</nav>
</section>

<!-- Blog Section -->
<section class="blogs">
	<h2>Blog posts</h2>
	{#if data.blogListItems.length > 0}
		<ul class="project__list" role="list">
			{#each data.blogListItems as item (item.blog.slug)}
				<BlogListItem {item} />
			{/each}
		</ul>
	{:else}
		<p>No blog posts published yet.</p>
	{/if}
</section>
