<script lang="ts">
	/**
	 * Minimal root layout - just renders children.
	 * Route-specific layouts handle their own styling.
	 */
	interface Props {
		children: import('svelte').Snippet;
	}
	let { children }: Props = $props();
</script>

{@render children()}
