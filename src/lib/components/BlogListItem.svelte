<script lang="ts">
	/**
	 * BlogListItem component renders a blog card in the list.
	 */
	import type { BlogListItem } from '$lib/types';

	//#region Props
	interface Props {
		item: BlogListItem;
	}
	let { item }: Props = $props();
	//#endregion
</script>

<li class="scroll-strip__item">
	<article class="entity-card">
		<h3 class="entity-card__title">{item.heading}</h3>
		<p class="entity-card__blurb">{item.blurb}</p>
		<button
			type="button"
			class="entity-card__action"
			data-modal-id="blog-{item.blog.slug}"
			aria-controls="blog-{item.blog.slug}"
			aria-expanded="false"
		>
			Read summary
		</button>
	</article>
</li>

<style>
	.entity-card {
		background: linear-gradient(180deg, #232323, #050505);
		border: 3px outset #050505;
		border-radius: 2px;
		padding: 1rem;
		color: #fff;
	}

	.entity-card__title {
		margin: 0 0 0.5rem;
		color: #c50000;
		text-shadow: 2px 2px 0 #310909;
	}

	.entity-card__blurb {
		margin: 0 0 1rem;
		font-size: 0.9rem;
	}

	.entity-card__action {
		background: linear-gradient(130deg, #9d3d3d, #660d0d);
		border: 4px outset #660d0d;
		border-radius: 2px;
		color: #000;
		padding: 0.5rem 1rem;
		cursor: pointer;
		font-family: 'Tomorrow', sans-serif;
		font-weight: 700;
	}

	.entity-card__action:hover {
		transform: translateY(-1px);
		box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
	}
</style>
