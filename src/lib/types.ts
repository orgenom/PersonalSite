/**
 * Type definitions for the static site data models.
 * These mirror the Django models but are optimized for static JSON consumption.
 */

//#region Project Types
export interface DescriptionSection {
	title: string;
	body: string;
}

export interface Project {
	slug: string;
	title: string;
	description: DescriptionSection[];
	repoUrl: string;
	liveUrl: string;
	techStack: string[];
	createdAt: string;
	updatedAt: string;
}

export interface ProjectListItem {
	heading: string;
	blurb: string;
	thumbnail: string;
	publishedAt: string;
	displayOrder: number;
	project: Project;
}
//#endregion

//#region Blog Types
export interface Blog {
	slug: string;
	title: string;
	description: DescriptionSection[];
	externalUrl: string;
	createdAt: string;
	updatedAt: string;
}

export interface BlogListItem {
	heading: string;
	blurb: string;
	publishedAt: string;
	displayOrder: number;
	blog: Blog;
}
//#endregion

//#region Site Config Types
export interface SiteConfig {
	siteName: string;
	authorName: string;
	authorGreeting: string;
	authorImage: string;
	socialLinks: {
		github: string;
		linkedin: string;
		email: string;
	};
}
//#endregion
