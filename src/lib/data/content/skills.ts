/**
 * Skills section content for the portfolio.
 * Displayed when landed on Jupiter in the solar system journey.
 */

//#region Types

export interface Skill {
	readonly name: string;
	readonly icon?: string;
	readonly proficiency?: 'beginner' | 'intermediate' | 'advanced' | 'expert';
}

export interface SkillCategory {
	readonly name: string;
	readonly icon: string;
	readonly description: string;
	readonly skills: readonly Skill[];
}

export interface SkillsContent {
	readonly headline: string;
	readonly description: string;
	readonly categories: readonly SkillCategory[];
}

//#endregion

//#region Content

export const skillsContent: SkillsContent = {
	headline: 'Technical Skills',
	description:
		'A comprehensive toolkit built through years of hands-on development, continuous learning, and real-world problem solving.',

	categories: [
		{
			name: 'Languages',
			icon: 'terminal',
			description: 'Core programming languages I work with daily',
			skills: [
				{ name: 'TypeScript', icon: 'typescript', proficiency: 'expert' },
				{ name: 'JavaScript', icon: 'javascript', proficiency: 'expert' },
				{ name: 'Python', icon: 'python', proficiency: 'advanced' },
				{ name: 'Java', icon: 'java', proficiency: 'advanced' },
				{ name: 'C#', icon: 'csharp', proficiency: 'intermediate' },
				{ name: 'SQL', icon: 'database', proficiency: 'advanced' },
				{ name: 'HTML/CSS', icon: 'html', proficiency: 'expert' }
			]
		},
		{
			name: 'Frontend',
			icon: 'layout',
			description: 'Modern frameworks and libraries for building user interfaces',
			skills: [
				{ name: 'Svelte/SvelteKit', icon: 'svelte', proficiency: 'expert' },
				{ name: 'React', icon: 'react', proficiency: 'advanced' },
				{ name: 'Vue.js', icon: 'vue', proficiency: 'intermediate' },
				{ name: 'Three.js', icon: 'threejs', proficiency: 'advanced' },
				{ name: 'Tailwind CSS', icon: 'tailwind', proficiency: 'expert' },
				{ name: 'GSAP', icon: 'gsap', proficiency: 'advanced' },
				{ name: 'WebGL', icon: 'webgl', proficiency: 'intermediate' }
			]
		},
		{
			name: 'Backend',
			icon: 'server',
			description: 'Server-side technologies and database systems',
			skills: [
				{ name: 'Node.js', icon: 'nodejs', proficiency: 'expert' },
				{ name: 'Express', icon: 'express', proficiency: 'advanced' },
				{ name: 'Django', icon: 'django', proficiency: 'advanced' },
				{ name: 'PostgreSQL', icon: 'postgresql', proficiency: 'advanced' },
				{ name: 'MongoDB', icon: 'mongodb', proficiency: 'intermediate' },
				{ name: 'Redis', icon: 'redis', proficiency: 'intermediate' },
				{ name: 'GraphQL', icon: 'graphql', proficiency: 'intermediate' }
			]
		},
		{
			name: 'Tools & DevOps',
			icon: 'wrench',
			description: 'Development tools, CI/CD, and infrastructure',
			skills: [
				{ name: 'Git', icon: 'git', proficiency: 'expert' },
				{ name: 'Docker', icon: 'docker', proficiency: 'advanced' },
				{ name: 'GitHub Actions', icon: 'github', proficiency: 'advanced' },
				{ name: 'VS Code', icon: 'vscode', proficiency: 'expert' },
				{ name: 'Linux', icon: 'linux', proficiency: 'advanced' },
				{ name: 'Vercel', icon: 'vercel', proficiency: 'advanced' },
				{ name: 'AWS', icon: 'aws', proficiency: 'intermediate' }
			]
		},
		{
			name: 'Design & Creative',
			icon: 'palette',
			description: 'Design tools and creative software',
			skills: [
				{ name: 'Figma', icon: 'figma', proficiency: 'advanced' },
				{ name: 'Adobe Photoshop', icon: 'photoshop', proficiency: 'intermediate' },
				{ name: 'Adobe Illustrator', icon: 'illustrator', proficiency: 'intermediate' },
				{ name: 'Blender', icon: 'blender', proficiency: 'beginner' }
			]
		}
	]
} as const;

//#endregion

//#region Helper Functions

/**
 * Gets all skills flattened into a single array.
 */
export function getAllSkills(): Skill[] {
	const skills: Skill[] = [];
	for (const category of skillsContent.categories) {
		for (const skill of category.skills) {
			skills.push(skill);
		}
	}
	return skills;
}

/**
 * Gets skills filtered by proficiency level.
 */
export function getSkillsByProficiency(
	proficiency: Skill['proficiency']
): Skill[] {
	return getAllSkills().filter((skill) => skill.proficiency === proficiency);
}

/**
 * Gets a specific skill category by name.
 */
export function getCategory(name: string): SkillCategory | undefined {
	for (const category of skillsContent.categories) {
		if (category.name.toLowerCase() === name.toLowerCase()) {
			return category;
		}
	}
	return undefined;
}

/**
 * Gets the total count of skills.
 */
export function getTotalSkillCount(): number {
	return getAllSkills().length;
}

/**
 * Gets expert-level skills for highlighting.
 */
export function getExpertSkills(): Skill[] {
	return getSkillsByProficiency('expert');
}

//#endregion
