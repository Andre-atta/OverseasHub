/*
=======================================================================
OverseasHub - Optimized Home Page Interactions
=======================================================================

Provides desktop drag scrolling for the photo mosaic.

Performance decisions:
- Uses Pointer Events instead of multiple mouse listeners.
- Updates scroll position once per animation frame.
- Leaves native touch scrolling untouched.
- Prevents accidental clicks after a drag operation.

=======================================================================
*/

(() => {
    "use strict";

    const initializeMosaicDrag = () => {
        const slider = document.querySelector(".target-mosaic-wrapper");

        if (!slider) {
            return;
        }

        let isDragging = false;
        let pointerId = null;
        let startX = 0;
        let startScrollLeft = 0;
        let latestX = 0;
        let animationFrame = 0;
        let movedDuringDrag = false;

        const isMouseLikePointer = (event) => {
            return event.pointerType === "mouse" || event.pointerType === "pen";
        };

        const updateScrollPosition = () => {
            animationFrame = 0;

            if (!isDragging) {
                return;
            }

            const distance = latestX - startX;
            slider.scrollLeft = startScrollLeft - distance * 1.25;
        };

        const scheduleScrollUpdate = () => {
            if (!animationFrame) {
                animationFrame = requestAnimationFrame(
                    updateScrollPosition
                );
            }
        };

        const stopDragging = (event) => {
            if (!isDragging || event.pointerId !== pointerId) {
                return;
            }

            isDragging = false;
            slider.classList.remove("is-dragging");

            if (slider.hasPointerCapture?.(pointerId)) {
                slider.releasePointerCapture(pointerId);
            }

            pointerId = null;
        };

        slider.addEventListener("pointerdown", (event) => {
            // Touch input keeps the browser's native horizontal scrolling.
            if (!isMouseLikePointer(event)) {
                return;
            }

            isDragging = true;
            pointerId = event.pointerId;
            startX = event.clientX;
            latestX = event.clientX;
            startScrollLeft = slider.scrollLeft;
            movedDuringDrag = false;

            slider.classList.add("is-dragging");
            slider.setPointerCapture?.(event.pointerId);
        });

        slider.addEventListener("pointermove", (event) => {
            if (!isDragging || event.pointerId !== pointerId) {
                return;
            }

            latestX = event.clientX;

            if (Math.abs(latestX - startX) > 5) {
                movedDuringDrag = true;
            }

            event.preventDefault();
            scheduleScrollUpdate();
        });

        slider.addEventListener("pointerup", stopDragging);
        slider.addEventListener("pointercancel", stopDragging);
        slider.addEventListener("lostpointercapture", () => {
            isDragging = false;
            slider.classList.remove("is-dragging");
            pointerId = null;
        });

        slider.addEventListener(
            "click",
            (event) => {
                if (!movedDuringDrag) {
                    return;
                }

                event.preventDefault();
                event.stopPropagation();
                movedDuringDrag = false;
            },
            true
        );

        window.addEventListener(
            "blur",
            () => {
                isDragging = false;
                slider.classList.remove("is-dragging");
                pointerId = null;
            },
            { passive: true }
        );
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initializeMosaicDrag, {
            once: true,
        });
    } else {
        initializeMosaicDrag();
    }
})();