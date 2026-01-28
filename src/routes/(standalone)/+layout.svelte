<script lang="ts">
	/**
	 * Standalone layout for 3D/immersive pages.
	 * Provides a clean slate without the main site's styling.
	 */
	interface Props {
		children: import('svelte').Snippet;
	}
	let { children }: Props = $props();
</script>

<svelte:head>
	<meta name="robots" content="noindex" />
</svelte:head>

{@render children()}

<style>
	:global(html, body) {
		margin: 0;
		padding: 0;
		height: 100%;
		width: 100%;
		background: #000;
		color: #fff;
		font-family: system-ui, -apple-system, sans-serif;
	}

	:global(body) {
		overflow-y: auto;
	}
</style>
