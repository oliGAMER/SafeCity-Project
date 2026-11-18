// Map for "Nearby cooling centers" (US-2.6).
// Shows each listed center as a pin. Tapping the map or "Use my location" reloads
// the page with ?lat=...&lng=..., and the server sorts the list from that point.
// Without JavaScript the list still works, sorted from central Karachi.
(function () {
    const mapEl = document.getElementById("nearby-map");
    if (!mapEl || typeof L === "undefined") return;

    const karachi = L.latLngBounds(
        [Number(mapEl.dataset.south), Number(mapEl.dataset.west)],
        [Number(mapEl.dataset.north), Number(mapEl.dataset.east)]
    );
    const message = document.getElementById("location-message");

    // Leaflet needs to measure the map, so show it before creating it.
    document.getElementById("nearby-map-wrap").hidden = false;

    const map = L.map(mapEl, { maxBounds: karachi.pad(0.2), minZoom: 8 });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);

    const origin = L.latLng(Number(mapEl.dataset.lat), Number(mapEl.dataset.lng));
    const hasLocation = mapEl.dataset.hasLocation === "true";
    const points = [];

    if (hasLocation) {
        L.circleMarker(origin, { radius: 8, color: "#1d4ed8", weight: 3, fillOpacity: 0.9 })
            .addTo(map)
            .bindTooltip("Your pin");
        points.push(origin);
    }

    document.querySelectorAll("[data-center-lat]").forEach(function (item) {
        const point = L.latLng(Number(item.dataset.centerLat), Number(item.dataset.centerLng));
        const label = document.createElement("strong");
        label.textContent = item.dataset.centerName; // textContent, so a center's name can't inject HTML
        L.marker(point, { title: item.dataset.centerName }).addTo(map).bindPopup(label);
        points.push(point);
    });

    if (points.length > 1) {
        map.fitBounds(L.latLngBounds(points).pad(0.15), { maxZoom: 15 });
    } else {
        map.setView(origin, hasLocation ? 14 : 11);
    }

    function showFrom(lat, lng) {
        if (!karachi.contains([lat, lng])) {
            message.textContent = "That spot is outside Karachi. Pick a place inside the city.";
            return;
        }
        const url = new URL(window.location.href);
        url.searchParams.set("lat", lat.toFixed(6));
        url.searchParams.set("lng", lng.toFixed(6));
        window.location.assign(url);
    }

    map.on("click", function (event) {
        showFrom(event.latlng.lat, event.latlng.lng);
    });

    const button = document.getElementById("use-my-location");
    if (!("geolocation" in navigator)) {
        button.hidden = true;
        return;
    }
    button.addEventListener("click", function () {
        message.textContent = "Finding your location…";
        navigator.geolocation.getCurrentPosition(
            function (position) {
                showFrom(position.coords.latitude, position.coords.longitude);
            },
            function () {
                message.textContent = "Couldn't get your location. Tap the map to drop your pin instead.";
            },
            { enableHighAccuracy: true, timeout: 10000 }
        );
    });
})();
