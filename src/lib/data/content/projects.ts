/**
 * Projects section content for the portfolio.
 * Displayed when landed on Mars in the solar system journey.
 *
 * This file provides enhanced project data and helpers.
 * The actual project data comes from projects.json, but this provides
 * additional context and sample projects if needed.
 */

//#region Types

export interface ProjectContent {
	readonly slug: string;
	readonly title: string;
	readonly blurb: string;
	readonly description: string;
	readonly thumbnail: string;
	readonly technologies: readonly string[];
	readonly links: {
		readonly demo?: string;
		readonly repo?: string;
		readonly article?: string;
	};
	readonly featured: boolean;
	readonly category: ProjectCategory;
	readonly completedDate?: string;
}

export type ProjectCategory =
	| 'web-app'
	| 'library'
	| 'tool'
	| 'game'
	| 'visualization'
	| 'api'
	| 'mobile'
	| 'other';

export interface ProjectsContent {
	readonly headline: string;
	readonly description: string;
	readonly ctaText: string;
	readonly projects: readonly ProjectContent[];
}

//#endregion

//#region Content

export const projectsContent: ProjectsContent = {
	headline: 'Featured Projects',
	description:
		'A collection of projects that showcase my skills in web development, problem-solving, and creative coding. Each project represents a unique challenge and learning experience.',
	ctaText: 'View All Projects',

	projects: [
		{
			slug: 'solar-system-portfolio',
			title: '3D Solar System Portfolio',
			blurb:
				'An interactive 3D solar system visualization serving as a creative portfolio experience.',
			description:
				'A scrollytelling portfolio website built with SvelteKit and Three.js (Threlte). Navigate through the solar system as you explore different sections of my portfolio, with accurate orbital mechanics and stunning visual effects.',
			thumbnail: '/images/projects/solar-system-thumb.webp',
			technologies: [
				'SvelteKit',
				'TypeScript',
				'Three.js',
				'Threlte',
				'GSAP',
				'WebGL'
			],
			links: {
				demo: 'https://christianmonegro.com',
				repo: 'https://github.com/orgenom/personal-site'
			},
			featured: true,
			category: 'visualization',
			completedDate: '2026-01'
		},
		{
			slug: 'data-visualization-dashboard',
			title: 'Real-Time Analytics Dashboard',
			blurb:
				'A responsive dashboard for visualizing complex datasets with interactive charts.',
			description:
				'Built a comprehensive analytics dashboard featuring real-time data updates, customizable widgets, and export capabilities. Handles large datasets efficiently with virtualized rendering.',
			thumbnail: '/images/projects/dashboard-thumb.webp',
			technologies: ['React', 'D3.js', 'Node.js', 'PostgreSQL', 'WebSocket'],
			links: {
				demo: undefined,
				repo: 'https://github.com/orgenom'
			},
			featured: true,
			category: 'web-app',
			completedDate: '2025-08'
		},
		{
			slug: 'algorithm-visualizer',
			title: 'Algorithm Visualizer',
			blurb:
				'Interactive tool for visualizing sorting and pathfinding algorithms.',
			description:
				'An educational tool that animates various algorithms step-by-step. Supports multiple sorting algorithms, graph traversals, and pathfinding with adjustable speed and custom inputs.',
			thumbnail: '/images/projects/algo-viz-thumb.webp',
			technologies: ['TypeScript', 'Svelte', 'Canvas API', 'CSS Animations'],
			links: {
				demo: undefined,
				repo: 'https://github.com/orgenom'
			},
			featured: true,
			category: 'visualization',
			completedDate: '2025-05'
		},
		{
			slug: 'task-management-api',
			title: 'Task Management REST API',
			blurb: 'A robust RESTful API for task and project management.',
			description:
				'Designed and implemented a scalable REST API with authentication, role-based access control, and real-time notifications. Features comprehensive documentation and test coverage.',
			thumbnail: '/images/projects/api-thumb.webp',
			technologies: ['Node.js', 'Express', 'MongoDB', 'JWT', 'Jest', 'Swagger'],
			links: {
				repo: 'https://github.com/orgenom'
			},
			featured: false,
			category: 'api',
			completedDate: '2025-02'
		},
		{
			slug: 'creative-coding-sketches',
			title: 'Creative Coding Collection',
			blurb: 'A gallery of generative art and creative coding experiments.',
			description:
				'A curated collection of generative art pieces and interactive experiments exploring patterns, fractals, and procedural generation. Built with p5.js and custom shaders.',
			thumbnail: '/images/projects/creative-thumb.webp',
			technologies: ['p5.js', 'GLSL', 'JavaScript', 'Canvas'],
			links: {
				demo: undefined,
				repo: 'https://github.com/orgenom'
			},
			featured: false,
			category: 'visualization',
			completedDate: '2024-11'
		}
	]
} as const;

//#endregion

//#region Helper Functions

/**
 * Gets all featured projects.
 */
export function getFeaturedProjects(): ProjectContent[] {
	return projectsContent.projects.filter((project) => project.featured);
}

/**
 * Gets projects by category.
 */
export function getProjectsByCategory(category: ProjectCategory): ProjectContent[] {
	return projectsContent.projects.filter((project) => project.category === category);
}

/**
 * Gets a project by slug.
 */
export function getProject(slug: string): ProjectContent | undefined {
	for (const project of projectsContent.projects) {
		if (project.slug === slug) {
			return project;
		}
	}
	return undefined;
}

/**
 * Gets all unique technologies across projects.
 */
export function getAllTechnologies(): string[] {
	const techMap: Record<string, boolean> = {};
	for (const project of projectsContent.projects) {
		for (const tech of project.technologies) {
			techMap[tech] = true;
		}
	}
	return Object.keys(techMap).sort();
}

/**
 * Gets projects that use a specific technology.
 */
export function getProjectsByTechnology(tech: string): ProjectContent[] {
	return projectsContent.projects.filter((project) =>
		project.technologies.some(
			(t) => t.toLowerCase() === tech.toLowerCase()
		)
	);
}

/**
 * Gets all unique categories.
 */
export function getAllCategories(): ProjectCategory[] {
	const categoryMap: Record<string, boolean> = {};
	for (const project of projectsContent.projects) {
		categoryMap[project.category] = true;
	}
	return Object.keys(categoryMap) as ProjectCategory[];
}

/**
 * Gets the total project count.
 */
export function getTotalProjectCount(): number {
	return projectsContent.projects.length;
}

//#endregion
