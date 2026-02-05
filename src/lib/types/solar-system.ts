/**
 * Type definitions for the 3D solar system scrollytelling experience.
 * Covers journey state, orbital mechanics, and celestial body data.
 */

//#region Journey Types

/**
 * Journey phases during scroll-driven rocket travel.
 * Each phase triggers different camera behaviors and visual effects.
 */
export type JourneyPhase =
	| 'LANDED_ORIGIN'  // Close-up at departure planet, content visible
	| 'HEATING'        // Pre-launch, heat VFX ramps up
	| 'LIFTOFF'        // Theatrical zoom out, rocket ascending
	| 'CRUISE'         // Wide system view, following spline path
	| 'APPROACH'       // Zoom in to destination
	| 'LANDING'        // Final approach, close-up destination
	| 'LANDED_DEST';   // Locked on destination, content visible

/**
 * A stop in the multi-planet journey.
 * Maps scroll progress ranges to planets and portfolio sections.
 */
export interface JourneyStop {
	/** Planet identifier (must match planets.ts keys) */
	planet: 'earth' | 'mars' | 'jupiter' | 'saturn' | 'mercury' | 'venus' | 'uranus' | 'neptune';
	/** Portfolio section displayed at this stop */
	section: 'about' | 'projects' | 'skills' | 'contact' | 'blog';
	/** Scroll progress (0-1) where this stop begins */
	scrollStart: number;
	/** Scroll progress (0-1) where this stop ends */
	scrollEnd: number;
}

/**
 * Phase thresholds within a single journey stop.
 * Relative percentages within the stop's scroll range.
 */
export interface PhaseThresholds {
	/** 0-10% of stop: landed with content visible */
	landed: number;
	/** 10-20% of stop: heating up for launch */
	heating: number;
	/** 20-30% of stop: liftoff zoom out */
	liftoff: number;
	/** 30-70% of stop: cruising between planets */
	cruise: number;
	/** 70-90% of stop: approaching next planet */
	approach: number;
	/** 90-100% of stop: landing sequence */
	landing: number;
}

//#endregion

//#region Orbital Mechanics Types

/**
 * JPL Keplerian orbital elements for a celestial body.
 * Used to calculate heliocentric positions at any given time.
 * Values are for J2000 epoch (Jan 1, 2000 12:00 TT).
 */
export interface KeplerianElements {
	/** Semi-major axis in AU */
	a: number;
	/** Eccentricity (0 = circle, 0-1 = ellipse) */
	e: number;
	/** Inclination to ecliptic plane in degrees */
	i: number;
	/** Mean longitude at epoch in degrees */
	L: number;
	/** Longitude of perihelion in degrees */
	wBar: number;
	/** Longitude of ascending node in degrees */
	omega: number;

	// Rate of change per Julian century (36525 days)
	/** Semi-major axis rate (AU/century) */
	aRate: number;
	/** Eccentricity rate (/century) */
	eRate: number;
	/** Inclination rate (deg/century) */
	iRate: number;
	/** Mean longitude rate (deg/century) */
	LRate: number;
	/** Longitude of perihelion rate (deg/century) */
	wBarRate: number;
	/** Longitude of ascending node rate (deg/century) */
	omegaRate: number;
}

/**
 * Physical properties of a planet.
 */
export interface PlanetPhysicalData {
	/** Equatorial radius in km */
	radius: number;
	/** Display color hint for fallback rendering */
	color: string;
	/** Axial tilt in degrees */
	axialTilt: number;
	/** Rotation period in Earth days (negative = retrograde) */
	rotationPeriod: number;
	/** Whether the planet has a ring system */
	hasRings?: boolean;
	/** Whether the planet has a visible atmosphere */
	hasAtmosphere?: boolean;
	/** Atmosphere color for glow effect */
	atmosphereColor?: string;
}

/**
 * Complete planet data combining orbital and physical properties.
 */
export interface PlanetData {
	id: string;
	name: string;
	elements: KeplerianElements;
	physical: PlanetPhysicalData;
}

