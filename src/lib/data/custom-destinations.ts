/**
 * Custom destinations for the solar system visualization.
 *
 * Allows creating fictional celestial bodies for blogs, projects,
 * social links, and other custom content in the 3D space.
 */

import type {
	CustomDestination,
	DestinationType,
	PositionMode,
	Position3D
} from '$lib/types/solar-system';
import { getPlanetPosition, scaleDistance } from '$lib/utils/orbital-mechanics';

//#region Example Custom Destinations

/**
 * Blog station orbiting Earth.
 * A space station for engineering blog content.
 */
const BLOG_STATION: CustomDestination = {
	id: 'blog-station',
	name: 'Engineering Blog',
	type: 'station',
	radius: 0.5,
	color: '#4A90D9',
	position: {
		mode: 'orbits',
		parent: 'earth',
		orbitalRadius: 500000 // km, beyond Luna
	},
	content: {
		type: 'blog',
		title: 'Engineering Blog',
		description:
			'Deep dives into software architecture, web development, and thought exercises on complex problems.',
		route: '/blog'
	}
};

/**
 * LinkedIn portal for professional networking.
 */
const LINKEDIN_PORTAL: CustomDestination = {
	id: 'linkedin-portal',
	name: 'Professional Network',
	type: 'portal',
	radius: 1.2,
	color: '#0A66C2',
	emissive: true,
	position: {
		mode: 'fixed',
		coords: [80, 15, -40]
	},
	content: {
		type: 'link',
		title: 'LinkedIn',
		description: 'Connect with me professionally and explore my career journey',
		url: 'https://www.linkedin.com/in/christianmonegro/'
	}
};

/**
 * GitHub portal for code repositories.
 */
const GITHUB_PORTAL: CustomDestination = {
	id: 'github-portal',
	name: 'Code Repository',
	type: 'portal',
	radius: 1.2,
	color: '#8B5CF6',
	emissive: true,
	position: {
		mode: 'fixed',
		coords: [90, -10, 30]
	},
	content: {
		type: 'link',
		title: 'GitHub',
		description: 'Explore my open source projects and contributions',
		url: 'https://github.com/orgenom'
	}
};

/**
 * Project asteroid in the asteroid belt.
 * Represents the 3D Solar System Portfolio project.
 */
const PROJECT_ASTEROID: CustomDestination = {
	id: 'featured-project',
	name: 'Solar System Portfolio',
	type: 'asteroid',
	radius: 0.4,
	color: '#8B4513',
	position: {
		mode: 'orbital',
		semiMajorAxis: 2.5, // AU, in asteroid belt
		eccentricity: 0.1,
		inclination: 5
	},
	content: {
		type: 'project',
		title: '3D Solar System Portfolio',
		description:
			'The very site you are exploring right now! An interactive scrollytelling experience built with SvelteKit and Three.js.',
		url: 'https://github.com/orgenom/personal-site'
	}
};

/**
 * Resume/CV download station.
 * Positioned near Saturn (Contact section) for easy access.
 */
const RESUME_STATION: CustomDestination = {
	id: 'resume-station',
	name: 'Resume Station',
	type: 'station',
	radius: 0.6,
	color: '#10B981',
	position: {
		mode: 'orbits',
		parent: 'saturn',
		orbitalRadius: 300000 // km
	},
	content: {
		type: 'link',
		title: 'Download Resume',
		description:
			'Get a copy of my professional resume with detailed work history and qualifications',
		url: '/resume.pdf'
	}
};

/**
 * Email portal for direct contact.
 * A glowing portal near the Contact section.
 */
const EMAIL_PORTAL: CustomDestination = {
	id: 'email-portal',
	name: 'Direct Contact',
	type: 'portal',
	radius: 1.0,
	color: '#F59E0B',
	emissive: true,
	position: {
		mode: 'fixed',
		coords: [100, 5, 60]
	},
	content: {
		type: 'link',
		title: 'Send Email',
		description: 'Reach out directly via email for inquiries and opportunities',
		url: 'mailto:christianmonegro1129@gmail.com'
	}
};

