/**
 * Moon data for all planets in the solar system.
 *
 * Includes major moons with orbital parameters and physical properties.
 * Data sourced from NASA Planetary Fact Sheets.
 */

import type { MoonData } from '$lib/types/solar-system';

//#region Earth's Moon

const LUNA: MoonData = {
	id: 'luna',
	name: 'Luna',
	parent: 'earth',
	radius: 1737.4, // km
	orbitalRadius: 384400, // km
	orbitalPeriod: 27.322, // Earth days
	texture: 'luna',
	description: "Earth's only natural satellite, the fifth largest moon in the solar system.",
	inclination: 5.145, // degrees
	eccentricity: 0.0549
};

//#endregion

//#region Mars Moons

const PHOBOS: MoonData = {
	id: 'phobos',
	name: 'Phobos',
	parent: 'mars',
	radius: 11.267, // km (mean)
	orbitalRadius: 9376, // km
	orbitalPeriod: 0.31891, // Earth days (~7.6 hours)
	texture: 'phobos',
	description: 'The larger and closer of the two Martian moons, named after the Greek god of fear.',
	inclination: 1.093,
	eccentricity: 0.0151
};

const DEIMOS: MoonData = {
	id: 'deimos',
	name: 'Deimos',
	parent: 'mars',
	radius: 6.2, // km (mean)
	orbitalRadius: 23458, // km
	orbitalPeriod: 1.26244, // Earth days
	texture: 'deimos',
	description: 'The smaller and outer of the two Martian moons, named after the Greek god of terror.',
	inclination: 0.93,
	eccentricity: 0.00033
};

//#endregion

//#region Jupiter Moons (Galilean)

const IO: MoonData = {
	id: 'io',
	name: 'Io',
	parent: 'jupiter',
	radius: 1821.6, // km
	orbitalRadius: 421700, // km
	orbitalPeriod: 1.769, // Earth days
	texture: 'io',
	description: 'The most volcanically active body in the solar system, covered in sulfur compounds.',
	inclination: 0.04,
	eccentricity: 0.0041
};

const EUROPA: MoonData = {
	id: 'europa',
	name: 'Europa',
	parent: 'jupiter',
	radius: 1560.8, // km
	orbitalRadius: 670900, // km
	orbitalPeriod: 3.551, // Earth days
	texture: 'europa',
	description: 'An ice-covered moon with a subsurface ocean, a prime target in the search for extraterrestrial life.',
	inclination: 0.47,
	eccentricity: 0.0094
};

const GANYMEDE: MoonData = {
	id: 'ganymede',
	name: 'Ganymede',
	parent: 'jupiter',
	radius: 2634.1, // km
	orbitalRadius: 1070400, // km
	orbitalPeriod: 7.155, // Earth days
	texture: 'ganymede',
	description: 'The largest moon in the solar system, even larger than Mercury.',
	inclination: 0.2,
	eccentricity: 0.0013
};

const CALLISTO: MoonData = {
	id: 'callisto',
	name: 'Callisto',
	parent: 'jupiter',
	radius: 2410.3, // km
	orbitalRadius: 1882700, // km
	orbitalPeriod: 16.689, // Earth days
	texture: 'callisto',
	description: 'The most heavily cratered object in the solar system, with an ancient surface.',
	inclination: 0.192,
	eccentricity: 0.0074
};

//#endregion

//#region Saturn Moons

const TITAN: MoonData = {
	id: 'titan',
	name: 'Titan',
	parent: 'saturn',
	radius: 2574.73, // km
	orbitalRadius: 1221870, // km
	orbitalPeriod: 15.945, // Earth days
	texture: 'titan',
	description: 'The only moon with a dense atmosphere and liquid lakes of methane on its surface.',
	inclination: 0.34854,
	eccentricity: 0.0288
};

