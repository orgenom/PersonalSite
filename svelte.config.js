import adapter from '@sveltejs/adapter-static';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

/** @type {import('@sveltejs/kit').Config} */
const config = {
	// Consult https://svelte.dev/docs/kit/integrations
	// for more information about preprocessors
	preprocess: vitePreprocess(),

	kit: {
		// adapter-static for fully static site generation
		adapter: adapter({
			pages: 'build',
			assets: 'build',
			fallback: undefined,
			precompress: false,
			strict: true
		}),
		// Configure paths for GitHub Pages deployment (optional)
		paths: {
			base: process.argv.includes('dev') ? '' : (process.env.BASE_PATH || '')
		},
		// Handle missing static files during prerendering
		prerender: {
			handleHttpError: ({ path, referrer, message }) => {
				// Ignore missing static assets that aren't critical
				if (path.startsWith('/images/') || path === '/favicon.png' || path === '/resume.pdf') {
					console.warn(`Warning: Missing static file ${path} (referenced from ${referrer})`);
					return;
				}
				throw new Error(message);
			},
			// Handle dynamic routes that weren't crawled (e.g., empty data)
			handleUnseenRoutes: 'ignore'
		}
	}
};

export default config;
