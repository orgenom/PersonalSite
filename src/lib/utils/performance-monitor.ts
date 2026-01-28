/**
 * Runtime performance monitoring and adaptive quality system.
 * Measures actual FPS and adjusts quality dynamically instead of guessing from hardware.
 */

import type { DeviceProfile, DeviceTier, TextureResolution } from '$lib/types/solar-system';

//#region Types

export interface PerformanceMetrics {
	/** Current frames per second */
	fps: number;
	/** Average frame time in ms */
	frameTime: number;
	/** Frame time variance (jitter) */
	frameTimeVariance: number;
	/** Whether performance is currently stable */
	isStable: boolean;
	/** Number of dropped frames in last second */
	droppedFrames: number;
}

export interface AdaptiveQualityState {
	/** Current quality profile */
	profile: DeviceProfile;
	/** Current performance metrics */
	metrics: PerformanceMetrics;
	/** Whether the renderer is currently active */
	isActive: boolean;
	/** Whether the page is visible */
	isPageVisible: boolean;
	/** Whether the canvas is in viewport */
	isInViewport: boolean;
}

interface QualityThresholds {
	/** FPS below this triggers quality decrease */
	decreaseBelow: number;
	/** FPS above this allows quality increase */
	increaseAbove: number;
	/** Minimum time between quality changes (ms) */
	cooldownMs: number;
	/** Number of stable frames before allowing increase */
	stableFramesRequired: number;
}

//#endregion

//#region Quality Presets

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
		antialiasing: false,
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

const DEFAULT_THRESHOLDS: QualityThresholds = {
	decreaseBelow: 28, // Drop quality if FPS falls below 28 (targeting 30fps minimum)
	increaseAbove: 58, // Consider increasing if FPS is consistently above 58 (targeting 60fps)
	cooldownMs: 2000, // Wait 2 seconds between quality changes
	stableFramesRequired: 90 // ~1.5 seconds of stable frames at 60fps before upgrading
};

//#endregion

//#region Performance Monitor Class

/**
 * Monitors rendering performance and provides adaptive quality control.
 */
export class PerformanceMonitor {
	// Frame timing
	private frameTimes: number[] = [];
	private lastFrameTime = 0;
	private frameCount = 0;
	private droppedFrameCount = 0;

	// Quality state
	private currentTier: DeviceTier = 'medium';
	private lastQualityChangeTime = 0;
	private stableFrameCount = 0;

	// Activity state
	private _isActive = true;
	private _isPageVisible = true;
	private _isInViewport = true;

	// Configuration
	private thresholds: QualityThresholds;
	private maxFrameSamples = 60; // 1 second of samples at 60fps
	private targetFrameTime = 1000 / 60; // 16.67ms for 60fps

	// Callbacks
	private onQualityChange?: (profile: DeviceProfile) => void;
	private onActiveChange?: (isActive: boolean) => void;

	constructor(options?: {
		initialTier?: DeviceTier;
		thresholds?: Partial<QualityThresholds>;
		onQualityChange?: (profile: DeviceProfile) => void;
		onActiveChange?: (isActive: boolean) => void;
	}) {
		this.currentTier = options?.initialTier ?? 'medium';
		this.thresholds = { ...DEFAULT_THRESHOLDS, ...options?.thresholds };
		this.onQualityChange = options?.onQualityChange;
		this.onActiveChange = options?.onActiveChange;
	}

	/**
	 * Call this at the start of each frame.
	 * Returns whether rendering should proceed.
	 */
	beginFrame(): boolean {
		const now = performance.now();

		// Skip if not active
		if (!this.shouldRender()) {
			return false;
		}

		// Calculate frame time
		if (this.lastFrameTime > 0) {
			const frameTime = now - this.lastFrameTime;
			this.recordFrameTime(frameTime);
		}

		this.lastFrameTime = now;
		this.frameCount++;

		return true;
	}

	/**
	 * Call this at the end of each frame to check for quality adjustments.
	 */
	endFrame(): void {
		// Check if we should adjust quality
		if (this.frameTimes.length >= this.maxFrameSamples) {
			this.evaluateQuality();
		}
	}

