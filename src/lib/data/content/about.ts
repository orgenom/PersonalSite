/**
 * About section content for the portfolio.
 * Displayed when landed on Earth in the solar system journey.
 */

//#region Types

export interface AboutContent {
	readonly headline: string;
	readonly tagline: string;
	readonly bio: readonly string[];
	readonly highlights: readonly Highlight[];
	readonly profileImage: string;
	readonly resumePath: string;
}

export interface Highlight {
	readonly icon: string;
	readonly text: string;
}

//#endregion

//#region Content

export const aboutContent: AboutContent = {
	headline: 'Christian Monegro',
	tagline: 'Software Engineer & Problem Solver',

	bio: [
		"I'm a computer scientist with a deep passion for tackling complex problems and crafting elegant solutions. Whether it's architecting scalable systems, building interactive web experiences, or diving into data-driven challenges, I thrive on turning ideas into reality through code.",

		"My journey in technology has taken me through full-stack development, creative coding, and systems design. I believe that the best software emerges from a blend of technical rigor and creative thinking, and I bring both to every project I work on.",

		"When I'm not coding, you'll find me exploring new technologies, contributing to open source projects, or experimenting with graphic design. I'm always eager to learn something new and take on challenges that push the boundaries of what's possible."
	],

	highlights: [
		{
			icon: 'code',
			text: 'Full-stack development expertise across modern web technologies'
		},
		{
			icon: 'puzzle',
			text: 'Proven track record of solving complex algorithmic challenges'
		},
		{
			icon: 'palette',
			text: 'Strong eye for design and user experience'
		},
		{
			icon: 'rocket',
			text: 'Passionate about building interactive and immersive experiences'
		},
		{
			icon: 'graduation',
			text: 'Computer Science background with continuous learning mindset'
		}
	],

	profileImage: '/images/meanddad_crop.jpg',
	resumePath: '/resume.pdf'
} as const;

//#endregion

//#region Helper Functions

/**
 * Gets the formatted bio as a single string with paragraph breaks.
 */
export function getFormattedBio(): string {
	return aboutContent.bio.join('\n\n');
}

/**
 * Gets a short version of the bio (first paragraph only).
 */
export function getShortBio(): string {
	return aboutContent.bio[0];
}

//#endregion
