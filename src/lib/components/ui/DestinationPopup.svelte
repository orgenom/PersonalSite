<script lang="ts">
	/**
	 * Destination Popup Component
	 * Shows details about custom destinations when clicked.
	 */
	import { fade, fly, scale } from 'svelte/transition';
	import { cubicOut } from 'svelte/easing';
	import { onMount } from 'svelte';
	import type { CustomDestination } from '$lib/types/solar-system';

	//#region Props
	interface Props {
		/** The destination to display */
		destination: CustomDestination;
		/** Callback when popup is closed */
		onClose: () => void;
		/** Optional screen position for popup (if tracked) */
		position?: { x: number; y: number } | null;
	}

	let { destination, onClose, position = null }: Props = $props();
	//#endregion

	//#region State
	let popupElement: HTMLDivElement | null = null;
	//#endregion

	//#region Derived
	// Type-specific styling
	const typeColors: Record<string, string> = {
		portal: '#8b5cf6',
		station: '#10b981',
		asteroid: '#6b7280',
		planet: '#3b82f6',
		moon: '#94a3b8'
	};

	const typeIcons: Record<string, string> = {
		portal: '\u29BE',     // Circled ring
		station: '\u2302',    // House (station)
		asteroid: '\u2738',   // Eight-pointed star
		planet: '\u25CF',     // Filled circle
		moon: '\u263E'        // Moon symbol
	};

	const destinationColor = $derived(typeColors[destination.type] || '#ffffff');
	const destinationIcon = $derived(typeIcons[destination.type] || '\u2022');
	//#endregion

	//#region Lifecycle
	onMount(() => {
		// Close on Escape key
		const handleKeyDown = (e: KeyboardEvent) => {
			if (e.key === 'Escape') {
				onClose();
			}
		};

		// Close on click outside
		const handleClickOutside = (e: MouseEvent) => {
			if (popupElement && !popupElement.contains(e.target as Node)) {
				onClose();
			}
		};

		document.addEventListener('keydown', handleKeyDown);
		// Small delay to prevent immediate close from the click that opened it
		setTimeout(() => {
			document.addEventListener('click', handleClickOutside);
		}, 100);

		// Focus the popup for accessibility
		popupElement?.focus();

		return () => {
			document.removeEventListener('keydown', handleKeyDown);
			document.removeEventListener('click', handleClickOutside);
		};
	});
	//#endregion

	//#region Handlers
	function handleLinkClick() {
		if (destination.content.url) {
			window.open(destination.content.url, '_blank', 'noopener,noreferrer');
		} else if (destination.content.route) {
			// For internal routes, we'd use goto() in a real implementation
			window.location.href = destination.content.route;
		}
	}
	//#endregion
</script>

