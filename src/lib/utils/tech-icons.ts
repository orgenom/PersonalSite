/**
 * Technology icon mapping utility.
 * Maps technology names to their SVG icon filenames.
 */

//#region Icon Mapping
const TECH_ICON_MAP: Record<string, string> = {
	// Programming Languages
	python: 'python',
	javascript: 'javascript',
	typescript: 'typescript',
	java: 'openjdk',
	go: 'go',
	rust: 'rust',
	php: 'php',
	ruby: 'ruby',
	c: 'c',
	'c++': 'cplusplus',
	'c#': 'dotnet',

	// Web Frameworks
	django: 'django',
	flask: 'flask',
	fastapi: 'fastapi',
	react: 'react',
	vue: 'vuedotjs',
	angular: 'angular',
	'next.js': 'nextdotjs',
	nextjs: 'nextdotjs',
	svelte: 'svelte',
	express: 'express',
	'node.js': 'nodedotjs',
	nodejs: 'nodedotjs',

	// Databases
	postgresql: 'postgresql',
	postgres: 'postgresql',
	mysql: 'mysql',
	mongodb: 'mongodb',
	redis: 'redis',
	sqlite: 'sqlite',

	// Cloud & Infrastructure
	aws: 'amazonaws',
	azure: 'microsoftazure',
	gcp: 'googlecloud',
	docker: 'docker',
	kubernetes: 'kubernetes',
	railway: 'railway',
	vercel: 'vercel',
	netlify: 'netlify',
	heroku: 'heroku',

	// Tools & Libraries
	git: 'git',
	github: 'github',
	gitlab: 'gitlab',
	celery: 'celery',
	htmx: 'htmx',
	tailwind: 'tailwindcss',
	bootstrap: 'bootstrap',
	sass: 'sass',
	webpack: 'webpack',
	vite: 'vite',
	discord: 'discord'
};
//#endregion

//#region Helper Functions
/**
 * Convert a technology name to its icon identifier.
 * @param techName - The name of the technology (e.g., "Python", "Django")
 * @returns The icon identifier for use with SVG icons
 */
export function getTechIconName(techName: string): string {
	const normalized = techName.trim().toLowerCase();
	return TECH_ICON_MAP[normalized] || normalized.replace(/\s+/g, '').replace(/\./g, '');
}

/**
 * Get the SVG URL for a technology icon.
 * @param techName - The name of the technology
 * @returns The path to the SVG icon
 */
export function getTechIconUrl(techName: string): string {
	const iconName = getTechIconName(techName);
	return `/svg/${iconName}.svg`;
}

/**
 * Check if a technology has a known icon mapping.
 * @param techName - The name of the technology
 * @returns True if the technology has a mapped icon
 */
export function hasTechIcon(techName: string): boolean {
	const normalized = techName.trim().toLowerCase();
	return normalized in TECH_ICON_MAP;
}
//#endregion
