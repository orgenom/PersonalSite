/**
 * Content module exports.
 * Centralizes all portfolio content for easy importing.
 */

// About section (Earth)
export { aboutContent, getFormattedBio, getShortBio } from './about';
export type { AboutContent, Highlight } from './about';

// Projects section (Mars)
export {
	projectsContent,
	getFeaturedProjects,
	getProjectsByCategory,
	getProject,
	getAllTechnologies,
	getProjectsByTechnology,
	getAllCategories,
	getTotalProjectCount
} from './projects';
export type { ProjectContent, ProjectCategory, ProjectsContent } from './projects';

// Skills section (Jupiter)
export {
	skillsContent,
	getAllSkills,
	getSkillsByProficiency,
	getCategory,
	getTotalSkillCount,
	getExpertSkills
} from './skills';
export type { Skill, SkillCategory, SkillsContent } from './skills';

// Contact section (Saturn)
export {
	contactContent,
	getMailtoLink,
	getActiveSocialLinks,
	getSocialLink,
	isFormEnabled,
	getPrimaryContact
} from './contact';
export type { SocialLink, ContactContent } from './contact';
