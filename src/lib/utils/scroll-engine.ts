/**
 * Scroll Engine - Smooth scrolling with Lenis and GSAP ScrollTrigger integration.
 *
 * Provides buttery-smooth scroll-driven animations for the 3D solar system journey.
 */

import Lenis from 'lenis';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { journey } from '$lib/stores/journey.svelte';
import { DEFAULT_JOURNEY_ROUTE, getScrollProgressForStop } from '$lib/data/journey-route';
import type { JourneyStop } from '$lib/types/solar-system';

//#region Types

export interface ScrollEngineOptions {
	/** Container element for scroll tracking (defaults to document) */
	container?: HTMLElement | null;
	/** Journey container element ID for ScrollTrigger */
	journeyContainerId?: string;
	/** Enable smooth scrolling (can be disabled for reduced motion) */
	smoothScrolling?: boolean;
	/** Lenis lerp value (0-1, higher = snappier) */
	lerp?: number;
	/** Enable smooth wheel scrolling */
	smoothWheel?: boolean;
	/** Enable smooth touch scrolling */
	smoothTouch?: boolean;
	/** Touch scroll multiplier */
	touchMultiplier?: number;
	/** ScrollTrigger scrub value (smooth catch-up) */
	scrub?: number | boolean;
	/** Enable snap points at planet landings */
	snapEnabled?: boolean;
	/** Callback when scroll progress changes */
	onProgress?: (progress: number) => void;
	/** Callback when scroll engine is ready */
	onReady?: () => void;
}

export interface ScrollEngineState {
	/** Current scroll progress (0-1) */
	progress: number;
	/** Whether scroll engine is initialized */
	isInitialized: boolean;
	/** Whether smooth scrolling is enabled */
	isSmoothEnabled: boolean;
	/** Whether user prefers reduced motion */
	prefersReducedMotion: boolean;
	/** Lenis instance (if smooth scrolling enabled) */
	lenis: Lenis | null;
}

//#endregion

//#region Globals

// Register GSAP plugins
gsap.registerPlugin(ScrollTrigger);

let lenisInstance: Lenis | null = null;
let scrollTriggerInstance: ScrollTrigger | null = null;
let rafId: number | null = null;
let isInitialized = false;

//#endregion

//#region Accessibility

/**
 * Detects if user prefers reduced motion.
 */
