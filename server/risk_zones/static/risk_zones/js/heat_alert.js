// Heat warning banner and check-in prompt on the worker's home page (US-3.4).
// Asks the browser for the worker's location and sends it to the server, which also knows
// the worker's saved work area. If location is unavailable or refused, the server still
// checks the work area. The banner appears when a Warning or Emergency zone covers the worker.
// Checks again every minute. Without JavaScript the home page simply shows no banner.
(function () {
    const box = document.getElementById("heat-alert");
    if (!box || !window.fetch) return;

    const REFRESH_MS = 60000;
    const csrf = box.dataset.csrf;

    function el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;   // textContent, so names can't inject HTML
        return node;
    }

    function post(url, fields) {
        return fetch(url, {
            method: "POST",
            headers: { "X-CSRFToken": csrf, Accept: "application/json" },
            body: new URLSearchParams(fields),
        }).then(function (response) {
            return response.ok ? response.json() : Promise.reject(response.status);
        });
    }

    // Resolves with {latitude, longitude}, or with {denied} / {} when there is no usable location.
    function locate() {
        return new Promise(function (resolve) {
            if (!("geolocation" in navigator)) { resolve({}); return; }
            navigator.geolocation.getCurrentPosition(
                function (position) {
                    resolve({ latitude: position.coords.latitude, longitude: position.coords.longitude });
                },
                function (error) { resolve(error && error.code === 1 ? { denied: true } : {}); },
                { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }
            );
        });
    }

    function checkInArea(alert) {
        const area = el("div", "mt-3");
        const checkIn = alert.check_in;
        if (checkIn.answered) {
            area.appendChild(el("p", "mb-0", checkIn.response === "help"
                ? "You asked for help. Call Rescue 1122 or Edhi 115 below if you still need it."
                : "You checked in: you\u2019re OK. Keep drinking water."));
            return area;
        }
        area.appendChild(el("p", "fw-semibold mb-2", "Are you OK?"));
        const buttons = el("div", "d-grid gap-2 d-sm-flex");
        [["ok", "I\u2019m OK", "btn btn-primary"], ["help", "I need help", "btn btn-emergency"]].forEach(function (option) {
            const button = el("button", option[2], option[1]);
            button.type = "button";
            button.addEventListener("click", function () {
                buttons.querySelectorAll("button").forEach(function (b) { b.disabled = true; });
                post(checkIn.respond_url, { response: option[0] }).then(function () {
                    checkIn.answered = true;
                    checkIn.response = option[0];
                    render(alert);
                    if (option[0] === "help") {
                        const emergency = document.getElementById("emergency-title");
                        if (emergency) emergency.scrollIntoView({ behavior: "smooth", block: "center" });
                    }
                }).catch(function () {
                    buttons.querySelectorAll("button").forEach(function (b) { b.disabled = false; });
                    area.appendChild(el("p", "text-danger mt-2 mb-0", "Could not save your answer. Try again."));
                });
            });
            buttons.appendChild(button);
        });
        area.appendChild(buttons);
        return area;
    }

    function render(alert) {
        box.replaceChildren();
        if (!alert) { box.hidden = true; return; }

        const emergency = alert.zone.severity === "emergency";
        // .alert is a flex row in the theme: icon, then one column holding the content.
        const banner = el("div", "alert " + (emergency ? "alert-danger" : "alert-warning") + " mb-0");
        banner.setAttribute("role", "alert");
        const icon = el("i", "bi bi-exclamation-triangle-fill");
        icon.setAttribute("aria-hidden", "true");
        banner.appendChild(icon);
        const body = el("div", "flex-grow-1");
        banner.appendChild(body);

        const title = "Heat " + alert.zone.severity_label.toLowerCase() + " in " + alert.zone.name
            + (alert.basis === "work_area" ? " (your work area)" : "");
        body.appendChild(el("h2", "h5 mb-2", title));

        let advice = emergency
            ? "The heat is dangerous. Avoid working outdoors if you can, and get to shade and water now."
            : "It is dangerously hot. Rest in the shade, drink water often, and take breaks.";
        if (alert.zone.heat_index !== null) advice = "Feels like " + alert.zone.heat_index + "\u00b0C. " + advice;
        body.appendChild(el("p", "mb-2", advice));

        const near = el("p", "mb-0");
        if (alert.center) {
            near.appendChild(document.createTextNode("Nearest open cooling center: "));
            near.appendChild(el("strong", "", alert.center.name));
            near.appendChild(document.createTextNode(", " + alert.center.distance_km + " km away. "));
            const directions = el("a", "alert-link", "Get directions");
            directions.href = "https://www.google.com/maps/dir/?api=1&destination="
                + alert.center.latitude + "," + alert.center.longitude;
            directions.target = "_blank";
            directions.rel = "noopener";
            near.appendChild(directions);
        } else {
            near.textContent = "No cooling center is open with room right now. Find shade and water, and check the nearby centers list again soon.";
        }
        body.appendChild(near);
        body.appendChild(checkInArea(alert));

        box.appendChild(banner);
        box.hidden = false;
    }

    function showHint() {
        const hint = el("p", "form-text mb-0",
            "Allow location access to see heat warnings for where you are. Warnings for your saved work area still appear.");
        box.replaceChildren(hint);
        box.hidden = false;
    }

    function check() {
        if (document.hidden) return;
        let denied = false;
        locate().then(function (where) {
            denied = Boolean(where.denied);
            const fields = where.latitude === undefined ? {} : where;
            return post(box.dataset.checkUrl, fields);
        }).then(function (data) {
            render(data.alert);
            if (!data.alert && denied) showHint();
        }).catch(function () {
            // Network hiccup: keep showing whatever was there and try again next time.
        });
    }

    check();
    setInterval(check, REFRESH_MS);
    document.addEventListener("visibilitychange", check);
})();