	/**
	 * Records a frame time sample.
	 */
	private recordFrameTime(frameTime: number): void {
		this.frameTimes.push(frameTime);

		// Keep only recent samples
		if (this.frameTimes.length > this.maxFrameSamples) {
			this.frameTimes.shift();
		}

		// Track dropped frames (>50% over target)
		if (frameTime > this.targetFrameTime * 1.5) {
			this.droppedFrameCount++;
			this.stableFrameCount = 0;
		} else {
			this.stableFrameCount++;
		}
	}

	/**
	 * Evaluates current performance and adjusts quality if needed.
	 */
	private evaluateQuality(): void {
		const metrics = this.getMetrics();
		const now = performance.now();

		// Respect cooldown period
		if (now - this.lastQualityChangeTime < this.thresholds.cooldownMs) {
			return;
		}

		// Decrease quality if FPS is too low
		if (metrics.fps < this.thresholds.decreaseBelow) {
			this.decreaseQuality();
			return;
		}

		// Increase quality if FPS is high and stable
		if (
			metrics.fps > this.thresholds.increaseAbove &&
			metrics.isStable &&
			this.stableFrameCount >= this.thresholds.stableFramesRequired
		) {
			this.increaseQuality();
		}
	}

	/**
	 * Decreases quality by one tier.
	 */
	private decreaseQuality(): void {
		const tiers: DeviceTier[] = ['high', 'medium', 'low'];
		const currentIndex = tiers.indexOf(this.currentTier);

		if (currentIndex < tiers.length - 1) {
			this.currentTier = tiers[currentIndex + 1];
			this.lastQualityChangeTime = performance.now();
			this.stableFrameCount = 0;
			this.notifyQualityChange();
			console.log(`[PerformanceMonitor] Quality decreased to: ${this.currentTier}`);
		}
	}

	/**
	 * Increases quality by one tier.
	 */
	private increaseQuality(): void {
		const tiers: DeviceTier[] = ['high', 'medium', 'low'];
		const currentIndex = tiers.indexOf(this.currentTier);

		if (currentIndex > 0) {
			this.currentTier = tiers[currentIndex - 1];
			this.lastQualityChangeTime = performance.now();
			this.stableFrameCount = 0;
			this.notifyQualityChange();
			console.log(`[PerformanceMonitor] Quality increased to: ${this.currentTier}`);
		}
	}

	/**
	 * Notifies listeners of quality change.
	 */
	private notifyQualityChange(): void {
		this.onQualityChange?.(this.getProfile());
	}

	/**
	 * Gets current performance metrics.
	 */
	getMetrics(): PerformanceMetrics {
		if (this.frameTimes.length === 0) {
			return {
				fps: 60,
				frameTime: 16.67,
				frameTimeVariance: 0,
				isStable: true,
				droppedFrames: 0
			};
		}

		const avgFrameTime =
			this.frameTimes.reduce((a, b) => a + b, 0) / this.frameTimes.length;
		const fps = 1000 / avgFrameTime;

		// Calculate variance
		const variance =
			this.frameTimes.reduce((sum, ft) => sum + Math.pow(ft - avgFrameTime, 2), 0) /
			this.frameTimes.length;

		// Stable if variance is low (< 25% of target frame time squared)
		const isStable = variance < Math.pow(this.targetFrameTime * 0.25, 2);

		return {
			fps: Math.round(fps * 10) / 10,
			frameTime: Math.round(avgFrameTime * 100) / 100,
			frameTimeVariance: Math.round(variance * 100) / 100,
			isStable,
			droppedFrames: this.droppedFrameCount
		};
	}

	/**
	 * Gets the current quality profile.
	 */
	getProfile(): DeviceProfile {
		const prefersReducedMotion =
			typeof window !== 'undefined' &&
			window.matchMedia('(prefers-reduced-motion: reduce)').matches;

		const isMobile =
			typeof navigator !== 'undefined' &&
			/Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);

		const preset = QUALITY_PRESETS[this.currentTier];

