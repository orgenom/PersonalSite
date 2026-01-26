<script lang="ts">
	/**
	 * TechIcon component renders an SVG icon for a technology.
	 */
	import { getTechIconUrl } from '$lib/utils/tech-icons';

	//#region Props
	interface Props {
		tech: string;
		cssClass?: string;
		size?: number;
	}
	let { tech, cssClass = '', size = 20 }: Props = $props();
	//#endregion

	//#region Derived
	const iconUrl = $derived(getTechIconUrl(tech));
	//#endregion
</script>

<img
	src={iconUrl}
	alt="{tech} icon"
	class="tech-icon {cssClass}"
	width={size}
	height={size}
	loading="lazy"
/>

<style>
	.tech-icon {
		display: inline-block;
		vertical-align: middle;
	}
</style>