<!-- Backdrop -->
<div class="popup-backdrop" transition:fade={{ duration: 200 }}>
	<!-- Popup container -->
	<div
		bind:this={popupElement}
		class="popup-container"
		style="--accent-color: {destinationColor}"
		transition:scale={{ start: 0.95, duration: 300, easing: cubicOut }}
		role="dialog"
		aria-labelledby="popup-title"
		aria-describedby="popup-description"
		tabindex="-1"
	>
		<!-- Close button -->
		<button
			class="close-btn"
			onclick={onClose}
			aria-label="Close popup"
		>
			&times;
		</button>

		<!-- Header -->
		<header class="popup-header">
			<span class="type-icon">{destinationIcon}</span>
			<div class="header-text">
				<span class="type-label">{destination.type}</span>
				<h2 id="popup-title" class="destination-name">{destination.name}</h2>
			</div>
		</header>

		<!-- Content -->
		<div class="popup-content">
			<h3 class="content-title">{destination.content.title}</h3>

			{#if destination.content.description}
				<p id="popup-description" class="content-description">
					{destination.content.description}
				</p>
			{/if}

			<!-- Content type badge -->
			<div class="content-type-badge">
				{destination.content.type}
			</div>
		</div>

		<!-- Actions -->
		<footer class="popup-actions">
			{#if destination.content.url || destination.content.route}
				<button
					class="action-btn primary"
					onclick={handleLinkClick}
				>
					{#if destination.content.type === 'link'}
						Visit Link
					{:else if destination.content.type === 'project'}
						View Project
					{:else if destination.content.type === 'blog'}
						Read Article
					{:else}
						Explore
					{/if}
					<span class="arrow">&rarr;</span>
				</button>
			{/if}

			<button
				class="action-btn secondary"
				onclick={onClose}
			>
				Close
			</button>
		</footer>
	</div>
</div>

<style>
	.popup-backdrop {
		position: fixed;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		background: rgba(0, 0, 0, 0.6);
		backdrop-filter: blur(4px);
		-webkit-backdrop-filter: blur(4px);
		z-index: 1000;
		padding: 1rem;
	}

	.popup-container {
		position: relative;
		max-width: 400px;
		width: 100%;
		background: rgba(15, 15, 20, 0.95);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: 1rem;
		box-shadow:
			0 25px 50px -12px rgba(0, 0, 0, 0.5),
			0 0 0 1px rgba(255, 255, 255, 0.05),
			0 0 30px -5px var(--accent-color);
		overflow: hidden;
		outline: none;
	}

	/* Close button */
	.close-btn {
		position: absolute;
		top: 1rem;
		right: 1rem;
		width: 32px;
		height: 32px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: rgba(255, 255, 255, 0.05);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: 50%;
		color: rgba(255, 255, 255, 0.6);
		font-size: 1.25rem;
		cursor: pointer;
		transition: all 0.2s ease;
		z-index: 1;
	}

	.close-btn:hover {
		background: rgba(255, 255, 255, 0.1);
		color: #fff;
	}

	.close-btn:focus {
		outline: 2px solid var(--accent-color);
		outline-offset: 2px;
	}

	/* Header */
	.popup-header {
		display: flex;
		align-items: center;
		gap: 1rem;
		padding: 1.5rem;
		background: linear-gradient(
			135deg,
			rgba(255, 255, 255, 0.05) 0%,
			transparent 100%
		);
		border-bottom: 1px solid rgba(255, 255, 255, 0.05);
	}

	.type-icon {
		width: 48px;
		height: 48px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: var(--accent-color);
		color: #000;
		font-size: 1.5rem;
		border-radius: 50%;
	}

	.header-text {
		flex: 1;
	}

	.type-label {
		display: block;
		font-size: 0.7rem;
		color: var(--accent-color);
		text-transform: uppercase;
		letter-spacing: 0.1em;
		margin-bottom: 0.25rem;
	}

	.destination-name {
		margin: 0;
		font-size: 1.25rem;
		font-weight: 600;
		color: #fff;
	}

	/* Content */
	.popup-content {
		padding: 1.5rem;
	}

	.content-title {
		margin: 0 0 0.75rem;
		font-size: 1rem;
		font-weight: 600;
		color: rgba(255, 255, 255, 0.95);
	}

	.content-description {
		margin: 0 0 1rem;
		font-size: 0.9rem;
		line-height: 1.6;
		color: rgba(255, 255, 255, 0.7);
	}

	.content-type-badge {
		display: inline-block;
		padding: 0.25rem 0.75rem;
		background: rgba(255, 255, 255, 0.05);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: 1rem;
		font-size: 0.7rem;
		color: rgba(255, 255, 255, 0.5);
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	/* Actions */
	.popup-actions {
		display: flex;
		gap: 0.75rem;
		padding: 1.25rem 1.5rem;
		border-top: 1px solid rgba(255, 255, 255, 0.05);
		background: rgba(0, 0, 0, 0.3);
	}

	.action-btn {
		flex: 1;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		padding: 0.75rem 1rem;
		border-radius: 0.5rem;
		font-size: 0.85rem;
		font-weight: 500;
		cursor: pointer;
		transition: all 0.2s ease;
	}

	.action-btn.primary {
		background: var(--accent-color);
		color: #000;
		border: none;
	}

	.action-btn.primary:hover {
		filter: brightness(1.1);
		transform: translateY(-1px);
	}

	.action-btn.primary .arrow {
		transition: transform 0.2s ease;
	}

	.action-btn.primary:hover .arrow {
		transform: translateX(3px);
	}

	.action-btn.secondary {
		background: transparent;
		color: rgba(255, 255, 255, 0.7);
		border: 1px solid rgba(255, 255, 255, 0.2);
	}

	.action-btn.secondary:hover {
		background: rgba(255, 255, 255, 0.05);
		color: #fff;
	}

	.action-btn:focus {
		outline: 2px solid var(--accent-color);
		outline-offset: 2px;
	}

	/* Mobile responsive */
	@media (max-width: 480px) {
		.popup-container {
			max-width: 100%;
			margin: 0.5rem;
		}

		.popup-header {
			padding: 1.25rem;
		}

		.popup-content {
			padding: 1.25rem;
		}

		.popup-actions {
			flex-direction: column;
			padding: 1rem 1.25rem;
		}
	}
</style>
