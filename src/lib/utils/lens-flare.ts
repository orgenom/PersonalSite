/**
 * Lens flare utility for the Sun.
 * Creates realistic camera lens flare effects using Three.js Lensflare addon.
 */

import {
	Lensflare,
	LensflareElement
} from 'three/addons/objects/Lensflare.js';
import {
	TextureLoader,
	Color,
	AdditiveBlending,
	type Texture
} from 'three';

//#region Types

export interface LensflareConfig {
	/** Main flare size */
	mainSize?: number;
	/** Main flare color */
	mainColor?: Color | string;
	/** Whether to include secondary flares */
	includeSecondary?: boolean;
	/** Overall intensity multiplier */
	intensity?: number;
}

interface LensflareTextures {
	main: Texture;
	secondary1: Texture;
	secondary2: Texture;
	secondary3: Texture;
}

//#endregion

//#region Texture Paths

const LENSFLARE_TEXTURES = {
	main: '/textures/sun/lensflare/lensflare0.webp',
	mainAlpha: '/textures/sun/lensflare/lensflare0_alpha.webp',
	secondary1: '/textures/sun/lensflare/lensflare1.webp',
	secondary2: '/textures/sun/lensflare/lensflare2.webp',
	secondary3: '/textures/sun/lensflare/lensflare3.webp'
};

//#endregion

//#region Texture Loading

let texturesLoaded = false;
let loadedTextures: LensflareTextures | null = null;
let loadingPromise: Promise<LensflareTextures> | null = null;

/**
 * Loads all lens flare textures.
 * Caches the result for subsequent calls.
 */
export async function loadLensflareTextures(): Promise<LensflareTextures> {
	if (texturesLoaded && loadedTextures) {
		return loadedTextures;
	}

	if (loadingPromise) {
		return loadingPromise;
	}

	loadingPromise = new Promise((resolve, reject) => {
		const loader = new TextureLoader();

		Promise.all([
			loader.loadAsync(LENSFLARE_TEXTURES.main),
			loader.loadAsync(LENSFLARE_TEXTURES.secondary1),
			loader.loadAsync(LENSFLARE_TEXTURES.secondary2),
			loader.loadAsync(LENSFLARE_TEXTURES.secondary3)
		])
			.then(([main, secondary1, secondary2, secondary3]) => {
				loadedTextures = { main, secondary1, secondary2, secondary3 };
				texturesLoaded = true;
				resolve(loadedTextures);
			})
			.catch(reject);
	});

	return loadingPromise;
}

//#endregion

//#region Lensflare Creation

/**
 * Default configuration for the sun lens flare.
 */
const DEFAULT_CONFIG: Required<LensflareConfig> = {
	mainSize: 700,
	mainColor: new Color(0xffffff),
	includeSecondary: true,
	intensity: 1.0
};

/**
 * Creates a lens flare effect for the sun.
 * Must be called after textures are loaded.
 *
 * @param textures - Pre-loaded lens flare textures
 * @param config - Configuration options
 * @returns Configured Lensflare object
 */
export function createSunLensflare(
	textures: LensflareTextures,
	config: LensflareConfig = {}
): Lensflare {
	const {
		mainSize,
		mainColor,
		includeSecondary,
		intensity
	} = { ...DEFAULT_CONFIG, ...config };

	const color = mainColor instanceof Color ? mainColor : new Color(mainColor);
	const lensflare = new Lensflare();

	// Main flare element (at sun position)
	lensflare.addElement(
		new LensflareElement(
			textures.main,
			mainSize * intensity,
			0,
			color
		)
	);

	// Secondary flare elements along the camera-sun axis
	if (includeSecondary) {
		// Small bright flares
		lensflare.addElement(
			new LensflareElement(
				textures.secondary1,
				60 * intensity,
				0.6,
				new Color(0xffffff)
			)
		);

		lensflare.addElement(
			new LensflareElement(
				textures.secondary2,
				70 * intensity,
				0.7,
				new Color(0xffffff)
			)
		);

		lensflare.addElement(
			new LensflareElement(
				textures.secondary3,
				120 * intensity,
				0.9,
				new Color(0xffffff)
			)
		);

		lensflare.addElement(
			new LensflareElement(
				textures.secondary3,
				70 * intensity,
				1.0,
				new Color(0xffffff)
			)
		);

		// Anamorphic-style flares (horizontal streaks)
		lensflare.addElement(
			new LensflareElement(
				textures.secondary1,
				200 * intensity,
				0.0,
				new Color(0xffffcc)
			)
		);

		// Ghost flares (opposite side)
		lensflare.addElement(
			new LensflareElement(
				textures.secondary2,
				40 * intensity,
				-0.3,
				new Color(0xffccaa)
			)
		);

		lensflare.addElement(
			new LensflareElement(
				textures.secondary3,
				80 * intensity,
				-0.5,
				new Color(0xffaa88)
			)
		);
	}

	return lensflare;
}

