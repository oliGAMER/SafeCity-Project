// Map pin picker for the cooling center form (US-2.1).
// Clicking the map (or dragging the pin) fills in the latitude and longitude boxes;
// typing in the boxes moves the pin. Without JavaScript the boxes still work on their own.
(function () {
    const mapEl = document.getElementById("center-map");
    if (!mapEl || typeof L === "undefined") return;

    const latInput = document.getElementById(mapEl.dataset.latInput);
    const lngInput = document.getElementById(mapEl.dataset.lngInput);
    const karachi = L.latLngBounds(
        [Number(mapEl.dataset.south), Number(mapEl.dataset.west)],
        [Number(mapEl.dataset.north), Number(mapEl.dataset.east)]
    );

    // Leaflet needs to measure the map, so show it before creating it.
    document.getElementById("center-map-wrap").hidden = false;

    const map = L.map(mapEl, { maxBounds: karachi.pad(0.2), minZoom: 8 });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    // Outline the area where a pin is allowed (the server checks it too).
    L.rectangle(karachi, { color: "#c2410c", weight: 2, fill: false, dashArray: "6 6", interactive: false }).addTo(map);

    let pin = null;

    function fillBoxes(latlng) {
        latInput.value = latlng.lat.toFixed(6);
        lngInput.value = latlng.lng.toFixed(6);
    }

    function placePin(latlng) {
        if (pin) {
            pin.setLatLng(latlng);
            return;
        }
        pin = L.marker(latlng, { draggable: true, title: "Center location" }).addTo(map);
        pin.on("dragend", function () {
            fillBoxes(pin.getLatLng());
        });
    }

    function latLngFromBoxes() {
        const lat = parseFloat(latInput.value);
        const lng = parseFloat(lngInput.value);
        return Number.isFinite(lat) && Number.isFinite(lng) ? L.latLng(lat, lng) : null;
    }

    map.on("click", function (event) {
        placePin(event.latlng);
        fillBoxes(event.latlng);
    });

    [latInput, lngInput].forEach(function (input) {
        input.addEventListener("change", function () {
            const point = latLngFromBoxes();
            if (point) {
                placePin(point);
                map.panTo(point);
            }
        });
    });

    // Editing a center (or the form came back with an error): start at its pin.
    const start = latLngFromBoxes();
    if (start) {
        placePin(start);
        map.setView(start, 15);
    } else {
        // No pin yet: start over the city, close enough to pick a street.
        map.setView([24.9, 67.05], 11);
    }
})();
