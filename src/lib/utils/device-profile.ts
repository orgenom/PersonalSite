/**
 * Device profile detection and quality preset management.
 *
 * Detects device capabilities and returns appropriate quality settings
 * for the 3D solar system experience.
 */

import type { DeviceProfile, DeviceTier, TextureResolution } from '$lib/types/solar-system';

//#region Quality Presets

/**
 * Quality presets for each device tier.
 */
const QUALITY_PRESETS: Record<DeviceTier, Omit<DeviceProfile, 'prefersReducedMotion' | 'isMobile'>> = {
	low: {
		tier: 'low',
		starCount: 500,
		textureResolution: '1k',
		shadowsEnabled: false,
		atmosphereEnabled: false,
		antialiasing: false,
		bloomEnabled: false,
		asteroidCount: 300,
		lensFlareEnabled: false
	},
	medium: {
		tier: 'medium',
		starCount: 2000,
		textureResolution: '2k',
		shadowsEnabled: false,
		atmosphereEnabled: true,
		antialiasing: true,
		bloomEnabled: true,
		asteroidCount: 1500,
		lensFlareEnabled: true
	},
	high: {
		tier: 'high',
		starCount: 8000,
		textureResolution: '4k',
		shadowsEnabled: true,
		atmosphereEnabled: true,
		antialiasing: true,
		bloomEnabled: true,
		asteroidCount: 4000,
		lensFlareEnabled: true
	}
};

//#endregion

//#region Detection Functions

/**
 * Checks if the user prefers reduced motion.
 */
export function prefersReducedMotion(): boolean {
	if (typeof window === 'undefined') return false;
	return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Detects if the device is mobile.
 */
export function isMobileDevice(): boolean {
	if (typeof window === 'undefined') return false;
	return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
}

/**
 * Detects if the device is a tablet.
 */
export function isTabletDevice(): boolean {
	if (typeof window === 'undefined') return false;
	const ua = navigator.userAgent;
	return /iPad|Android(?!.*Mobile)/i.test(ua);
}

/**
 * Gets the WebGL renderer info.
 */
export function getWebGLInfo(): { vendor: string; renderer: string } | null {
	if (typeof document === 'undefined') return null;

	try {
		const canvas = document.createElement('canvas');
		const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');

		if (!gl || !(gl instanceof WebGLRenderingContext)) return null;

		const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
		if (!debugInfo) {
			return {
				vendor: gl.getParameter(gl.VENDOR),
				renderer: gl.getParameter(gl.RENDERER)
			};
		}

		return {
			vendor: gl.getParameter(debugInfo.UNMASKED_VENDOR_WEBGL),
			renderer: gl.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL)
		};
	} catch {
		return null;
	}
}

/**
 * Estimates GPU tier based on renderer string.
 */
export function estimateGPUTier(renderer: string): DeviceTier {
	const lowerRenderer = renderer.toLowerCase();

	// High-end GPUs
	const highEndPatterns = [
		/nvidia.*rtx/i,
		/nvidia.*gtx\s*(10[6-9]0|1[1-9]\d\d|[2-9]\d{3})/i,
		/radeon.*rx\s*(5[6-9]\d\d|6[0-9]\d\d|7[0-9]\d\d)/i,
		/apple.*m[1-9]/i, // Apple Silicon
		/adreno.*6[0-9]\d/i, // High-end mobile
		/mali-g[7-9]\d/i
	];

	// Low-end GPUs
	const lowEndPatterns = [
		/intel.*hd\s*(4\d\d\d|5\d\d\d|6\d\d)/i,
		/intel.*uhd\s*(6[0-2]\d)/i,
		/adreno.*[3-4]\d\d/i,
		/mali-t[0-7]\d\d/i,
		/mali-g[0-5]\d/i,
		/powervr/i,
		/swiftshader/i
	];

	for (const pattern of highEndPatterns) {
		if (pattern.test(lowerRenderer)) return 'high';
	}

	for (const pattern of lowEndPatterns) {
		if (pattern.test(lowerRenderer)) return 'low';
	}

	return 'medium';
}

/**
 * Gets the device memory in GB (if available).
 */
export function getDeviceMemory(): number | null {
	if (typeof navigator === 'undefined') return null;
	// @ts-ignore - deviceMemory is not in all TypeScript definitions
	return navigator.deviceMemory ?? null;
}

/**
 * Gets hardware concurrency (number of logical processors).
 */
export function getHardwareConcurrency(): number {
	if (typeof navigator === 'undefined') return 4;
	return navigator.hardwareConcurrency || 4;
}

//#endregion

//#region Main Detection

/**
 * Detects device tier based on various signals.
 */
export function detectDeviceTier(): DeviceTier {
	// SSR fallback
	if (typeof window === 'undefined') return 'medium';

	// Mobile devices default to low
	if (isMobileDevice() && !isTabletDevice()) {
		return 'low';
	}

	// Tablets default to medium
	if (isTabletDevice()) {
		return 'medium';
	}

	// Try to detect GPU tier
	const webglInfo = getWebGLInfo();
	if (webglInfo) {
		const gpuTier = estimateGPUTier(webglInfo.renderer);
		if (gpuTier !== 'medium') return gpuTier;
	}

	// Use hardware signals as fallback
	const memory = getDeviceMemory();
	const cores = getHardwareConcurrency();

	if (memory !== null) {
		if (memory >= 8 && cores >= 8) return 'high';
		if (memory <= 4 || cores <= 4) return 'low';
	}

	return 'medium';
}

/**
 * Gets the device profile with quality settings.
 */
export function getDeviceProfile(): DeviceProfile {
	const tier = detectDeviceTier();
	const preset = QUALITY_PRESETS[tier];
	const mobile = isMobileDevice();

	return {
		...preset,
		prefersReducedMotion: prefersReducedMotion(),
		isMobile: mobile
	};
}

/**
 * Gets a device profile for a specific tier (useful for testing).
 */
export function getProfileForTier(tier: DeviceTier): DeviceProfile {
	return {
		...QUALITY_PRESETS[tier],
		prefersReducedMotion: prefersReducedMotion(),
		isMobile: isMobileDevice()
	};
}

/**
 * Creates a custom device profile with overrides.
 */
export function createCustomProfile(overrides: Partial<DeviceProfile>): DeviceProfile {
	const baseProfile = getDeviceProfile();
	return {
		...baseProfile,
		...overrides
	};
}

//#endregion

//#region Exports

export { QUALITY_PRESETS };

//#endregion