/**
 * 3D position in the solar system.
 */
export interface Position3D {
	x: number;
	y: number;
	z: number;
}

//#endregion

//#region Moon Types

/**
 * Moon/natural satellite data.
 */
export interface MoonData {
	/** Unique identifier */
	id: string;
	/** Display name */
	name: string;
	/** Parent planet ID */
	parent: string;
	/** Mean radius in km */
	radius: number;
	/** Semi-major axis (orbital radius) in km */
	orbitalRadius: number;
	/** Orbital period in Earth days */
	orbitalPeriod: number;
	/** Texture folder name */
	texture: string;
	/** Optional description for UI */
	description?: string;
	/** Inclination to parent's equatorial plane in degrees */
	inclination?: number;
	/** Eccentricity of orbit */
	eccentricity?: number;
}

//#endregion

//#region Custom Destinations Types

/**
 * Type of custom celestial destination.
 */
export type DestinationType =
	| 'planet'    // Full planet-like body
	| 'moon'      // Orbits a real planet
	| 'station'   // Space station (orbits Sun or planet)
	| 'asteroid'  // Small rock with content
	| 'portal';   // Abstract destination (wormhole, link)

/**
 * Positioning mode for custom destinations.
 */
export type PositionMode =
	| { mode: 'fixed'; coords: [number, number, number] }
	| { mode: 'orbital'; semiMajorAxis: number; eccentricity?: number; inclination?: number }
	| { mode: 'orbits'; parent: string; orbitalRadius: number };

/**
 * Content linked to a custom destination.
 */
export interface DestinationContent {
	type: 'blog' | 'project' | 'link' | 'section';
	title: string;
	description?: string;
	/** External URL */
	url?: string;
	/** Internal SvelteKit route */
	route?: string;
}

/**
 * User-defined celestial body for custom content.
 */
export interface CustomDestination {
	id: string;
	name: string;
	type: DestinationType;

	// Visual properties
	/** Display radius in scene units */
	radius: number;
	/** Custom texture path */
	texture?: string;
	/** Fallback color if no texture */
	color?: string;
	/** Whether the object glows (for portals) */
	emissive?: boolean;

	// Positioning
	position: PositionMode;

	// Content link
	content: DestinationContent;

	// Optional journey integration
	journeyStop?: {
		scrollStart: number;
		scrollEnd: number;
	};
}

//#endregion

//#region Device Profile Types

/**
 * Device performance tier.
 */
export type DeviceTier = 'low' | 'medium' | 'high';

/**
 * Texture resolution level.
 */
export type TextureResolution = '1k' | '2k' | '4k' | '8k';

/**
 * Device capability profile for responsive rendering.
 * Determines quality settings based on detected hardware.
 */
export interface DeviceProfile {
	/** Detected performance tier */
	tier: DeviceTier;
	/** Number of stars to render in starfield */
	starCount: number;
	/** Maximum texture resolution to load */
	textureResolution: TextureResolution;
	/** Whether to enable shadow mapping */
	shadowsEnabled: boolean;
	/** Whether to render planet atmospheres */
	atmosphereEnabled: boolean;
	/** Whether to use antialiasing */
	antialiasing: boolean;
	/** Whether to enable bloom post-processing */
	bloomEnabled: boolean;
	/** Number of asteroids in asteroid belt */
	asteroidCount: number;
	/** Whether to render lens flare on sun */
	lensFlareEnabled: boolean;
	/** Whether device prefers reduced motion */
	prefersReducedMotion: boolean;
	/** Whether device is mobile */
	isMobile: boolean;
}

//#endregion

//#region Scale Configuration Types

/**
 * Scale mode presets for different visualization needs.
 * - 'compact': Planets close together, good for overview (current default)
 * - 'balanced': Better spacing with smaller planets, recommended
 * - 'realistic': More accurate ratios, requires more zoom navigation
 * - 'custom': User-defined configuration
 */
export type ScaleMode = 'compact' | 'balanced' | 'realistic' | 'custom';

/**
 * Configuration for distance and size scaling.
 * Controls how astronomical distances and planet sizes are mapped to scene units.
 */
