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

    // --- 2. DATASET DINAMICO DAL BACKEND ---
    // Legge i dati iniettati dal database. Se per qualche motivo fallisce, usa array vuoto.
    const universityMarks = window.GLOBE_DATA || [];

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
            
            // Condizione: Se c'è un logo usa l'immagine, altrimenti usa l'icona
            const pinContent = d.logo 
                ? `<img src="${d.logo}" alt="Logo">`
                : `<i class="fa-solid ${d.icon || 'fa-building-columns'}"></i>`;

            el.innerHTML = `
                <div class="marker-wrapper">
                    <div class="marker-pin" style="display: flex; justify-content: center; align-items: center; overflow: hidden;">
                        ${pinContent}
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