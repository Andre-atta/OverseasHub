/*
=======================================================================
OverseasHub - Global Scripts 
=======================================================================

Handles global UI interactions, specifically the mobile slide-in 
navigation menu and the desktop scrollspy with dynamic sliding underline.

=======================================================================
*/

document.addEventListener('DOMContentLoaded', () => {
    
    // --- 1. MOBILE HAMBURGER MENU ---
    const hamburger = document.getElementById('hamburgerMenu');
    const closeBtn = document.getElementById('closeMenu');
    const menuContainer = document.getElementById('menuContainer');
    const menuOverlay = document.getElementById('menuOverlay');
    
    // Toggles the slide-in menu and background overlay visibility
    function toggleMenu() {
        if (menuContainer && menuOverlay) {
            menuContainer.classList.toggle('open');
            menuOverlay.classList.toggle('open');
        }
    }
    
    // Bind click events if elements exist in the DOM
    if (hamburger) hamburger.addEventListener('click', toggleMenu);
    if (closeBtn) closeBtn.addEventListener('click', toggleMenu);
    if (menuOverlay) menuOverlay.addEventListener('click', toggleMenu);

    
    // --- 2. NAVBAR SLIDER & SCROLLSPY ---
    const sections = document.querySelectorAll("section[id]");
    const navLinks = document.querySelectorAll(".nav-links a"); 
    const allLinks = document.querySelectorAll(".nav-links a, .items-section a"); 
    const navSlider = document.querySelector(".nav-slider");

    // Dynamically repositions the sliding underline beneath the active nav link
    function moveSlider() {
        const activeLink = document.querySelector(".nav-links a.active");
        if (activeLink && navSlider) {
            navSlider.style.width = activeLink.offsetWidth + "px";
            navSlider.style.transform = `translateX(${activeLink.offsetLeft}px)`;
        } else if (navSlider) {
            // Hides the slider if no link is currently active (e.g., on Auth pages)
            navSlider.style.width = "0px"; 
        }
    }

    // Initialize Scrollspy ONLY if scrollable sections exist on the page
    if (sections.length > 0) {
        window.addEventListener("scroll", () => {
            let current = "";

            // Determine which section is currently in the viewport
            sections.forEach((section) => {
                const sectionTop = section.offsetTop;
                // 150px tolerance accounts for the fixed navbar height
                if (window.scrollY >= sectionTop - 150) {
                    current = section.getAttribute("id");
                }
            });

            let activeChanged = false;
            
            // Update active states on both desktop and mobile navigation links
            allLinks.forEach((link) => {
                // Match link href against the current section ID format
                if (link.getAttribute("href") === `/#${current}`) {
                    if (!link.classList.contains("active")) {
                        link.classList.add("active");
                        activeChanged = true;
                    }
                } else {
                    link.classList.remove("active");
                }
            });

            // Animate slider only when crossing into a new section for performance
            if (activeChanged) {
                moveSlider();
            }
        });
    }

    // Initialize slider position on page load and window resize
    window.addEventListener('load', moveSlider);
    window.addEventListener('resize', moveSlider);
});