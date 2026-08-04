// ==========================================
// GLOBE.JS - 3D INTERACTIVE GLOBE CONFIGURATION
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
    const globeContainer = document.getElementById('globeViz');
    const globeLoader = document.getElementById('globeLoader');
    if (!globeContainer) return; 

    // Helper function per mostrare il globo in modo fluido
    const revealGlobe = () => {
        setTimeout(() => {
            if (globeLoader) globeLoader.classList.add('hidden');
            globeContainer.classList.add('globe-ready');
        }, 200);
    };

    // --- 1. DESIGN SYSTEM INTEGRATION ---
    const rootStyles = getComputedStyle(document.documentElement);
    const brandColor = rootStyles.getPropertyValue('--primary-color').trim() || '#3d8bff';

    // --- 2. DATASET ---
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
        .backgroundColor('rgba(0, 0, 0, 0)') // Background trasparente
        .showAtmosphere(true)
        .atmosphereColor(brandColor) 
        .atmosphereAltitude(0.10)
        
        // Styling poligoni nazioni
        .polygonCapColor(() => 'rgba(20, 45, 80, 0.6)') 
        .polygonSideColor(() => brandColor) 
        .polygonStrokeColor(() => 'rgba(255, 255, 255, 0.25)') 
        .polygonAltitude(0.01)

        // --- 4. HTML MARKERS INJECTION ---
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

    // Rileva quando le texture base del globo sono state caricate dal WebGL
    globeInstance.onGlobeReady(() => {
        revealGlobe();
    });

    // Fallback di sicurezza: se la texture viene caricata dalla cache o l'evento tarda, mostra comunque il globo dopo 1.2s
    setTimeout(() => {
        if (!globeContainer.classList.contains('globe-ready')) {
            revealGlobe();
        }
    }, 1200);

    // --- 5. CAMERA & CONTROLS SETUP ---
    globeInstance.renderer().setPixelRatio(Math.min(window.devicePixelRatio, 1.2));
    globeInstance.controls().autoRotate = true;
    globeInstance.controls().autoRotateSpeed = 1.0;
    globeInstance.controls().enableZoom = false; 
    
    // Posizionamento iniziale camera
    globeInstance.pointOfView({ altitude: 1.6 }, 1000); 

    // --- 6. GEODATA FETCHING ---
    fetch('https://cdn.jsdelivr.net/gh/vasturiano/globe.gl@master/example/datasets/ne_110m_admin_0_countries.geojson')
        .then(res => res.json())
        .then(countries => globeInstance.polygonsData(countries.features))
        .catch(err => console.error("Failed to load globe polygons:", err));

    // --- 7. RESPONSIVE BEHAVIOR & OVERFLOW FIX ---
    const globeWrapper = document.querySelector('.explore-globe');
    
    const resizeObserver = new ResizeObserver(entries => {
        for (let entry of entries) {
            const width = entry.contentRect.width;
            if (width > 0) {
                globeInstance.width(width);
                globeInstance.height(width);
            }
        }
    });

    if (globeWrapper) {
        resizeObserver.observe(globeWrapper);
    }
});