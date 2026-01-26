import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [sveltekit()],
	ssr: {
		// Required for Three.js and Threlte to work with SSR
		noExternal: ['three', 'postprocessing', '@threlte/core', '@threlte/extras']
	}
});