/**
 * Creates a lens flare with automatic texture loading.
 * Convenience function that handles async texture loading.
 *
 * @param config - Configuration options
 * @returns Promise resolving to configured Lensflare object
 */
export async function createSunLensflareAsync(
	config: LensflareConfig = {}
): Promise<Lensflare> {
	const textures = await loadLensflareTextures();
	return createSunLensflare(textures, config);
}

//#endregion

//#region Visibility Check

/**
 * Checks if the sun (at origin) is visible from the camera's perspective.
 * Can be used to conditionally enable/disable lens flare.
 *
 * @param cameraPosition - Camera world position
 * @param cameraDirection - Camera forward direction (normalized)
 * @param sunPosition - Sun world position (default: origin)
 * @param dotThreshold - Minimum dot product to consider visible (default: 0.0)
 * @returns Whether the sun is in front of the camera
 */
export function isSunVisible(
	cameraPosition: { x: number; y: number; z: number },
	cameraDirection: { x: number; y: number; z: number },
	sunPosition = { x: 0, y: 0, z: 0 },
	dotThreshold = 0.0
): boolean {
	// Vector from camera to sun
	const toSun = {
		x: sunPosition.x - cameraPosition.x,
		y: sunPosition.y - cameraPosition.y,
		z: sunPosition.z - cameraPosition.z
	};

	// Normalize toSun vector
	const length = Math.sqrt(toSun.x ** 2 + toSun.y ** 2 + toSun.z ** 2);
	if (length === 0) return true;

	toSun.x /= length;
	toSun.y /= length;
	toSun.z /= length;

	// Dot product with camera direction
	const dot =
		toSun.x * cameraDirection.x +
		toSun.y * cameraDirection.y +
		toSun.z * cameraDirection.z;

	return dot > dotThreshold;
}

/**
 * Calculates lens flare intensity based on camera angle to sun.
 * Returns 0 when sun is behind camera, 1 when directly facing.
 *
 * @param cameraPosition - Camera world position
 * @param cameraDirection - Camera forward direction (normalized)
 * @param sunPosition - Sun world position (default: origin)
 * @returns Intensity value between 0 and 1
 */
export function getLensflareIntensity(
	cameraPosition: { x: number; y: number; z: number },
	cameraDirection: { x: number; y: number; z: number },
	sunPosition = { x: 0, y: 0, z: 0 }
): number {
	// Vector from camera to sun
	const toSun = {
		x: sunPosition.x - cameraPosition.x,
		y: sunPosition.y - cameraPosition.y,
		z: sunPosition.z - cameraPosition.z
	};

	// Normalize toSun vector
	const length = Math.sqrt(toSun.x ** 2 + toSun.y ** 2 + toSun.z ** 2);
	if (length === 0) return 1;

	toSun.x /= length;
	toSun.y /= length;
	toSun.z /= length;

	// Dot product with camera direction
	const dot =
		toSun.x * cameraDirection.x +
		toSun.y * cameraDirection.y +
		toSun.z * cameraDirection.z;

	// Map from [-1, 1] to [0, 1], clamped
	return Math.max(0, Math.min(1, (dot + 0.5) / 1.5));
}

//#endregion
