// Map for "Report an emergency" (US-4.1). Tapping the map, or "Use my location",
// drops the pin and fills in the hidden latitude and longitude. The server checks
// the pin is inside Karachi too. Its messages come from the page (data-msg-*), so they
// follow the page's language (English or Urdu); English is the fallback.
(function () {
    const mapEl = document.getElementById("report-map");
    if (!mapEl || typeof L === "undefined") return;
    const say = {
        outside: mapEl.dataset.msgOutside || "That spot is outside Karachi. Tap inside the outlined area.",
        pinTitle: mapEl.dataset.msgPinTitle || "The person is here",
        pinPlaced: mapEl.dataset.msgPinPlaced || "Pin placed. Tap again to move it.",
        locating: mapEl.dataset.msgLocating || "Finding your location…",
        noLocation: mapEl.dataset.msgNoLocation || "Couldn't get your location. Tap the map instead.",
    };

    const latInput = document.getElementById(mapEl.dataset.latInput);
    const lngInput = document.getElementById(mapEl.dataset.lngInput);
    const message = document.getElementById("pin-message");
    const karachi = L.latLngBounds(
        [Number(mapEl.dataset.south), Number(mapEl.dataset.west)],
        [Number(mapEl.dataset.north), Number(mapEl.dataset.east)]
    );

    // Leaflet needs to measure the map, so show it before creating it, and hide the fallback.
    document.getElementById("report-map-wrap").hidden = false;
    document.getElementById("report-map-fallback").hidden = true;

    const map = L.map(mapEl, { maxBounds: karachi.pad(0.2), minZoom: 8 });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    L.rectangle(karachi, { color: "#c2410c", weight: 2, fill: false, dashArray: "6 6", interactive: false }).addTo(map);

    let pin = null;

    function setPin(latlng) {
        if (!karachi.contains(latlng)) {
            message.textContent = say.outside;
            return;
        }
        latInput.value = latlng.lat.toFixed(6);
        lngInput.value = latlng.lng.toFixed(6);
        if (pin) {
            pin.setLatLng(latlng);
        } else {
            pin = L.marker(latlng, { title: say.pinTitle }).addTo(map);
        }
        message.textContent = say.pinPlaced;
    }

    map.on("click", function (event) {
        setPin(event.latlng);
    });

    // The form came back with an error: keep the pin where it was.
    const lat = parseFloat(latInput.value);
    const lng = parseFloat(lngInput.value);
    if (Number.isFinite(lat) && Number.isFinite(lng)) {
        setPin(L.latLng(lat, lng));
        map.setView([lat, lng], 15);
    } else {
        map.setView([24.9, 67.05], 11);
    }

    const button = document.getElementById("use-my-location");
    if (!("geolocation" in navigator)) {
        button.hidden = true;
        return;
    }
    button.addEventListener("click", function () {
        message.textContent = say.locating;
        navigator.geolocation.getCurrentPosition(
            function (position) {
                const here = L.latLng(position.coords.latitude, position.coords.longitude);
                setPin(here);
                map.setView(here, 16);
            },
            function () {
                message.textContent = say.noLocation;
            },
            { enableHighAccuracy: true, timeout: 10000 }
        );
    });
})();

// Send only once: a double tap would save two reports and ping centers twice.
// Separate from the map code, so it works even if the map fails to load.
(function () {
    const form = document.querySelector("form[data-report-form]");
    if (!form) return;
    form.addEventListener("submit", function () {
        const send = form.querySelector('button[type="submit"]');
        send.disabled = true;
        send.textContent = form.dataset.sending || "Sending…";
    });
})();