		return {
			...preset,
			prefersReducedMotion,
			isMobile,
			// Disable some effects if reduced motion is preferred
			...(prefersReducedMotion && {
				bloomEnabled: false,
				lensFlareEnabled: false
			})
		};
	}

	/**
	 * Gets current tier.
	 */
	getTier(): DeviceTier {
		return this.currentTier;
	}

	/**
	 * Manually sets the quality tier.
	 */
	setTier(tier: DeviceTier): void {
		if (this.currentTier !== tier) {
			this.currentTier = tier;
			this.lastQualityChangeTime = performance.now();
			this.notifyQualityChange();
		}
	}

	/**
	 * Whether rendering should proceed.
	 */
	shouldRender(): boolean {
		return this._isActive && this._isPageVisible && this._isInViewport;
	}

	/**
	 * Sets page visibility state.
	 */
	setPageVisible(visible: boolean): void {
		if (this._isPageVisible !== visible) {
			this._isPageVisible = visible;
			this.updateActiveState();

			if (visible) {
				// Reset frame timing when becoming visible
				this.lastFrameTime = 0;
				this.frameTimes = [];
			}
		}
	}

	/**
	 * Sets viewport visibility state.
	 */
	setInViewport(inViewport: boolean): void {
		if (this._isInViewport !== inViewport) {
			this._isInViewport = inViewport;
			this.updateActiveState();
		}
	}

	/**
	 * Manually pause/resume rendering.
	 */
	setActive(active: boolean): void {
		if (this._isActive !== active) {
			this._isActive = active;
			this.updateActiveState();
		}
	}

	/**
	 * Updates and notifies active state.
	 */
	private updateActiveState(): void {
		const shouldBeActive = this.shouldRender();
		this.onActiveChange?.(shouldBeActive);

		if (!shouldBeActive) {
			// Reset dropped frame count when pausing
			this.droppedFrameCount = 0;
		}
	}

	/**
	 * Resets all metrics (useful after major scene changes).
	 */
	reset(): void {
		this.frameTimes = [];
		this.lastFrameTime = 0;
		this.frameCount = 0;
		this.droppedFrameCount = 0;
		this.stableFrameCount = 0;
	}

	/**
	 * Gets full adaptive quality state.
	 */
	getState(): AdaptiveQualityState {
		return {
			profile: this.getProfile(),
			metrics: this.getMetrics(),
			isActive: this._isActive,
			isPageVisible: this._isPageVisible,
			isInViewport: this._isInViewport
		};
	}
}

//#endregion

//#region Svelte Store Factory

/**
 * Creates a reactive performance monitor for use in Svelte components.
 */
export function createPerformanceStore(options?: {
	initialTier?: DeviceTier;
	thresholds?: Partial<QualityThresholds>;
}) {
	let profile = $state<DeviceProfile>(QUALITY_PRESETS.medium as DeviceProfile);
	let metrics = $state<PerformanceMetrics>({
		fps: 60,
		frameTime: 16.67,
		frameTimeVariance: 0,
		isStable: true,
		droppedFrames: 0
	});
	let isActive = $state(true);

	const monitor = new PerformanceMonitor({
		initialTier: options?.initialTier,
		thresholds: options?.thresholds,
		onQualityChange: (newProfile) => {
			profile = newProfile;
		},
		onActiveChange: (active) => {
			isActive = active;
		}
	});

	// Initialize profile
	profile = monitor.getProfile();

	return {
		get profile() {
			return profile;
		},
		get metrics() {
			return metrics;
		},
		get isActive() {
			return isActive;
		},
		get tier() {
			return monitor.getTier();
		},

		/** Call at start of each render frame */
		beginFrame: () => monitor.beginFrame(),

		/** Call at end of each render frame */
		endFrame: () => {
			monitor.endFrame();
			metrics = monitor.getMetrics();
		},

		/** Update page visibility */
		setPageVisible: (visible: boolean) => monitor.setPageVisible(visible),

		/** Update viewport visibility */
		setInViewport: (inViewport: boolean) => monitor.setInViewport(inViewport),

		/** Manually pause/resume */
		setActive: (active: boolean) => monitor.setActive(active),

		/** Manually set quality tier */
		setTier: (tier: DeviceTier) => {
			monitor.setTier(tier);
			profile = monitor.getProfile();
		},

		/** Reset metrics after scene changes */
		reset: () => monitor.reset(),

		/** Get the underlying monitor instance */
		getMonitor: () => monitor
	};
}

//#endregion

//#region Helper Functions

/**
 * Gets texture path for a given resolution.
 */
export function getTexturePath(
	planet: string,
	mapType: 'color' | 'normal' | 'specular' | 'clouds' | 'night',
	resolution: TextureResolution
): string {
	return `/textures/planets/${planet}/${resolution}/${mapType}.webp`;
}

/**
 * Gets moon texture path.
 */
export function getMoonTexturePath(moonId: string, resolution: TextureResolution): string {
	return `/textures/moons/${moonId}/${resolution}/color.webp`;
}

//#endregion
