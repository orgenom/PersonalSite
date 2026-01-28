<script lang="ts">
	/**
	 * Contact Section - Displayed when landed on Saturn.
	 * Provides contact information and social links.
	 */
	import { fade, fly } from 'svelte/transition';
	import { cubicOut } from 'svelte/easing';

	//#region Props
	interface Props {
		/** Whether this section is visible */
		visible: boolean;
	}

	let { visible }: Props = $props();
	//#endregion

	//#region Placeholder Social Links
	// Placeholder data - will be replaced with real content in Phase 13
	const socialLinks = [
		{ name: 'GitHub', url: 'https://github.com', icon: 'github' },
		{ name: 'LinkedIn', url: 'https://linkedin.com', icon: 'linkedin' },
		{ name: 'Twitter', url: 'https://twitter.com', icon: 'twitter' },
		{ name: 'Email', url: 'mailto:hello@example.com', icon: 'email' }
	];
	//#endregion
</script>

{#if visible}
	<section
		class="contact-section"
		transition:fade={{ duration: 400, easing: cubicOut }}
		aria-label="Contact"
	>
		<div class="content-panel" transition:fly={{ y: 30, duration: 500, delay: 100, easing: cubicOut }}>
			<div class="section-badge">
				<span class="planet-indicator saturn"></span>
				<span class="location">Saturn</span>
			</div>

			<h1 class="section-title">Let's Connect</h1>

			<p class="section-intro">
				Thanks for exploring! I'm always open to discussing new projects,
				creative ideas, or opportunities to be part of your vision.
			</p>

			<div class="contact-methods">
				<a href="mailto:hello@example.com" class="primary-cta">
					<span class="cta-icon">&#9993;</span>
					<span>Send me an email</span>
				</a>

				<div class="social-links">
					{#each socialLinks as link, i}
						<a
							href={link.url}
							class="social-link"
							target="_blank"
							rel="noopener noreferrer"
							transition:fly={{ y: 10, duration: 300, delay: 200 + i * 50, easing: cubicOut }}
						>
							<span class="social-icon" data-icon={link.icon}></span>
							<span class="social-name">{link.name}</span>
						</a>
					{/each}
				</div>
			</div>

			<div class="closing">
				<p>
					Currently available for freelance work and full-time opportunities.
					<br />
					Based in the Sol system, but happy to work remotely from anywhere.
				</p>
			</div>

			<div class="journey-complete">
				<span class="ring-icon"></span>
				<span>You've reached the end of the journey!</span>
			</div>
		</div>
	</section>
{/if}

<style>
	.contact-section {
		position: absolute;
		inset: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 2rem;
	}

	.content-panel {
		max-width: 550px;
		padding: 2.5rem;
		background: rgba(0, 0, 0, 0.75);
		backdrop-filter: blur(20px);
		-webkit-backdrop-filter: blur(20px);
		border-radius: 1rem;
		border: 1px solid rgba(255, 255, 255, 0.1);
		box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
		text-align: center;
	}

	.section-badge {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		margin-bottom: 1rem;
		font-size: 0.75rem;
		text-transform: uppercase;
		letter-spacing: 0.1em;
		color: rgba(255, 255, 255, 0.6);
	}

	.planet-indicator {
		width: 12px;
		height: 12px;
		border-radius: 50%;
	}

	.planet-indicator.saturn {
		background: linear-gradient(135deg, #f4d19b, #d4a373);
		box-shadow: 0 0 8px rgba(244, 209, 155, 0.5);
		position: relative;
	}

	.planet-indicator.saturn::after {
		content: '';
		position: absolute;
		top: 50%;
		left: 50%;
		transform: translate(-50%, -50%);
		width: 20px;
		height: 4px;
		border: 1px solid rgba(244, 209, 155, 0.5);
		border-radius: 50%;
	}

	.section-title {
		margin: 0 0 1rem;
		font-size: 2.5rem;
		font-weight: 700;
		color: #fff;
		line-height: 1.2;
	}

	.section-intro {
		margin: 0 0 2rem;
		font-size: 1rem;
		line-height: 1.7;
		color: rgba(255, 255, 255, 0.8);
	}

	.contact-methods {
		margin-bottom: 2rem;
	}

	.primary-cta {
		display: inline-flex;
		align-items: center;
		gap: 0.75rem;
		padding: 1rem 2rem;
		background: linear-gradient(135deg, #f4d19b, #d4a373);
		color: #000;
		font-size: 1rem;
		font-weight: 600;
		text-decoration: none;
		border-radius: 0.5rem;
		transition: all 0.3s ease;
	}

	.primary-cta:hover {
		transform: translateY(-2px);
		box-shadow: 0 10px 25px -5px rgba(244, 209, 155, 0.4);
	}

	.cta-icon {
		font-size: 1.25rem;
	}

	.social-links {
		display: flex;
		justify-content: center;
		gap: 1rem;
		margin-top: 1.5rem;
	}

	.social-link {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.25rem;
		padding: 0.75rem;
		color: rgba(255, 255, 255, 0.7);
		text-decoration: none;
		border-radius: 0.5rem;
		transition: all 0.2s ease;
	}

	.social-link:hover {
		color: #fff;
		background: rgba(255, 255, 255, 0.1);
	}

	.social-icon {
		width: 24px;
		height: 24px;
		display: flex;
		align-items: center;
		justify-content: center;
		font-size: 1.25rem;
	}

	.social-icon[data-icon="github"]::before { content: '\2B24'; }
	.social-icon[data-icon="linkedin"]::before { content: '\25FC'; }
	.social-icon[data-icon="twitter"]::before { content: '\2B1C'; }
	.social-icon[data-icon="email"]::before { content: '\2709'; }

	.social-name {
		font-size: 0.7rem;
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.closing {
		padding-top: 1.5rem;
		border-top: 1px solid rgba(255, 255, 255, 0.1);
	}

	.closing p {
		margin: 0;
		font-size: 0.85rem;
		line-height: 1.7;
		color: rgba(255, 255, 255, 0.6);
	}

	.journey-complete {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		margin-top: 1.5rem;
		padding-top: 1.5rem;
		border-top: 1px solid rgba(255, 255, 255, 0.1);
		font-size: 0.8rem;
		color: rgba(255, 255, 255, 0.5);
	}

	.ring-icon {
		display: inline-block;
		width: 16px;
		height: 16px;
		border: 2px solid #f4d19b;
		border-radius: 50%;
		animation: pulse-ring 2s ease-in-out infinite;
	}

	@keyframes pulse-ring {
		0%, 100% {
			opacity: 0.5;
			transform: scale(1);
		}
		50% {
			opacity: 1;
			transform: scale(1.1);
		}
	}

	/* Mobile responsive */
	@media (max-width: 640px) {
		.contact-section {
			padding: 1rem;
			align-items: flex-start;
			padding-top: 4rem;
		}

		.content-panel {
			padding: 1.5rem;
			max-width: 100%;
		}

		.section-title {
			font-size: 2rem;
		}

		.social-links {
			flex-wrap: wrap;
		}
	}
</style>
