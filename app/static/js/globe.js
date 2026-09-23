/*
=======================================================================
OverseasHub - Optimized 3D Globe Configuration
=======================================================================

Initializes the Globe.gl instance only when it approaches the viewport.

Performance decisions:
- Limits WebGL pixel density.
- Skips country polygons on mobile and low-power devices.
- Batches resize updates with requestAnimationFrame.
- Pauses automatic rotation when the tab is hidden.
- Creates marker elements with DOM APIs instead of innerHTML.

=======================================================================
*/

(() => {
    "use strict";

    const runWhenReady = (callback) => {
        if (document.readyState === "loading") {
            document.addEventListener("DOMContentLoaded", callback, {
                once: true,
            });
        } else {
            callback();
        }
    };

    runWhenReady(() => {
        const globeContainer = document.getElementById("globeViz");

        if (!globeContainer) {
            return;
        }

        if (typeof window.Globe !== "function") {
            console.warn("Globe.gl is not available.");
            return;
        }

        const globeWrapper =
            globeContainer.closest(".explore-globe") ||
            globeContainer;

        const globeLoader =
            document.getElementById("globeLoader");

        const reducedMotion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        ).matches;

        const coarsePointer = window.matchMedia(
            "(pointer: coarse)"
        ).matches;

        const compactViewport = window.matchMedia(
            "(max-width: 768px)"
        ).matches;

        const connection =
            navigator.connection ||
            navigator.mozConnection ||
            navigator.webkitConnection;

        const lowPowerDevice =
            Boolean(connection?.saveData) ||
            (navigator.hardwareConcurrency || 8) <= 4;

        const rootStyles = getComputedStyle(
            document.documentElement
        );

        const brandColor =
            rootStyles
                .getPropertyValue("--primary-color")
                .trim() || "#3d8bff";

        /*
         * Normalize both possible backend formats:
         * lat / lng
         * latitude / longitude
         */
        const rawGlobeData = Array.isArray(window.GLOBE_DATA)
            ? window.GLOBE_DATA
            : [];

        const universityMarks = rawGlobeData
            .map((item) => ({
                ...item,
                lat: Number(item.lat ?? item.latitude),
                lng: Number(
                    item.lng ??
                    item.lon ??
                    item.longitude
                ),
            }))
            .filter((item) => {
                return (
                    Number.isFinite(item.lat) &&
                    Number.isFinite(item.lng) &&
                    item.lat >= -90 &&
                    item.lat <= 90 &&
                    item.lng >= -180 &&
                    item.lng <= 180
                );
            });

        let revealCompleted = false;
        let revealTimer = null;

        const revealGlobe = () => {
            if (revealCompleted) {
                return;
            }

            revealCompleted = true;

            if (revealTimer) {
                window.clearTimeout(revealTimer);
            }

            revealTimer = window.setTimeout(() => {
                globeLoader?.classList.add("hidden");
                globeContainer.classList.add("globe-ready");
            }, 100);
        };

        /*
         * Globe.gl applies its geographic transform to the returned
         * element. The visual wrapper must therefore be nested inside it.
         */
        const createMarker = (data) => {
            const globeMarker = document.createElement("div");
            globeMarker.className = "globe-marker";

            const visualWrapper = document.createElement("div");
            visualWrapper.className = "marker-wrapper";

            const pin = document.createElement("div");
            pin.className = "marker-pin";

            if (data.logo) {
                const image = document.createElement("img");

                image.src = data.logo;
                image.alt = `Logo ${
                    data.name || "partner institution"
                }`;
                image.loading = "lazy";
                image.decoding = "async";

                pin.appendChild(image);
            } else {
                const icon = document.createElement("i");

                icon.className =
                    `fa-solid ${
                        data.icon || "fa-building-columns"
                    }`;

                icon.setAttribute("aria-hidden", "true");
                pin.appendChild(icon);
            }

            const tooltip = document.createElement("span");
            tooltip.className = "marker-tooltip";
            tooltip.textContent =
                data.name || "Partner institution";

            visualWrapper.appendChild(pin);
            visualWrapper.appendChild(tooltip);
            globeMarker.appendChild(visualWrapper);

            return globeMarker;
        };

        const initializeGlobe = () => {
            /*
             * Create the WebGL instance immediately.
             * No IntersectionObserver is used here.
             */
            const globe = window
                .Globe()(globeContainer)
                .backgroundColor("rgba(0, 0, 0, 0)")
                .showAtmosphere(true)
                .atmosphereColor(brandColor)
                .atmosphereAltitude(0.08)
                .htmlElementsData(universityMarks)
                .htmlElement(createMarker)
                .polygonCapColor(
                    () => "rgba(20, 45, 80, 0.55)"
                )
                .polygonSideColor(() => brandColor)
                .polygonStrokeColor(
                    () => "rgba(255, 255, 255, 0.18)"
                )
                .polygonAltitude(0.006);

            /*
             * Render a lightweight sphere immediately while the JPG
             * texture is loading.
             */
            if (
                window.THREE &&
                typeof globe.globeMaterial === "function"
            ) {
                globe.globeMaterial(
                    new window.THREE.MeshPhongMaterial({
                        color: 0x143d6b,
                        shininess: 4,
                    })
                );
            }

            const renderer = globe.renderer();

            renderer.setPixelRatio(
                Math.min(
                    window.devicePixelRatio || 1,
                    compactViewport ? 1 : 1.25
                )
            );

            const controls = globe.controls();

            controls.enableZoom = false;
            controls.enablePan = false;
            controls.enableDamping = true;
            controls.dampingFactor = 0.08;
            controls.autoRotate = !reducedMotion;
            controls.autoRotateSpeed = 0.28;

            if (
                typeof globe.enablePointerInteraction ===
                "function"
            ) {
                globe.enablePointerInteraction(!coarsePointer);
            }

            globe.pointOfView(
                {
                    lat: 20,
                    lng: 10,
                    altitude: 1.65,
                },
                0
            );

            /*
             * Start loading the existing JPG after the first browser paint.
             */
            requestAnimationFrame(() => {
                globe.globeImageUrl(
                    "/static/images/general/earth.jpg"
                );

                /*
                 * Reveal the container immediately instead of waiting for
                 * the JPG network request to finish.
                 */
                revealGlobe();
            });

            /*
             * Globe.gl can still reveal the final texture when ready.
             */
            if (typeof globe.onGlobeReady === "function") {
                globe.onGlobeReady(() => {
                    revealGlobe();
                });
            }

            /*
             * Safety fallback for slow connections.
             */
            window.setTimeout(revealGlobe, 1200);

            /*
             * Load country polygons after the initial globe render.
             * They are skipped on mobile and low-power devices.
             */
            const shouldLoadPolygons =
                !compactViewport &&
                !lowPowerDevice &&
                !connection?.saveData;

            const loadCountryPolygons = () => {
                if (!shouldLoadPolygons) {
                    globe.polygonsData([]);
                    return;
                }

                const countriesUrl =
                    "https://cdn.jsdelivr.net/gh/" +
                    "vasturiano/globe.gl@master/" +
                    "example/datasets/" +
                    "ne_110m_admin_0_countries.geojson";

                fetch(countriesUrl, {
                    credentials: "omit",
                })
                    .then((response) => {
                        if (!response.ok) {
                            throw new Error(
                                `HTTP ${response.status}`
                            );
                        }

                        return response.json();
                    })
                    .then((countries) => {
                        globe.polygonsData(
                            countries.features || []
                        );
                    })
                    .catch((error) => {
                        console.warn(
                            "Country polygons could not be loaded:",
                            error
                        );
                    });
            };

            if ("requestIdleCallback" in window) {
                window.requestIdleCallback(
                    loadCountryPolygons,
                    { timeout: 1800 }
                );
            } else {
                window.setTimeout(
                    loadCountryPolygons,
                    1800
                );
            }

            /*
             * Resize only once per animation frame.
             */
            let resizeFrame = 0;
            let lastSize = 0;

            const resizeObserver = new ResizeObserver(
                (entries) => {
                    const width =
                        entries[0]?.contentRect.width || 0;
                    const nextSize = Math.floor(width);

                    if (
                        !nextSize ||
                        nextSize === lastSize
                    ) {
                        return;
                    }

                    lastSize = nextSize;

                    if (resizeFrame) {
                        cancelAnimationFrame(resizeFrame);
                    }

                    resizeFrame = requestAnimationFrame(() => {
                        globe.width(nextSize);
                        globe.height(nextSize);
                        resizeFrame = 0;
                    });
                }
            );

            resizeObserver.observe(globeWrapper);

            /*
             * Stop automatic rotation while the page is hidden.
             */
            document.addEventListener(
                "visibilitychange",
                () => {
                    controls.autoRotate =
                        !reducedMotion &&
                        !document.hidden;
                },
                { passive: true }
            );
        };

        /*
         * Start immediately when the page is ready.
         */
        initializeGlobe();
    });
})();