const ENCELADUS: MoonData = {
	id: 'enceladus',
	name: 'Enceladus',
	parent: 'saturn',
	radius: 252.1, // km
	orbitalRadius: 237948, // km
	orbitalPeriod: 1.370, // Earth days
	texture: 'enceladus',
	description: 'A small icy moon with geysers that spray water ice into space from a subsurface ocean.',
	inclination: 0.019,
	eccentricity: 0.0047
};

const MIMAS: MoonData = {
	id: 'mimas',
	name: 'Mimas',
	parent: 'saturn',
	radius: 198.2, // km
	orbitalRadius: 185520, // km
	orbitalPeriod: 0.942, // Earth days
	texture: 'mimas',
	description: 'Known for its giant crater Herschel, giving it a resemblance to the Death Star.',
	inclination: 1.574,
	eccentricity: 0.0196
};

const DIONE: MoonData = {
	id: 'dione',
	name: 'Dione',
	parent: 'saturn',
	radius: 561.4, // km
	orbitalRadius: 377396, // km
	orbitalPeriod: 2.737, // Earth days
	texture: 'dione',
	description: 'An icy moon with bright ice cliffs and a tenuous oxygen atmosphere.',
	inclination: 0.019,
	eccentricity: 0.0022
};

const RHEA: MoonData = {
	id: 'rhea',
	name: 'Rhea',
	parent: 'saturn',
	radius: 763.8, // km
	orbitalRadius: 527108, // km
	orbitalPeriod: 4.518, // Earth days
	texture: 'rhea',
	description: "Saturn's second-largest moon, a heavily cratered ice world.",
	inclination: 0.345,
	eccentricity: 0.0012
};

const IAPETUS: MoonData = {
	id: 'iapetus',
	name: 'Iapetus',
	parent: 'saturn',
	radius: 734.5, // km
	orbitalRadius: 3560820, // km
	orbitalPeriod: 79.322, // Earth days
	texture: 'iapetus',
	description: 'A two-toned moon with one hemisphere dark as coal and one bright as snow.',
	inclination: 15.47,
	eccentricity: 0.0286
};

const TETHYS: MoonData = {
	id: 'tethys',
	name: 'Tethys',
	parent: 'saturn',
	radius: 531.1, // km
	orbitalRadius: 294619, // km
	orbitalPeriod: 1.888, // Earth days
	texture: 'tethys',
	description: 'An icy moon with a giant canyon system stretching across most of its surface.',
	inclination: 1.12,
	eccentricity: 0.0001
};

//#endregion

//#region Neptune Moons

const TRITON: MoonData = {
	id: 'triton',
	name: 'Triton',
	parent: 'neptune',
	radius: 1353.4, // km
	orbitalRadius: 354759, // km
	orbitalPeriod: -5.877, // Negative = retrograde orbit
	texture: 'triton',
	description: 'The only large moon with a retrograde orbit, likely a captured Kuiper Belt object.',
	inclination: 156.865, // Retrograde
	eccentricity: 0.000016
};

//#endregion

//#region All Moons Collection

/**
 * Complete collection of all moon data.
 */
export const MOONS: MoonData[] = [
	// Earth
	LUNA,
	// Mars
	PHOBOS,
	DEIMOS,
	// Jupiter
	IO,
	EUROPA,
	GANYMEDE,
	CALLISTO,
	// Saturn
	TITAN,
	ENCELADUS,
	MIMAS,
	DIONE,
	RHEA,
	IAPETUS,
	TETHYS,
	// Neptune
	TRITON
];

/**
 * Moons indexed by ID for quick lookup.
 */
export const MOONS_BY_ID: Record<string, MoonData> = Object.fromEntries(
	MOONS.map((moon) => [moon.id, moon])
);

/**
 * Moons grouped by parent planet.
 */
export const MOONS_BY_PARENT: Record<string, MoonData[]> = MOONS.reduce(
	(acc, moon) => {
		if (!acc[moon.parent]) {
			acc[moon.parent] = [];
		}
		acc[moon.parent].push(moon);
		return acc;
	},
	{} as Record<string, MoonData[]>
);