//#endregion

//#region All Custom Destinations

/**
 * Collection of all custom destinations.
 * Add or remove destinations here to customize the experience.
 */
export const CUSTOM_DESTINATIONS: CustomDestination[] = [
	BLOG_STATION,
	LINKEDIN_PORTAL,
	GITHUB_PORTAL,
	PROJECT_ASTEROID,
	RESUME_STATION,
	EMAIL_PORTAL
];

/**
 * Custom destinations indexed by ID.
 */
export const DESTINATIONS_BY_ID: Record<string, CustomDestination> = Object.fromEntries(
	CUSTOM_DESTINATIONS.map((dest) => [dest.id, dest])
);

/**
 * Custom destinations grouped by type.
 */
export const DESTINATIONS_BY_TYPE: Record<DestinationType, CustomDestination[]> =
	CUSTOM_DESTINATIONS.reduce(
		(acc, dest) => {
			if (!acc[dest.type]) {
				acc[dest.type] = [];
			}
			acc[dest.type].push(dest);
			return acc;
		},
		{} as Record<DestinationType, CustomDestination[]>
	);

//#endregion

//#region Helper Functions

/**
 * Gets a custom destination by ID.
 *
 * @param id - Destination identifier
 * @returns Destination data or undefined
 */
export function getDestination(id: string): CustomDestination | undefined {
	return DESTINATIONS_BY_ID[id];
}

/**
 * Gets all destinations of a specific type.
 *
 * @param type - Destination type
 * @returns Array of destinations
 */
export function getDestinationsByType(type: DestinationType): CustomDestination[] {
	return DESTINATIONS_BY_TYPE[type] ?? [];
}

/**
 * Gets all portal destinations.
 */
export function getPortals(): CustomDestination[] {
	return getDestinationsByType('portal');
}

/**
 * Gets all station destinations.
 */
export function getStations(): CustomDestination[] {
	return getDestinationsByType('station');
}

/**
 * Gets all asteroid destinations.
 */
export function getAsteroids(): CustomDestination[] {
	return getDestinationsByType('asteroid');
}

//#endregion

//#region Position Calculation

/**
 * Calculates the world position for a custom destination.
 *
 * @param destination - Custom destination to position
 * @param simulationTime - Simulation time in milliseconds
 * @param julianDate - Optional Julian Date for orbital positions
 * @returns Scaled 3D position for rendering
 */
export function calculateDestinationPosition(
	destination: CustomDestination,
	simulationTime: number,
	julianDate?: number
): Position3D {
	const position = destination.position;

	switch (position.mode) {
		case 'fixed':
			// Fixed position in scene coordinates
			return {
				x: position.coords[0],
				y: position.coords[1],
				z: position.coords[2]
			};

		case 'orbital': {
			// Object orbiting the Sun
			const days = simulationTime / (1000 * 60 * 60 * 24);
			const period = Math.sqrt(Math.pow(position.semiMajorAxis, 3)) * 365.25; // Kepler's 3rd law
			const angle = ((days / period) * 2 * Math.PI) % (2 * Math.PI);

			const e = position.eccentricity ?? 0;
			const i = (position.inclination ?? 0) * (Math.PI / 180);

			// Calculate position (simplified elliptical orbit)
			const r = (position.semiMajorAxis * (1 - e * e)) / (1 + e * Math.cos(angle));

			const x = r * Math.cos(angle);
			const y = r * Math.sin(angle) * Math.sin(i);
			const z = r * Math.sin(angle) * Math.cos(i);

			return {
				x: scaleDistance(x),
				y: scaleDistance(y),
				z: scaleDistance(z)
			};
		}

		case 'orbits': {
			// Object orbiting a parent body
			const parentPos = getPlanetPosition(position.parent, julianDate);

			// Calculate orbital position around parent
			const days = simulationTime / (1000 * 60 * 60 * 24);
			// Estimate orbital period based on radius (simplified)
			const period = Math.sqrt(position.orbitalRadius / 10000) * 0.1; // Rough approximation
			const angle = ((days / period) * 2 * Math.PI) % (2 * Math.PI);

			// Scale the orbital radius
			const scaledRadius = position.orbitalRadius * 0.00002;

			return {
				x: parentPos.x + Math.cos(angle) * scaledRadius,
				y: parentPos.y,
				z: parentPos.z + Math.sin(angle) * scaledRadius
			};
		}

		default:
			return { x: 0, y: 0, z: 0 };
	}
}

