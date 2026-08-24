/**
 * Creates a night sky effect with twinkling stars
 */
(function() {
    'use strict';

    /**
     * Generates random stars and adds them to the DOM
     * @param {number} count - Number of stars to generate
     */
    function createStars(count) {
        const container = document.createElement('div');
        container.className = 'stars';
        
        for (let i = 0; i < count; i++) {
            const star = document.createElement('div');
            star.className = 'star';
            
            // Random position
            star.style.left = `${Math.random() * 100}%`;
            star.style.top = `${Math.random() * 100}%`;
            
            // Random size (1-3px)
            const size = Math.random() * 2 + 1;
            star.style.width = `${size}px`;
            star.style.height = `${size}px`;
            
            // Random twinkle duration (2-6 seconds)
            const duration = Math.random() * 4 + 2;
            star.style.setProperty('--duration', `${duration}s`);
            
            // Random animation delay for staggered effect
            star.style.animationDelay = `${Math.random() * 3}s`;
            
            // Vary opacity for depth
            const baseOpacity = Math.random() * 0.5 + 0.3;
            star.style.opacity = baseOpacity;
            
            container.appendChild(star);
        }
        
        document.body.appendChild(container);
    }

    // Initialize stars when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            createStars(200);
        });
    } else {
        createStars(200);
    }
})();
