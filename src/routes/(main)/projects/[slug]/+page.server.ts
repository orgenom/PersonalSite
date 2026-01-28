/**
 * Project detail page server load function.
 * Loads a specific project by slug for the detail page.
 */
import { error } from '@sveltejs/kit';
import type { PageServerLoad, EntryGenerator } from './$types';
import projectsData from '$lib/data/projects.json';
import type { ProjectListItem } from '$lib/types';

export const load: PageServerLoad = async ({ params }) => {
	const projects = projectsData as ProjectListItem[];
	const projectItem = projects.find((p) => p.project.slug === params.slug);

	if (!projectItem) {
		error(404, {
			message: 'Project not found'
		});
	}

	return {
		project: projectItem.project,
		listItem: projectItem
	};
};

/**
 * Generate entries for prerendering all project pages.
 */
export const entries: EntryGenerator = async () => {
	const projects = projectsData as ProjectListItem[];
	return projects.map((p) => ({ slug: p.project.slug }));
};

export const prerender = true;
