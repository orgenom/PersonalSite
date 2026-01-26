/**
 * Home page server load function.
 * Loads projects and blogs for the landing page.
 */
import type { PageServerLoad } from './$types';
import projectsData from '$lib/data/projects.json';
import blogsData from '$lib/data/blogs.json';
import type { ProjectListItem, BlogListItem } from '$lib/types';

export const load: PageServerLoad = async () => {
	// Sort projects by display order
	const projectListItems = (projectsData as ProjectListItem[]).sort(
		(a, b) => a.displayOrder - b.displayOrder
	);

	// Sort blogs by display order, then by published date (newest first)
	const blogListItems = (blogsData as BlogListItem[]).sort((a, b) => {
		if (a.displayOrder !== b.displayOrder) {
			return a.displayOrder - b.displayOrder;
		}
		return new Date(b.publishedAt).getTime() - new Date(a.publishedAt).getTime();
	});

	return {
		projectListItems,
		blogListItems
	};
};
