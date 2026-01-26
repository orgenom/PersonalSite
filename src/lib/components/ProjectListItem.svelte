<script lang="ts">
	/**
	 * ProjectListItem component renders a project card in the list.
	 */
	import type { ProjectListItem } from '$lib/types';
	import TechIcon from './TechIcon.svelte';

	//#region Props
	interface Props {
		item: ProjectListItem;
	}
	let { item }: Props = $props();
	//#endregion

	//#region Derived
	const projectUrl = $derived(`/projects/${item.project.slug}`);
	const thumbnailUrl = $derived(item.thumbnail ? item.thumbnail : null);
	//#endregion
</script>

<li class="project__list__item">
	<article class="project__card black-palette-card">
		<a
			class="project__card__image red-palette-card"
			href={projectUrl}
			aria-label="View details for {item.heading}"
		>
			{#if thumbnailUrl}
				<img src={thumbnailUrl} alt="Thumbnail image for {item.heading}" />
			{/if}
		</a>

		<div class="project__card__content">
			<div class="project__card__header">
				<h3 class="tomorrow-extrabold">{item.heading}</h3>
				<p class="project__card__date tomorrow-regular">{item.publishedAt}</p>
				<div class="project__card__icons">
					{#each item.project.techStack as tech}
						<TechIcon {tech} cssClass="project__card__icon" />
					{/each}
				</div>
			</div>
			<p class="tomorrow-regular">{item.blurb}</p>
		</div>
		<a class="project__card__button red-palette-card tomorrow-bold" href={projectUrl} role="button">
			See More
		</a>
	</article>
</li>
