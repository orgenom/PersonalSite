/**
 * Planetary data with JPL Keplerian orbital elements.
 *
 * Data source: NASA JPL "Approximate Positions of the Planets"
 * https://ssd.jpl.nasa.gov/planets/approx_pos.html
 *
 * Elements are for J2000 epoch (Jan 1, 2000 12:00 TT)
 * Valid for years 1800-2050 with accuracy <0.1° for inner planets.
 */

import type { PlanetData, KeplerianElements, PlanetPhysicalData } from '$lib/types/solar-system';

//#region Keplerian Elements (J2000 Epoch)

/**
 * JPL Keplerian elements for Mercury.
 * Fastest orbit, highly eccentric.
 */
const MERCURY_ELEMENTS: KeplerianElements = {
	a: 0.38709927, // AU
	e: 0.20563593,
	i: 7.00497902, // degrees
	L: 252.2503235, // mean longitude
	wBar: 77.45779628, // longitude of perihelion
	omega: 48.33076593, // longitude of ascending node
	// Rates per Julian century
	aRate: 0.00000037,
	eRate: 0.00001906,
	iRate: -0.00594749,
	LRate: 149472.67411175,
	wBarRate: 0.16047689,
	omegaRate: -0.12534081
};

/**
 * JPL Keplerian elements for Venus.
 * Nearly circular orbit, retrograde rotation.
 */
const VENUS_ELEMENTS: KeplerianElements = {
	a: 0.72333566,
	e: 0.00677672,
	i: 3.39467605,
	L: 181.9790995,
	wBar: 131.60246718,
	omega: 76.67984255,
	aRate: 0.0000039,
	eRate: -0.00004107,
	iRate: -0.0007889,
	LRate: 58517.81538729,
	wBarRate: 0.00268329,
	omegaRate: -0.27769418
};

/**
 * JPL Keplerian elements for Earth.
 * Reference for 1 AU distance.
 */
const EARTH_ELEMENTS: KeplerianElements = {
	a: 1.00000261,
	e: 0.01671123,
	i: -0.00001531,
	L: 100.46457166,
	wBar: 102.93768193,
	omega: 0.0, // By definition
	aRate: 0.00000562,
	eRate: -0.00004392,
	iRate: -0.01294668,
	LRate: 35999.37244981,
	wBarRate: 0.32327364,
	omegaRate: 0.0
};

/**
 * JPL Keplerian elements for Mars.
 * Moderate eccentricity, inclined orbit.
 */
const MARS_ELEMENTS: KeplerianElements = {
	a: 1.52371034,
	e: 0.0933941,
	i: 1.84969142,
	L: -4.55343205,
	wBar: -23.94362959,
	omega: 49.55953891,
	aRate: 0.00001847,
	eRate: 0.00007882,
	iRate: -0.00813131,
	LRate: 19140.30268499,
	wBarRate: 0.44441088,
	omegaRate: -0.29257343
};

/**
 * JPL Keplerian elements for Jupiter.
 * Largest planet, fast rotation, many moons.
 */
const JUPITER_ELEMENTS: KeplerianElements = {
	a: 5.202887,
	e: 0.04838624,
	i: 1.30439695,
	L: 34.39644051,
	wBar: 14.72847983,
	omega: 100.47390909,
	aRate: -0.00011607,
	eRate: -0.00013253,
	iRate: -0.00183714,
	LRate: 3034.74612775,
	wBarRate: 0.21252668,
	omegaRate: 0.20469106
};

/**
 * JPL Keplerian elements for Saturn.
 * Famous rings, second largest planet.
 */
const SATURN_ELEMENTS: KeplerianElements = {
	a: 9.53667594,
	e: 0.05386179,
	i: 2.48599187,
	L: 49.95424423,
	wBar: 92.59887831,
	omega: 113.66242448,
	aRate: -0.0012506,
	eRate: -0.00050991,
	iRate: 0.00193609,
	LRate: 1222.49362201,
	wBarRate: -0.41897216,
	omegaRate: -0.28867794
};

/**
 * JPL Keplerian elements for Uranus.
 * Ice giant, extreme axial tilt (nearly sideways).
 */
const URANUS_ELEMENTS: KeplerianElements = {
	a: 19.18916464,
	e: 0.04725744,
	i: 0.77263783,
	L: 313.23810451,
	wBar: 170.9542763,
	omega: 74.01692503,
	aRate: -0.00196176,
	eRate: -0.00004397,
	iRate: -0.00242939,
	LRate: 428.48202785,
	wBarRate: 0.40805281,
	omegaRate: 0.04240589
};

/**
 * JPL Keplerian elements for Neptune.
 * Outermost major planet, deep blue color.
 */
const NEPTUNE_ELEMENTS: KeplerianElements = {
	a: 30.06992276,
	e: 0.00859048,
	i: 1.77004347,
	L: -55.12002969,
	wBar: 44.96476227,
	omega: 131.78422574,
	aRate: 0.00026291,
	eRate: 0.00005105,
	iRate: 0.00035372,
	LRate: 218.45945325,
	wBarRate: -0.32241464,
	omegaRate: -0.00508664
};

//#endregion

//#region Physical Data

/**
 * Physical properties for Mercury.
 */
