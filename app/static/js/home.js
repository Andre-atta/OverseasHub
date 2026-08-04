// ==========================================
// HOME.JS - SPECIFIC SCRIPTS FOR HOME PAGE
// ==========================================
document.addEventListener('DOMContentLoaded', () => {
    
    // --- 1. MOSAIC PHOTO SLIDER (Desktop Mouse Drag) ---
    // Note: Native touch scrolling is handled via CSS (overflow-x: auto) for mobile.
    // This logic enables click-and-drag scrolling specifically for desktop users.
    const slider = document.querySelector('.target-mosaic-wrapper');
    
    if (slider) {
        let isDown = false;
        let startX;
        let scrollLeft;

        // Trigger drag state
        slider.addEventListener('mousedown', (e) => {
            isDown = true;
            slider.classList.add('active'); // Applies cursor changes if defined in CSS
            startX = e.pageX - slider.offsetLeft;
            scrollLeft = slider.scrollLeft;
        });

        // Cancel drag state if cursor leaves the container boundaries
        slider.addEventListener('mouseleave', () => {
            isDown = false;
            slider.classList.remove('active');
        });

        // End drag state on mouse release
        slider.addEventListener('mouseup', () => {
            isDown = false;
            slider.classList.remove('active');
        });

        // Handle scroll calculation while dragging
        slider.addEventListener('mousemove', (e) => {
            if (!isDown) return;
            e.preventDefault(); // Prevents default text/image selection while dragging
            
            const x = e.pageX - slider.offsetLeft;
            const walk = (x - startX) * 2; // Multiplier adjusts drag sensitivity/speed
            slider.scrollLeft = scrollLeft - walk;
        });
    }
});
















