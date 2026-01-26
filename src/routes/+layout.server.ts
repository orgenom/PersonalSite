/**
 * Root layout server load function.
 * Loads site configuration that's available to all pages.
 */
import type { LayoutServerLoad } from './$types';
import siteConfig from '$lib/data/site-config.json';
import type { SiteConfig } from '$lib/types';

export const load: LayoutServerLoad = async () => {
	return {
		siteConfig: siteConfig as SiteConfig
	};
};

// Enable prerendering for the entire site
export const prerender = true;
