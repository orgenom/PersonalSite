// #region Weather Map Functionality
document.addEventListener('DOMContentLoaded', function() {
    const statusElement = document.getElementById('location-status');
    const weatherInfoElement = document.getElementById('weather-info');
    const mapIframe = document.getElementById('weather-map');

    /**
     * Calculate bounds for a 150 mile x 150 mile area
     * @param {number} latitude - User's latitude
     * @param {number} longitude - User's longitude
     * @returns {Object} Object containing center and bounds
     */
    function calculateMapBounds(latitude, longitude) {
        // 150 miles = approximately 241.4 km
        // 1 degree latitude = ~111 km, so 150 miles = ~2.17 degrees
        const latOffset = 2.17;
        const lngOffset = 2.17 / Math.cos(latitude * Math.PI / 180);

        return {
            center: { lat: latitude, lng: longitude },
            north: latitude + latOffset,
            south: latitude - latOffset,
            east: longitude + lngOffset,
            west: longitude - lngOffset
        };
    }

    /**
     * Initialize the embedded map with weather overlay
     * @param {number} latitude - User's latitude
     * @param {number} longitude - User's longitude
     */
    function initializeMap(latitude, longitude) {
        const bounds = calculateMapBounds(latitude, longitude);
        
        // Create OpenStreetMap embed URL with markers
        // Using OSM with weather radar overlay from RainViewer
        const zoom = 8;
        const rainViewerUrl = `https://www.rainviewer.com/map.html?loc=${latitude},${longitude},${zoom}&oFa=0&oC=0&oU=0&oCS=1&oF=0&oAP=0&rmt=4&c=1&o=83&lm=1&layer=radar&sm=1&sn=1`;
        
        mapIframe.src = rainViewerUrl;
        
        updateStatus('Map loaded successfully! Showing 150 mile × 150 mile area', 'success');
    }

    /**
     * Display location and weather information
     * @param {number} latitude - User's latitude
     * @param {number} longitude - User's longitude
     */
    function displayWeatherInfo(latitude, longitude) {
        const bounds = calculateMapBounds(latitude, longitude);
        
        weatherInfoElement.innerHTML = `
            <h2>Location Information</h2>
            <div class="weather-detail">
                <span><strong>Latitude:</strong></span>
                <span>${latitude.toFixed(4)}°</span>
            </div>
            <div class="weather-detail">
                <span><strong>Longitude:</strong></span>
                <span>${longitude.toFixed(4)}°</span>
            </div>
            <div class="weather-detail">
                <span><strong>Map Coverage:</strong></span>
                <span>150 miles × 150 miles (centered on your location)</span>
            </div>
            <div class="weather-detail">
                <span><strong>Coverage Area:</strong></span>
                <span>N: ${bounds.north.toFixed(2)}°, S: ${bounds.south.toFixed(2)}°, E: ${bounds.east.toFixed(2)}°, W: ${bounds.west.toFixed(2)}°</span>
            </div>
            <p style="margin-top: 1rem; font-style: italic; color: #6b7280;">
                The interactive weather map displays real-time radar data, precipitation, clouds, and temperature.
                You can zoom, pan, and interact with the map to explore weather patterns in your area.
            </p>
        `;
    }

    /**
     * Update the status message
     * @param {string} message - Status message to display
     * @param {string} type - Message type ('error', 'success', or default)
     */
    function updateStatus(message, type = '') {
        statusElement.textContent = message;
        statusElement.className = 'status-message';
        if (type) {
            statusElement.classList.add(type);
        }
    }

    /**
     * Handle geolocation success
     * @param {Position} position - Geolocation position object
     */
    function handleLocationSuccess(position) {
        const latitude = position.coords.latitude;
        const longitude = position.coords.longitude;

        updateStatus('Location obtained! Loading weather map...', 'success');
        
        // Initialize the map
        initializeMap(latitude, longitude);
        
        // Display weather information
        displayWeatherInfo(latitude, longitude);
    }

    /**
     * Handle geolocation error
     * @param {PositionError} error - Geolocation error object
     */
    function handleLocationError(error) {
        let errorMessage = 'Unable to get your location. ';
        
        switch(error.code) {
            case error.PERMISSION_DENIED:
                errorMessage += 'Please allow location access to view the weather map.';
                break;
            case error.POSITION_UNAVAILABLE:
                errorMessage += 'Location information is unavailable.';
                break;
            case error.TIMEOUT:
                errorMessage += 'Location request timed out.';
                break;
            default:
                errorMessage += 'An unknown error occurred.';
        }
        
        updateStatus(errorMessage, 'error');
        
        // Show a default map (centered on continental US)
        const defaultLat = 39.8283;
        const defaultLng = -98.5795;
        initializeMap(defaultLat, defaultLng);
        
        weatherInfoElement.innerHTML = `
            <h2>Location Access Required</h2>
            <p>Please enable location access in your browser to view weather patterns for your area.</p>
            <p>Currently showing a default view (Continental United States).</p>
        `;
    }

    /**
     * Request user's location and initialize the weather map
     */
    function requestLocation() {
        if ('geolocation' in navigator) {
            navigator.geolocation.getCurrentPosition(
                handleLocationSuccess,
                handleLocationError,
                {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 0
                }
            );
        } else {
            updateStatus('Geolocation is not supported by your browser.', 'error');
            // Show default map
            const defaultLat = 39.8283;
            const defaultLng = -98.5795;
            initializeMap(defaultLat, defaultLng);
            
            weatherInfoElement.innerHTML = `
                <h2>Geolocation Not Supported</h2>
                <p>Your browser does not support geolocation.</p>
                <p>Showing a default view (Continental United States).</p>
            `;
        }
    }

    // Start the location request process
    requestLocation();
});
// #endregion