/**
 * Gets all destination positions at a given time.
 *
 * @param simulationTime - Simulation time in milliseconds
 * @param julianDate - Optional Julian Date
 * @returns Record of destination IDs to positions
 */
export function getAllDestinationPositions(
	simulationTime: number,
	julianDate?: number
): Record<string, Position3D> {
	const positions: Record<string, Position3D> = {};

	for (const destination of CUSTOM_DESTINATIONS) {
		positions[destination.id] = calculateDestinationPosition(
			destination,
			simulationTime,
			julianDate
		);
	}

	return positions;
}

//#endregion

//#region Destination Filtering

/**
 * Gets destinations visible at a given scroll progress.
 * Some destinations may only be visible during certain journey phases.
 *
 * @param scrollProgress - Current scroll progress (0-1)
 * @returns Array of visible destinations
 */
export function getVisibleDestinations(scrollProgress: number): CustomDestination[] {
	return CUSTOM_DESTINATIONS.filter((dest) => {
		// If destination has journey stop integration, check visibility
		if (dest.journeyStop) {
			return (
				scrollProgress >= dest.journeyStop.scrollStart &&
				scrollProgress <= dest.journeyStop.scrollEnd
			);
		}

		// Otherwise, always visible
		return true;
	});
}

/**
 * Gets destinations associated with a specific planet.
 *
 * @param planetId - Planet identifier
 * @returns Array of destinations orbiting or near the planet
 */
export function getDestinationsForPlanet(planetId: string): CustomDestination[] {
	return CUSTOM_DESTINATIONS.filter((dest) => {
		if (dest.position.mode === 'orbits') {
			return dest.position.parent === planetId;
		}
		return false;
	});
}

//#endregion

//#region Destination Creation Helpers

/**
 * Creates a new portal destination.
 *
 * @param id - Unique identifier
 * @param name - Display name
 * @param url - External URL
 * @param position - Fixed position coordinates
 * @param color - Portal color
 * @returns New portal destination
 */
export function createPortal(
	id: string,
	name: string,
	url: string,
	position: [number, number, number],
	color: string = '#8B5CF6'
): CustomDestination {
	return {
		id,
		name,
		type: 'portal',
		radius: 1.2,
		color,
		emissive: true,
		position: {
			mode: 'fixed',
			coords: position
		},
		content: {
			type: 'link',
			title: name,
			url
		}
	};
}

/**
 * Creates a new station destination.
 *
 * @param id - Unique identifier
 * @param name - Display name
 * @param parent - Parent planet ID
 * @param orbitalRadius - Orbital radius in km
 * @param content - Content configuration
 * @returns New station destination
 */
export function createStation(
	id: string,
	name: string,
	parent: string,
	orbitalRadius: number,
	content: CustomDestination['content']
): CustomDestination {
	return {
		id,
		name,
		type: 'station',
		radius: 0.5,
		color: '#888888',
		position: {
			mode: 'orbits',
			parent,
			orbitalRadius
		},
		content
	};
}

/**
 * Creates a new asteroid destination.
 *
 * @param id - Unique identifier
 * @param name - Display name
 * @param semiMajorAxis - Orbital semi-major axis in AU
 * @param content - Content configuration
 * @returns New asteroid destination
 */
export function createAsteroid(
	id: string,
	name: string,
	semiMajorAxis: number,
	content: CustomDestination['content']
): CustomDestination {
	return {
		id,
		name,
		type: 'asteroid',
		radius: 0.3,
		color: '#8B4513',
		position: {
			mode: 'orbital',
			semiMajorAxis,
			eccentricity: 0.1 + Math.random() * 0.1,
			inclination: Math.random() * 10
		},
		content
	};
}

//#endregion