//#endregion

//#region Helper Functions

/**
 * Gets all moons for a specific planet.
 *
 * @param planetId - Planet identifier (e.g., 'earth', 'jupiter')
 * @returns Array of moon data for the planet
 *
 * @example
 * const jupiterMoons = getMoonsForPlanet('jupiter'); // [Io, Europa, Ganymede, Callisto]
 */
export function getMoonsForPlanet(planetId: string): MoonData[] {
	return MOONS_BY_PARENT[planetId.toLowerCase()] ?? [];
}

/**
 * Gets a specific moon by ID.
 *
 * @param moonId - Moon identifier (e.g., 'luna', 'titan')
 * @returns Moon data or undefined if not found
 */
export function getMoon(moonId: string): MoonData | undefined {
	return MOONS_BY_ID[moonId.toLowerCase()];
}

/**
 * Gets all moon IDs as an array.
 *
 * @returns Array of moon IDs
 */
export function getAllMoonIds(): string[] {
	return MOONS.map((moon) => moon.id);
}

/**
 * Checks if a given ID corresponds to a moon.
 *
 * @param id - Identifier to check
 * @returns true if it's a valid moon ID
 */
export function isMoon(id: string): boolean {
	return id.toLowerCase() in MOONS_BY_ID;
}

/**
 * Gets the parent planet for a moon.
 *
 * @param moonId - Moon identifier
 * @returns Parent planet ID or undefined if moon not found
 */
export function getMoonParent(moonId: string): string | undefined {
	return getMoon(moonId)?.parent;
}

/**
 * Calculates a moon's position relative to its parent planet.
 * Uses simplified circular orbit approximation.
 *
 * @param moon - Moon data
 * @param simulationTime - Time in milliseconds since epoch
 * @returns Position offset from parent in km
 */
export function getMoonOffset(
	moon: MoonData,
	simulationTime: number
): { x: number; y: number; z: number } {
	// Convert time to days
	const days = simulationTime / (1000 * 60 * 60 * 24);

	// Calculate orbital angle (simplified circular orbit)
	const period = Math.abs(moon.orbitalPeriod);
	const direction = moon.orbitalPeriod < 0 ? -1 : 1;
	const angle = ((days / period) * 2 * Math.PI * direction) % (2 * Math.PI);

	// Include inclination
	const inclination = (moon.inclination ?? 0) * (Math.PI / 180);

	// Calculate position
	const x = moon.orbitalRadius * Math.cos(angle);
	const y = moon.orbitalRadius * Math.sin(angle) * Math.sin(inclination);
	const z = moon.orbitalRadius * Math.sin(angle) * Math.cos(inclination);

	return { x, y, z };
}

/**
 * Scales a moon's orbital radius for visualization.
 * Uses a different scale than planets to keep moons visible.
 *
 * @param radiusKm - Orbital radius in km
 * @param parentPlanet - Parent planet ID for context
 * @returns Scaled orbital radius
 */
export function scaleMoonOrbitalRadius(radiusKm: number, parentPlanet: string): number {
	// Scale moons relative to their parent planet
	// This keeps them close enough to be visible but not overlapping
	const baseScale = 0.00002; // Base scale factor

	// Adjust scale based on parent planet size
	const scaleMultipliers: Record<string, number> = {
		earth: 1.0,
		mars: 2.0, // Mars moons are very close
		jupiter: 0.8,
		saturn: 0.8,
		neptune: 1.0
	};

	const multiplier = scaleMultipliers[parentPlanet] ?? 1.0;
	return radiusKm * baseScale * multiplier;
}

/**
 * Scales a moon's physical radius for visualization.
 *
 * @param radiusKm - Physical radius in km
 * @returns Scaled radius for rendering
 */
export function scaleMoonRadius(radiusKm: number): number {
	// Similar to planet scaling but with a smaller base
	return (radiusKm / 1737.4) * 0.5; // Luna = 0.5 units
}

//#endregion