const MERCURY_PHYSICAL: PlanetPhysicalData = {
	radius: 2439.7, // km
	color: '#8C7853',
	axialTilt: 0.034, // degrees
	rotationPeriod: 58.646, // Earth days
	hasAtmosphere: false
};

/**
 * Physical properties for Venus.
 */
const VENUS_PHYSICAL: PlanetPhysicalData = {
	radius: 6051.8,
	color: '#E6C229',
	axialTilt: 177.36, // Retrograde rotation
	rotationPeriod: -243.025, // Negative = retrograde
	hasAtmosphere: true,
	atmosphereColor: '#E6C229'
};

/**
 * Physical properties for Earth.
 */
const EARTH_PHYSICAL: PlanetPhysicalData = {
	radius: 6371.0,
	color: '#4A90D9',
	axialTilt: 23.4393,
	rotationPeriod: 0.99726968,
	hasAtmosphere: true,
	atmosphereColor: '#87CEEB'
};

/**
 * Physical properties for Mars.
 */
const MARS_PHYSICAL: PlanetPhysicalData = {
	radius: 3389.5,
	color: '#C1440E',
	axialTilt: 25.19,
	rotationPeriod: 1.02595675,
	hasAtmosphere: true,
	atmosphereColor: '#D4A574'
};

/**
 * Physical properties for Jupiter.
 */
const JUPITER_PHYSICAL: PlanetPhysicalData = {
	radius: 69911.0,
	color: '#D4A574',
	axialTilt: 3.13,
	rotationPeriod: 0.41354167, // ~9.9 hours
	hasAtmosphere: true,
	atmosphereColor: '#C4A77D'
};

/**
 * Physical properties for Saturn.
 */
const SATURN_PHYSICAL: PlanetPhysicalData = {
	radius: 58232.0,
	color: '#E3C586',
	axialTilt: 26.73,
	rotationPeriod: 0.44401042, // ~10.7 hours
	hasRings: true,
	hasAtmosphere: true,
	atmosphereColor: '#E8D5A3'
};

/**
 * Physical properties for Uranus.
 */
const URANUS_PHYSICAL: PlanetPhysicalData = {
	radius: 25362.0,
	color: '#B5E3E3',
	axialTilt: 97.77, // Nearly sideways
	rotationPeriod: -0.71833333, // Retrograde, ~17.2 hours
	hasRings: true,
	hasAtmosphere: true,
	atmosphereColor: '#AFEEEE'
};

/**
 * Physical properties for Neptune.
 */
const NEPTUNE_PHYSICAL: PlanetPhysicalData = {
	radius: 24622.0,
	color: '#5B5DDF',
	axialTilt: 28.32,
	rotationPeriod: 0.67125, // ~16.1 hours
	hasRings: true,
	hasAtmosphere: true,
	atmosphereColor: '#6495ED'
};

//#endregion

//#region Planet Data Objects

/**
 * Complete planet data combining orbital and physical properties.
 */
export const PLANETS: Record<string, PlanetData> = {
	mercury: {
		id: 'mercury',
		name: 'Mercury',
		elements: MERCURY_ELEMENTS,
		physical: MERCURY_PHYSICAL
	},
	venus: {
		id: 'venus',
		name: 'Venus',
		elements: VENUS_ELEMENTS,
		physical: VENUS_PHYSICAL
	},
	earth: {
		id: 'earth',
		name: 'Earth',
		elements: EARTH_ELEMENTS,
		physical: EARTH_PHYSICAL
	},
	mars: {
		id: 'mars',
		name: 'Mars',
		elements: MARS_ELEMENTS,
		physical: MARS_PHYSICAL
	},
	jupiter: {
		id: 'jupiter',
		name: 'Jupiter',
		elements: JUPITER_ELEMENTS,
		physical: JUPITER_PHYSICAL
	},
	saturn: {
		id: 'saturn',
		name: 'Saturn',
		elements: SATURN_ELEMENTS,
		physical: SATURN_PHYSICAL
	},
	uranus: {
		id: 'uranus',
		name: 'Uranus',
		elements: URANUS_ELEMENTS,
		physical: URANUS_PHYSICAL
	},
	neptune: {
		id: 'neptune',
		name: 'Neptune',
		elements: NEPTUNE_ELEMENTS,
		physical: NEPTUNE_PHYSICAL
	}
};

//#endregion

//#region Helper Functions

/**
 * Gets planet data by ID.
 * @param id - Planet identifier (lowercase)
 * @returns Planet data or undefined if not found
 */
export function getPlanet(id: string): PlanetData | undefined {
	return PLANETS[id.toLowerCase()];
}

/**
 * Gets all planets as an array sorted by distance from Sun.
 * @returns Array of planet data sorted by semi-major axis
 */
export function getAllPlanets(): PlanetData[] {
	return Object.values(PLANETS).sort((a, b) => a.elements.a - b.elements.a);
}

/**
 * Gets planets in the journey route (inner to outer).
 * @returns Array of planet IDs in journey order
 */
export function getJourneyPlanets(): string[] {
	return ['earth', 'mars', 'jupiter', 'saturn'];
}

/**
 * Checks if a planet ID is valid.
 * @param id - Planet identifier to check
 * @returns true if the planet exists
 */
export function isPlanet(id: string): boolean {
	return id.toLowerCase() in PLANETS;
}

//#endregion