export interface ScaleConfig {
	/**
	 * Base multiplier for distance scaling.
	 * Higher values spread planets further apart.
	 * Default: 50 (compact), Recommended: 80-100 (balanced)
	 */
	distanceScale: number;

	/**
	 * Logarithmic base for distance compression.
	 * Lower values compress outer planets more.
	 * Default: 10 (log10), Alternative: Math.E (natural log)
	 */
	distanceLogBase: number;

	/**
	 * Base planet radius in scene units (Earth = this value).
	 * Lower values make planets smaller relative to distances.
	 * Default: 2 (compact), Recommended: 0.5-1.0 (balanced)
	 */
	planetRadiusBase: number;

	/**
	 * Exponent for non-linear planet scaling.
	 * < 1.0 compresses size differences (Jupiter less huge).
	 * = 1.0 linear scaling (current).
	 * Default: 1.0, Recommended: 0.6-0.8 (balanced)
	 */
	planetRadiusExponent: number;

	/**
	 * Maximum planet radius cap in scene units.
	 * Prevents gas giants from dominating the view.
	 * Default: Infinity (no cap), Recommended: 8-15 (balanced)
	 */
	maxPlanetRadius: number;

	/**
	 * Minimum visible planet radius in scene units.
	 * Ensures small planets like Mercury are still visible.
	 * Default: 0.5
	 */
	minPlanetRadius: number;

	/**
	 * Sun radius in scene units.
	 * Should be less than Mercury's orbital distance to avoid overlap.
	 * Default: 5
	 */
	sunRadius: number;

	/**
	 * Minimum spacing between planet orbit and planet radius.
	 * Ensures planets don't visually overlap their neighbors.
	 * Expressed as multiple of the larger planet's radius.
	 * Default: 0 (no enforcement), Recommended: 1.5-2.0
	 */
	minOrbitSpacing: number;
}

/**
 * Preset scale configurations.
 */
export const SCALE_PRESETS: Record<Exclude<ScaleMode, 'custom'>, ScaleConfig> = {
	/** Original compact view - planets close together */
	compact: {
		distanceScale: 50,
		distanceLogBase: 10,
		planetRadiusBase: 2.0,
		planetRadiusExponent: 1.0,
		maxPlanetRadius: Infinity,
		minPlanetRadius: 0.5,
		sunRadius: 5,
		minOrbitSpacing: 0
	},
	/** Balanced view - better spacing with proportional sizes */
	balanced: {
		distanceScale: 80,
		distanceLogBase: 10,
		planetRadiusBase: 0.8,
		planetRadiusExponent: 0.7,
		maxPlanetRadius: 10,
		minPlanetRadius: 0.3,
		sunRadius: 4,
		minOrbitSpacing: 1.5
	},
	/** Realistic proportions - requires more camera movement */
	realistic: {
		distanceScale: 120,
		distanceLogBase: 10,
		planetRadiusBase: 0.4,
		planetRadiusExponent: 0.5,
		maxPlanetRadius: 6,
		minPlanetRadius: 0.2,
		sunRadius: 3,
		minOrbitSpacing: 2.0
	}
};

//#endregion

//#region Camera Types

/**
 * Camera state for a given journey phase.
 */
export interface CameraState {
	/** Camera position in world space */
	position: Position3D;
	/** Look-at target position */
	lookAt: Position3D;
	/** Field of view in degrees */
	fov: number;
}

//#endregion

//#region Rocket Types

/**
 * Rocket transform on the spline path.
 */
export interface RocketTransform {
	/** World position */
	position: Position3D;
	/** Forward direction for orientation */
	lookAt: Position3D;
	/** Optional bank angle for turns (radians) */
	bankAngle?: number;
}

/**
 * Rocket heat state.
 */
export interface RocketHeatState {
	/** Heat intensity 0-1 */
	intensity: number;
	/** Emissive color based on temperature */
	emissiveColor: string;
	/** Engine glow intensity */
	engineGlow: number;
}

//#endregion
