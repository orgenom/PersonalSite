/**
 * =============================================================================
 * Texture Loading Manifest
 * =============================================================================
 * This manifest defines all available textures with their resolution variants
 * for progressive/async loading based on device capabilities.
 * 
 * Resolution tiers:
 * - 1k (1024x512)  - Low-end devices, initial load
 * - 2k (2048x1024) - Medium devices, default
 * - 4k (4096x2048) - High-end devices
 * - 8k (8192x4096) - Ultra quality (optional upgrade)
 * =============================================================================
 */

import type { TextureManifest, TextureEntry, TextureCategory } from './texture-types';

/**
 * Device quality tiers for texture selection
 */
export type QualityTier = 'low' | 'medium' | 'high' | 'ultra';

/**
 * Maps quality tier to preferred resolution
 */
export const qualityToResolution: Record<QualityTier, string> = {
	low: '1k',
	medium: '2k',
	high: '4k',
	ultra: '8k'
};

/**
 * Base path for all textures
 */
export const TEXTURE_BASE_PATH = '/textures';

/**
 * Complete texture manifest with all available assets
 */
export const textureManifest: TextureManifest = {
	version: '1.0.0',
	generatedAt: '2026-01-26',

	// =========================================================================
	// PLANETS
	// =========================================================================
	planets: {
		earth: {
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'planets/earth/{res}/color.webp', type: 'color' },
				normal: { path: 'planets/earth/{res}/normal.webp', type: 'normal' },
				specular: { path: 'planets/earth/{res}/specular.webp', type: 'specular' },
				clouds: { path: 'planets/earth/{res}/clouds.webp', type: 'color' },
				night: { path: 'planets/earth/{res}/night.webp', type: 'emissive' }
			},
			// Approximate sizes in KB for each resolution
			sizes: {
				'8k': { color: 2399, normal: 880, specular: 657, clouds: 10030, night: 1241 },
				'4k': { color: 733, normal: 223, specular: 325, clouds: 2703, night: 390 },
				'2k': { color: 246, normal: 55, specular: 135, clouds: 682, night: 116 },
				'1k': { color: 92, normal: 31, specular: 81, clouds: 207, night: 51 }
			}
		},
		mars: {
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'planets/mars/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 5393 },
				'4k': { color: 1265 },
				'2k': { color: 373 },
				'1k': { color: 122 }
			}
		},
		jupiter: {
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'planets/jupiter/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 706 },
				'4k': { color: 603 },
				'2k': { color: 191 },
				'1k': { color: 71 }
			}
		},
		saturn: {
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'planets/saturn/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 169 },
				'4k': { color: 154 },
				'2k': { color: 52 },
				'1k': { color: 16 }
			},
			rings: {
				color: { path: 'planets/saturn/rings/color.webp', type: 'color' },
				alpha: {
					resolutions: ['8k', '4k', '2k', '1k'],
					path: 'planets/saturn/rings/{res}/alpha.webp',
					type: 'alpha'
				}
			}
		},
		mercury: {
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'planets/mercury/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 13443 },
				'4k': { color: 2798 },
				'2k': { color: 623 },
				'1k': { color: 161 }
			}
		},
		venus: {
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				surface: { path: 'planets/venus/{res}/surface.webp', type: 'color' },
				atmosphere: { path: 'planets/venus/{res}/atmosphere.webp', type: 'color', maxRes: '4k' }
			},
			sizes: {
				'8k': { surface: 9129 },
				'4k': { surface: 2071, atmosphere: 278 },
				'2k': { surface: 521, atmosphere: 71 },
				'1k': { surface: 148, atmosphere: 21 }
			}
		},
		neptune: {
			resolutions: ['2k', '1k'],
			textures: {
				color: { path: 'planets/neptune/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'2k': { color: 26 },
				'1k': { color: 9 }
			}
		},
		uranus: {
			resolutions: ['4k', '2k', '1k'],
			textures: {
				color: { path: 'planets/uranus/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'4k': { color: 36 },
				'2k': { color: 11 },
				'1k': { color: 4 }
			}
		}
	},

	// =========================================================================
	// MOONS
	// =========================================================================
	moons: {
		// Earth
		luna: {
			parent: 'earth',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/luna/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 12829 },
				'4k': { color: 3147 },
				'2k': { color: 761 },
				'1k': { color: 197 }
			}
		},
		// Mars
		phobos: {
			parent: 'mars',
			resolutions: ['1k'],
			textures: {
				color: { path: 'moons/phobos/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'1k': { color: 197 }
			}
		},
		deimos: {
			parent: 'mars',
			resolutions: ['4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/deimos/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'4k': { color: 310 },
				'2k': { color: 119 },
				'1k': { color: 55 }
			}
		},
		// Jupiter
		io: {
			parent: 'jupiter',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/io/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 2239 },
				'4k': { color: 781 },
				'2k': { color: 281 },
				'1k': { color: 102 }
			}
		},
		europa: {
			parent: 'jupiter',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/europa/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 4281 },
				'4k': { color: 1177 },
				'2k': { color: 339 },
				'1k': { color: 98 }
			}
		},
		ganymede: {
			parent: 'jupiter',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/ganymede/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 3963 },
				'4k': { color: 1110 },
				'2k': { color: 291 },
				'1k': { color: 77 }
			}
		},
		callisto: {
			parent: 'jupiter',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/callisto/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 124 },
				'4k': { color: 417 },
				'2k': { color: 198 },
				'1k': { color: 96 }
			}
		},
		// Saturn
		titan: {
			parent: 'saturn',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/titan/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 5141 },
				'4k': { color: 1207 },
				'2k': { color: 320 },
				'1k': { color: 99 }
			}
		},
		enceladus: {
			parent: 'saturn',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/enceladus/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 2705 },
				'4k': { color: 1033 },
				'2k': { color: 467 },
				'1k': { color: 143 }
			}
		},
		mimas: {
			parent: 'saturn',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/mimas/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 536 },
				'4k': { color: 193 },
				'2k': { color: 82 },
				'1k': { color: 36 }
			}
		},
		dione: {
			parent: 'saturn',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/dione/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 3018 },
				'4k': { color: 1138 },
				'2k': { color: 210 },
				'1k': { color: 121 }
			}
		},
		rhea: {
			parent: 'saturn',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/rhea/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 205 },
				'4k': { color: 657 },
				'2k': { color: 331 },
				'1k': { color: 163 }
			}
		},
		iapetus: {
			parent: 'saturn',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/iapetus/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 2434 },
				'4k': { color: 940 },
				'2k': { color: 367 },
				'1k': { color: 117 }
			}
		},
		tethys: {
			parent: 'saturn',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/tethys/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 14216 },
				'4k': { color: 2607 },
				'2k': { color: 845 },
				'1k': { color: 231 }
			}
		},
		// Neptune
		triton: {
			parent: 'neptune',
			resolutions: ['8k', '4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/triton/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'8k': { color: 421 },
				'4k': { color: 179 },
				'2k': { color: 78 },
				'1k': { color: 35 }
			}
		},
		// Pluto
		charon: {
			parent: 'pluto',
			resolutions: ['4k', '2k', '1k'],
			textures: {
				color: { path: 'moons/charon/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'4k': { color: 48 },
				'2k': { color: 80 },
				'1k': { color: 38 }
			}
		}
	},

	// =========================================================================
	// DWARF PLANETS
	// =========================================================================
	dwarfPlanets: {
		ceres: {
			resolutions: ['4k', '2k', '1k'],
			textures: {
				color: { path: 'dwarf-planets/ceres/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'4k': { color: 3000 },
				'2k': { color: 828 },
				'1k': { color: 183 }
			}
		},
		eris: {
			resolutions: ['4k', '2k', '1k'],
			textures: {
				color: { path: 'dwarf-planets/eris/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'4k': { color: 2134 },
				'2k': { color: 759 },
				'1k': { color: 176 }
			}
		},
		haumea: {
			resolutions: ['4k', '2k', '1k'],
			textures: {
				color: { path: 'dwarf-planets/haumea/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'4k': { color: 1618 },
				'2k': { color: 654 },
				'1k': { color: 161 }
			}
		},
		makemake: {
			resolutions: ['4k', '2k', '1k'],
			textures: {
				color: { path: 'dwarf-planets/makemake/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'4k': { color: 2000 },
				'2k': { color: 769 },
				'1k': { color: 181 }
			}
		}
	},

	// =========================================================================
	// ASTEROIDS
	// =========================================================================
	asteroids: {
		asteroid1: {
			resolutions: ['2k', '1k'],
			textures: {
				color: { path: 'asteroids/asteroid1/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'2k': { color: 985 },
				'1k': { color: 196 }
			}
		},
		asteroid2: {
			resolutions: ['2k', '1k'],
			textures: {
				color: { path: 'asteroids/asteroid2/{res}/color.webp', type: 'color' }
			},
			sizes: {
				'2k': { color: 575 },
				'1k': { color: 147 }
			}
		}
	},

	// =========================================================================
	// SUN
	// =========================================================================
	sun: {
		resolutions: ['8k', '4k', '2k', '1k'],
		textures: {
			color: { path: 'sun/{res}/color.webp', type: 'color' }
		},
		sizes: {
			'8k': { color: 944 },
			'4k': { color: 864 },
			'2k': { color: 347 },
			'1k': { color: 135 }
		},
		lensflare: {
			flare0: { path: 'sun/lensflare/lensflare0.webp', size: 5 },
			flare0Alpha: { path: 'sun/lensflare/lensflare0_alpha.webp', size: 55 },
			flare1: { path: 'sun/lensflare/lensflare1.webp', size: 1 },
			flare2: { path: 'sun/lensflare/lensflare2.webp', size: 1 },
			flare3: { path: 'sun/lensflare/lensflare3.webp', size: 1 }
		}
	},

	// =========================================================================
	// SKYBOX
	// =========================================================================
	skybox: {
		milkyWay: {
			path: 'skybox/milky-way-4k.webp',
			size: 191
		}
	}
};

/**
 * Calculate total size for a quality tier
 */
export function calculateTierSize(tier: QualityTier): number {
	const res = qualityToResolution[tier];
	let totalKB = 0;

	// This would need to iterate through all entries and sum sizes
	// Implementation left for the actual usage
	return totalKB;
}

/**
 * Get texture path for a specific resolution
 */
export function getTexturePath(basePath: string, resolution: string): string {
	return `${TEXTURE_BASE_PATH}/${basePath.replace('{res}', resolution)}`;
}

/**
 * Priority loading order for initial scene
 * These are loaded first before others
 */
export const priorityTextures = [
	'skybox/milky-way-4k.webp',
	'planets/earth/1k/color.webp',
	'sun/1k/color.webp',
	'moons/luna/1k/color.webp'
];

/**
 * Textures to preload for journey (in order of visit)
 */
export const journeyPreloadOrder = [
	'earth',
	'luna',
	'mars',
	'phobos',
	'deimos',
	'jupiter',
	'io',
	'europa',
	'ganymede',
	'callisto',
	'saturn',
	'titan',
	'enceladus'
];
