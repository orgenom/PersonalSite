<script lang="ts">
	/**
	 * Root layout component - equivalent to base.html
	 * Provides the overall site structure with header, footer, and night sky effect.
	 */
	import '$lib/styles/base.css';
	import NightSky from '$lib/components/NightSky.svelte';
	import siteConfig from '$lib/data/site-config.json';

	//#region Props
	interface Props {
		children: import('svelte').Snippet;
	}
	let { children }: Props = $props();
	//#endregion

	//#region Derived
	const currentYear = new Date().getFullYear();
	//#endregion
</script>

<svelte:head>
	<title>{siteConfig.siteName}</title>
</svelte:head>

<!-- Night Sky Background -->
<NightSky />

<!-- Header -->
<header class="hero red-palette-card">
	<div class="base_container hero-content">
		<nav class="hero-links" aria-label="Profile links">
			<a class="hero-link" href={siteConfig.socialLinks.github} target="_blank" rel="noopener">
				<img alt="GitHub" class="github-icon" src="/svg/github.svg" />
			</a>
			<a class="hero-link" href={siteConfig.socialLinks.linkedin} target="_blank" rel="noopener">
				<img alt="LinkedIn" class="linkedin-icon" src="/svg/linkedin.svg" />
			</a>
			<a class="hero-link" href={siteConfig.socialLinks.email} target="_blank" rel="noopener">
				<img alt="Email" class="email-icon" src="/svg/email.svg" />
			</a>
			<a class="hero-link" href="/resume.pdf">
				<img alt="Resume PDF" class="pdf-icon" src="/svg/document.svg" />
				<span class="visually-hidden">Download resume PDF</span>
			</a>
		</nav>
	</div>
</header>

<!-- Main Content -->
<main class="page-main">
	{@render children()}
</main>

<!-- Footer -->
<footer>
	<p>&copy; {currentYear} {siteConfig.siteName}.</p>
	<p>Powered by SvelteKit.</p>
</footer>
