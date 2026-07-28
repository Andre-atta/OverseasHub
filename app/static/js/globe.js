// ==========================================
// GLOBE.JS - 3D INTERACTIVE GLOBE CONFIGURATION
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
    const globeContainer = document.getElementById('globeViz');
    if (!globeContainer) return; 

    // --- 1. DESIGN SYSTEM INTEGRATION ---
    // Dynamically fetch the primary color from CSS variables to ensure the 3D environment matches the UI theme.
    const rootStyles = getComputedStyle(document.documentElement);
    const brandColor = rootStyles.getPropertyValue('--primary-color').trim() || '#3d8bff';

    // --- 2. DATASET ---
    // Mock data for performance testing (reduced to 5 key nodes)
    const universityMarks = [
        { lat: 35.6762, lng: 139.6503, name: 'University of Tokyo', icon: 'fa-building-columns' },
        { lat: 40.7128, lng: -74.0060, name: 'New York University', icon: 'fa-graduation-cap' },
        { lat: -33.8688, lng: 151.2093, name: 'University of Sydney', icon: 'fa-book' },
        { lat: -23.5596, lng: -46.7310, name: 'University of São Paulo', icon: 'fa-building-columns' },
        { lat: -33.9573, lng: 18.4615, name: 'University of Cape Town', icon: 'fa-earth-africa' }
    ];

    // --- 3. GLOBE INITIALIZATION & STYLING ---
    const globeInstance = Globe()(globeContainer)
        .globeImageUrl('/static/images/general/earth.jpg') 
        .backgroundColor('rgba(0, 0, 0, 0)') // Fully transparent background
        .showAtmosphere(true)
        .atmosphereColor(brandColor) // Linked to CSS variable
        .atmosphereAltitude(0.10)
        
        // GeoJSON Polygons styling (Countries)
        .polygonCapColor(() => 'rgba(20, 45, 80, 0.6)') 
        .polygonSideColor(() => brandColor) // Glowing borders matching theme
        .polygonStrokeColor(() => 'rgba(255, 255, 255, 0.25)') 
        .polygonAltitude(0.01)

        // --- 4. HTML MARKERS INJECTION ---
        // Generates DOM elements mapped to geographical coordinates
        .htmlElementsData(universityMarks)
        .htmlElement(d => {
            const el = document.createElement('div');
            el.innerHTML = `
                <div class="marker-wrapper">
                    <div class="marker-pin">
                        <i class="fa-solid ${d.icon}"></i>
                    </div>
                    <div class="marker-tooltip">${d.name}</div>
                </div>
            `;
            return el;
        });

    // --- 5. CAMERA & CONTROLS SETUP ---
    // Cap pixel ratio to 1.2 to prevent performance drops on high-DPI screens (Retina displays)
    globeInstance.renderer().setPixelRatio(Math.min(window.devicePixelRatio, 1.2));
    globeInstance.controls().autoRotate = true;
    globeInstance.controls().autoRotateSpeed = 1.0;
    globeInstance.controls().enableZoom = false; 
    
    // Initial camera altitude mapping
    globeInstance.pointOfView({ altitude: 1.6 }, 1000); 

    // --- 6. GEODATA FETCHING ---
    // Load country boundaries asynchronously
    fetch('https://cdn.jsdelivr.net/gh/vasturiano/globe.gl@master/example/datasets/ne_110m_admin_0_countries.geojson')
        .then(res => res.json())
        .then(countries => globeInstance.polygonsData(countries.features))
        .catch(err => console.error("Failed to load globe polygons:", err));

    // --- 7. RESPONSIVE BEHAVIOR & OVERFLOW FIX ---
    const globeWrapper = document.querySelector('.explore-globe');
    
    // ResizeObserver ensures the WebGL canvas scales dynamically with its flexbox container
    const resizeObserver = new ResizeObserver(entries => {
        for (let entry of entries) {
            const width = entry.contentRect.width;
            globeInstance.width(width);
            globeInstance.height(width);
            
            // AGGRESSIVE FIX: Globe.gl injects inline 'overflow: hidden' to its wrapper divs.
            // This clips HTML markers when they rotate near the edges. We force 'visible' on resize.
            const innerDivs = globeContainer.querySelectorAll('div');
            innerDivs.forEach(div => {
                div.style.setProperty('overflow', 'visible', 'important');
            });
        }
    });

    if (globeWrapper) {
        resizeObserver.observe(globeWrapper);
    }
});