/**
 * =============================================================================
 * Texture Type Definitions
 * =============================================================================
 * TypeScript types for the texture loading system
 * =============================================================================
 */

/**
 * Types of texture maps
 */
export type TextureType = 'color' | 'normal' | 'specular' | 'emissive' | 'alpha' | 'roughness' | 'metalness';

/**
 * Available resolution tiers
 */
export type Resolution = '8k' | '4k' | '2k' | '1k';

/**
 * Individual texture definition
 */
export interface TextureDefinition {
	path: string;
	type: TextureType;
	maxRes?: Resolution; // If texture doesn't have all resolutions
}

/**
 * Size information by resolution (in KB)
 */
export type SizesByResolution = Record<string, Record<string, number>>;

/**
 * Body texture configuration (planet, moon, etc.)
 */
export interface BodyTextureConfig {
	parent?: string; // Parent body (for moons)
	resolutions: Resolution[];
	textures: Record<string, TextureDefinition>;
	sizes: SizesByResolution;
	rings?: {
		color?: TextureDefinition;
		alpha?: TextureDefinition & { resolutions: Resolution[]; path: string };
	};
}

/**
 * Sun-specific texture configuration
 */
export interface SunTextureConfig {
	resolutions: Resolution[];
	textures: Record<string, TextureDefinition>;
	sizes: SizesByResolution;
	lensflare: Record<string, { path: string; size: number }>;
}

/**
 * Skybox texture configuration
 */
export interface SkyboxConfig {
	milkyWay: {
		path: string;
		size: number;
	};
}

/**
 * Complete texture manifest structure
 */
export interface TextureManifest {
	version: string;
	generatedAt: string;
	planets: Record<string, BodyTextureConfig>;
	moons: Record<string, BodyTextureConfig>;
	dwarfPlanets: Record<string, BodyTextureConfig>;
	asteroids: Record<string, BodyTextureConfig>;
	sun: SunTextureConfig;
	skybox: SkyboxConfig;
}

/**
 * Texture entry with resolved path
 */
export interface TextureEntry {
	name: string;
	category: TextureCategory;
	path: string;
	resolution: Resolution;
	type: TextureType;
	sizeKB: number;
}

/**
 * Texture categories
 */
export type TextureCategory = 'planets' | 'moons' | 'dwarfPlanets' | 'asteroids' | 'sun' | 'skybox';

/**
 * Loading state for a texture
 */
export interface TextureLoadState {
	path: string;
	status: 'pending' | 'loading' | 'loaded' | 'error';
	progress?: number;
	error?: string;
}

/**
 * Device capability profile for texture selection
 */
export interface DeviceProfile {
	tier: 'low' | 'medium' | 'high' | 'ultra';
	maxTextureSize: number;
	supportsWebP: boolean;
	gpuTier: number;
	isMobile: boolean;
}
