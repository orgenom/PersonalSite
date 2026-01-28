/**
 * Contact section content for the portfolio.
 * Displayed when landed on Saturn in the solar system journey.
 */

//#region Types

export interface SocialLink {
	readonly platform: string;
	readonly url: string;
	readonly icon: string;
	readonly label: string;
	readonly username?: string;
}

export interface ContactContent {
	readonly headline: string;
	readonly description: string;
	readonly email: string;
	readonly emailLabel: string;
	readonly socialLinks: readonly SocialLink[];
	readonly resumePath: string;
	readonly resumeLabel: string;
	readonly ctaText: string;
	readonly ctaSubtext: string;
	readonly formEnabled: boolean;
	readonly availability: string;
}

//#endregion

//#region Content

export const contactContent: ContactContent = {
	headline: "Let's Connect",
	description:
		"I'm always open to discussing new projects, creative ideas, or opportunities to be part of your vision. Whether you have a question or just want to say hello, feel free to reach out.",

	email: 'christianmonegro1129@gmail.com',
	emailLabel: 'Drop me an email',

	socialLinks: [
		{
			platform: 'LinkedIn',
			url: 'https://www.linkedin.com/in/christianmonegro/',
			icon: 'linkedin',
			label: 'Connect on LinkedIn',
			username: 'christianmonegro'
		},
		{
			platform: 'GitHub',
			url: 'https://github.com/orgenom',
			icon: 'github',
			label: 'View my code',
			username: 'orgenom'
		},
		{
			platform: 'Twitter',
			url: 'https://twitter.com/',
			icon: 'twitter',
			label: 'Follow on Twitter',
			username: undefined // Add username when available
		}
	],

	resumePath: '/resume.pdf',
	resumeLabel: 'Download Resume',

	ctaText: "Ready to Build Something Amazing?",
	ctaSubtext:
		"Let's collaborate on your next project. I'm currently available for freelance work and full-time opportunities.",

	formEnabled: false, // Set to true when form backend is configured
	availability: 'Available for new opportunities'
} as const;

//#endregion

//#region Helper Functions

/**
 * Gets the mailto link for the email.
 */
export function getMailtoLink(): string {
	return `mailto:${contactContent.email}`;
}

/**
 * Gets social links that have valid usernames configured.
 */
export function getActiveSocialLinks(): SocialLink[] {
	return contactContent.socialLinks.filter(
		(link) => link.username !== undefined || link.url !== 'https://twitter.com/'
	);
}

/**
 * Gets a specific social link by platform name.
 */
export function getSocialLink(platform: string): SocialLink | undefined {
	for (const link of contactContent.socialLinks) {
		if (link.platform.toLowerCase() === platform.toLowerCase()) {
			return link;
		}
	}
	return undefined;
}

/**
 * Checks if contact form is enabled.
 */
export function isFormEnabled(): boolean {
	return contactContent.formEnabled;
}

/**
 * Gets the primary contact method (email).
 */
export function getPrimaryContact(): { type: 'email'; value: string } {
	return {
		type: 'email',
		value: contactContent.email
	};
}

//#endregion