export function prefersReducedMotion(): boolean {
	if (typeof window === 'undefined') return false;
	return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Creates a media query listener for reduced motion changes.
 */
function createReducedMotionListener(callback: (prefersReduced: boolean) => void): () => void {
	if (typeof window === 'undefined') return () => {};

	const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');

	const handler = (e: MediaQueryListEvent) => {
		callback(e.matches);
	};

	mediaQuery.addEventListener('change', handler);
	return () => mediaQuery.removeEventListener('change', handler);
}

//#endregion

//#region Snap Points

/**
 * Generates snap points for planet landing positions.
 */
function generateSnapPoints(route: JourneyStop[]): number[] {
	const snapPoints: number[] = [];

	for (let i = 0; i < route.length; i++) {
		// Snap to the "landed" position at the start of each stop
		snapPoints.push(route[i].scrollStart);
	}

	// Add final position
	snapPoints.push(1);

	return snapPoints;
}

let snapPoints: number[] = [];
let isSnapping = false;
let snapCheckInterval: ReturnType<typeof setInterval> | null = null;
let lastScrollTime = 0;
const SNAP_IDLE_THRESHOLD = 150; // ms of no scrolling before snap triggers
const SNAP_PROXIMITY_THRESHOLD = 0.08; // How close to a snap point to trigger snap

/**
 * Finds the nearest snap point to the given progress.
 */
function findNearestSnapPoint(progress: number): number | null {
	if (snapPoints.length === 0) return null;

	let nearestPoint = snapPoints[0];
	let nearestDistance = Math.abs(progress - nearestPoint);

	for (const point of snapPoints) {
		const distance = Math.abs(progress - point);
		if (distance < nearestDistance) {
			nearestDistance = distance;
			nearestPoint = point;
		}
	}

	// Only return if within threshold
	if (nearestDistance <= SNAP_PROXIMITY_THRESHOLD) {
		return nearestPoint;
	}
	return null;
}

/**
 * Starts monitoring for snap opportunities.
 * Works with Lenis by detecting scroll idle and using Lenis.scrollTo.
 */
function startSnapMonitoring(): void {
	if (snapCheckInterval) return;

	snapCheckInterval = setInterval(() => {
		if (isSnapping || !lenisInstance) return;

		const now = Date.now();
		const idleTime = now - lastScrollTime;

		// Only snap if user has stopped scrolling
		if (idleTime > SNAP_IDLE_THRESHOLD) {
			const currentProgress = journey.scrollProgress;
			const snapTarget = findNearestSnapPoint(currentProgress);

			if (snapTarget !== null && Math.abs(currentProgress - snapTarget) > 0.001) {
				isSnapping = true;
				scrollToProgress(snapTarget);

				// Reset snapping flag after animation
				setTimeout(() => {
					isSnapping = false;
				}, 800);
			}
		}
	}, 50);
}

/**
 * Stops snap monitoring.
 */
function stopSnapMonitoring(): void {
	if (snapCheckInterval) {
		clearInterval(snapCheckInterval);
		snapCheckInterval = null;
	}
}

/**
 * Updates the last scroll time (called from scroll events).
 */
function updateScrollTime(): void {
	lastScrollTime = Date.now();
}

//#endregion

//#region Keyboard Navigation

let keyboardCleanup: (() => void) | null = null;

/**
 * Sets up keyboard navigation for arrow keys.
 */
function setupKeyboardNavigation(route: JourneyStop[]): () => void {
	if (typeof window === 'undefined') return () => {};

	const handleKeyDown = (e: KeyboardEvent) => {
		// Don't intercept if user is typing in an input
		if (
			e.target instanceof HTMLInputElement ||
			e.target instanceof HTMLTextAreaElement ||
			e.target instanceof HTMLSelectElement
		) {
			return;
		}

		const currentProgress = journey.scrollProgress;
		let targetProgress: number | null = null;

		switch (e.key) {
			case 'ArrowDown':
			case 'ArrowRight':
			case 'PageDown':
				// Go to next stop
				e.preventDefault();
				const nextStopIdx = route.findIndex((stop) => stop.scrollStart > currentProgress);
				if (nextStopIdx !== -1) {
					targetProgress = route[nextStopIdx].scrollStart;
				} else {
					targetProgress = 1;
				}
				break;

			case 'ArrowUp':
			case 'ArrowLeft':
			case 'PageUp':
				// Go to previous stop
				e.preventDefault();
				const prevStops = route.filter((stop) => stop.scrollStart < currentProgress - 0.01);
				if (prevStops.length > 0) {
					targetProgress = prevStops[prevStops.length - 1].scrollStart;
				} else {
					targetProgress = 0;
				}
				break;

			case 'Home':
				e.preventDefault();
				targetProgress = 0;
				break;

			case 'End':
				e.preventDefault();
				targetProgress = 1;
				break;
		}

		if (targetProgress !== null) {
			scrollToProgress(targetProgress);
		}
	};

	window.addEventListener('keydown', handleKeyDown);
	return () => window.removeEventListener('keydown', handleKeyDown);
}

//#endregion

//#region Scroll Control

/**
 * Scrolls to a specific progress value (0-1).
 */
export function scrollToProgress(progress: number, instant = false): void {
	if (typeof window === 'undefined') return;

	const scrollHeight = document.documentElement.scrollHeight - window.innerHeight;
	const targetY = progress * scrollHeight;

	if (lenisInstance && !instant) {
		lenisInstance.scrollTo(targetY, { duration: 1.2 });
	} else {
		window.scrollTo({
			top: targetY,
			behavior: instant ? 'instant' : 'smooth'
		});
	}
}

/**
 * Scrolls to a specific journey stop.
 */
export function scrollToStop(stopIndex: number, instant = false): void {
	const progress = getScrollProgressForStop(stopIndex);
	scrollToProgress(progress, instant);
}

/**
 * Scrolls to next stop in the journey.
 */
export function scrollToNextStop(): void {
	const currentIdx = journey.currentStopIndex;
	if (currentIdx < journey.journeyRoute.length - 1) {
		scrollToStop(currentIdx + 1);
	}
}

/**
 * Scrolls to previous stop in the journey.
 */
export function scrollToPrevStop(): void {
	const currentIdx = journey.currentStopIndex;
	if (currentIdx > 0) {
		scrollToStop(currentIdx - 1);
	}
}

//#endregion

//#region Core Engine

/**
 * Creates and initializes the scroll engine.
 */
export function createScrollEngine(options: ScrollEngineOptions = {}): ScrollEngineState {
	const {
		journeyContainerId = 'journey-container',
		smoothScrolling = !prefersReducedMotion(),
		lerp = 0.1,
		smoothWheel = true,
		smoothTouch = true,
		touchMultiplier = 2,
		scrub = 1.5,
		snapEnabled = false,
		onProgress,
		onReady
	} = options;

	// State
	const state: ScrollEngineState = {
		progress: 0,
		isInitialized: false,
		isSmoothEnabled: smoothScrolling,
		prefersReducedMotion: prefersReducedMotion(),
		lenis: null
	};

	// Don't run on server
	if (typeof window === 'undefined') {
		return state;
	}

	// Clean up any existing instance
	destroyScrollEngine();

	// Initialize Lenis for smooth scrolling
	if (smoothScrolling) {
		lenisInstance = new Lenis({
			lerp,
			smoothWheel,
			touchMultiplier,
			syncTouch: smoothTouch,
			infinite: false
		});

		state.lenis = lenisInstance;

		// Sync Lenis with GSAP's ticker
		gsap.ticker.add((time) => {
			lenisInstance?.raf(time * 1000);
		});

		// Disable Lenis's internal RAF loop since we're using GSAP
		gsap.ticker.lagSmoothing(0);
	}

	// Create ScrollTrigger for journey container
	// We need to wait for the container to exist
	const setupScrollTrigger = () => {
		const container = document.getElementById(journeyContainerId);

		if (!container) {
			console.warn(`ScrollEngine: Container #${journeyContainerId} not found`);
			// Still set up basic scroll tracking
			setupBasicScrollTracking();
			return;
		}

		// Initialize snap points if enabled
		if (snapEnabled) {
			snapPoints = generateSnapPoints(DEFAULT_JOURNEY_ROUTE);
			startSnapMonitoring();
		}

		scrollTriggerInstance = ScrollTrigger.create({
			trigger: container,
			start: 'top top',
			end: 'bottom bottom',
			scrub: scrub,
			onUpdate: (self) => {
				const progress = self.progress;
				state.progress = progress;
				journey.scrollProgress = progress;
				onProgress?.(progress);
				// Track scroll activity for snap detection
				if (snapEnabled) {
					updateScrollTime();
				}
			}
		});

		// Mark as initialized
		state.isInitialized = true;
		isInitialized = true;
		onReady?.();
	};

	// Basic scroll tracking fallback
	const setupBasicScrollTracking = () => {
		const handleScroll = () => {
			const scrollHeight = document.documentElement.scrollHeight - window.innerHeight;
			const progress = scrollHeight > 0 ? window.scrollY / scrollHeight : 0;
			state.progress = Math.max(0, Math.min(1, progress));
			journey.scrollProgress = state.progress;
			onProgress?.(state.progress);
		};

		window.addEventListener('scroll', handleScroll, { passive: true });

		// Initial update
		handleScroll();

		state.isInitialized = true;
		isInitialized = true;
		onReady?.();
	};

	// Set up keyboard navigation
	keyboardCleanup = setupKeyboardNavigation(DEFAULT_JOURNEY_ROUTE);

	// Listen for reduced motion preference changes
	const reducedMotionCleanup = createReducedMotionListener((prefersReduced) => {
		state.prefersReducedMotion = prefersReduced;
		state.isSmoothEnabled = !prefersReduced;

		// Disable/enable Lenis based on preference
		if (lenisInstance) {
			if (prefersReduced) {
				lenisInstance.destroy();
				lenisInstance = null;
				state.lenis = null;
			}
		} else if (!prefersReduced && smoothScrolling) {
			// Re-create Lenis if motion is now allowed
			lenisInstance = new Lenis({
				lerp,
				smoothWheel,
				touchMultiplier,
				syncTouch: smoothTouch,
				infinite: false
			});
			state.lenis = lenisInstance;
		}
	});

	// Try to set up ScrollTrigger immediately, or wait for DOM
	if (document.readyState === 'complete') {
		setupScrollTrigger();
	} else {
		window.addEventListener('load', setupScrollTrigger, { once: true });
	}

	return state;
}

/**
 * Destroys the scroll engine and cleans up resources.
 */
export function destroyScrollEngine(): void {
	// Clean up snap monitoring
	stopSnapMonitoring();
	snapPoints = [];

	// Clean up Lenis
	if (lenisInstance) {
		lenisInstance.destroy();
		lenisInstance = null;
	}

	// Clean up ScrollTrigger
	if (scrollTriggerInstance) {
		scrollTriggerInstance.kill();
		scrollTriggerInstance = null;
	}

	// Clean up RAF
	if (rafId !== null) {
		cancelAnimationFrame(rafId);
		rafId = null;
	}

	// Clean up keyboard navigation
	if (keyboardCleanup) {
		keyboardCleanup();
		keyboardCleanup = null;
	}

	// Kill all ScrollTriggers
	ScrollTrigger.killAll();

	isInitialized = false;
}

/**
 * Returns whether the scroll engine is initialized.
 */
export function isScrollEngineInitialized(): boolean {
	return isInitialized;
}

/**
 * Gets the Lenis instance if available.
 */
export function getLenis(): Lenis | null {
	return lenisInstance;
}

/**
 * Pauses/resumes the scroll engine.
 */
export function setScrollEngineActive(active: boolean): void {
	if (lenisInstance) {
		if (active) {
			lenisInstance.start();
		} else {
			lenisInstance.stop();
		}
	}
}

//#endregion

//#region Mobile Touch Handling

/**
 * Prevents pull-to-refresh on mobile.
 */
export function preventPullToRefresh(): () => void {
	if (typeof window === 'undefined') return () => {};

	let lastY = 0;

	const handleTouchStart = (e: TouchEvent) => {
		lastY = e.touches[0].clientY;
	};

	const handleTouchMove = (e: TouchEvent) => {
		const currentY = e.touches[0].clientY;
		const scrollTop = window.scrollY;

		// Prevent pull-to-refresh when at top and pulling down
		if (scrollTop === 0 && currentY > lastY) {
			e.preventDefault();
		}
	};

	document.addEventListener('touchstart', handleTouchStart, { passive: true });
	document.addEventListener('touchmove', handleTouchMove, { passive: false });

	return () => {
		document.removeEventListener('touchstart', handleTouchStart);
		document.removeEventListener('touchmove', handleTouchMove);
	};
}

/**
 * Prevents overscroll bounce on iOS.
 */
export function preventOverscroll(): () => void {
	if (typeof document === 'undefined') return () => {};

	// Add CSS to prevent overscroll
	const style = document.createElement('style');
	style.id = 'prevent-overscroll';
	style.textContent = `
		html, body {
			overscroll-behavior: none;
		}
	`;
	document.head.appendChild(style);

	return () => {
		const existingStyle = document.getElementById('prevent-overscroll');
		if (existingStyle) {
			existingStyle.remove();
		}
	};
}

//#endregion

//#region Exports

export {
	ScrollTrigger,
	gsap
};

//#endregion
