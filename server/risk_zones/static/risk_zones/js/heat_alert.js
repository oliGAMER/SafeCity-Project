// Heat warning banner and check-in prompt on the worker's home page (US-3.4).
// Asks the browser for the worker's location and sends it to the server, which also knows
// the worker's saved work area. If location is unavailable or refused, the server still
// checks the work area. The banner appears when a Warning or Emergency zone covers the worker.
// Checks again every minute, but only rebuilds the banner when something in it changed, so
// screen readers don't re-announce it and a half-finished action isn't wiped.
// Without JavaScript the home page simply shows no banner.
(function () {
    const box = document.getElementById("heat-alert");
    if (!box || !window.fetch) return;

    const REFRESH_MS = 60000;
    const csrf = box.dataset.csrf;
    const helpUrl = box.dataset.helpUrl || "";   // the Report an emergency form (US-4.1)

    let shown = null;          // key of what the box shows now: an alert, "hint", or null (empty)
    let distanceNode = null;   // the distance text, refreshed in place as the worker moves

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

    function goToHelp() {
        window.location.assign(helpUrl);
    }

    // Everything that should make the banner rebuild. The distance is left out on purpose:
    // it drifts as the worker moves and is updated in place instead.
    function keyOf(alert) {
        const center = alert.center
            ? [alert.center.name, alert.center.latitude, alert.center.longitude, alert.center.distance_from]
            : null;
        return JSON.stringify([
            alert.zone.id, alert.zone.name, alert.zone.severity, alert.zone.heat_index, alert.basis,
            center, alert.check_in.answered, alert.check_in.response,
        ]);
    }

    function distanceText(center) {
        return center.distance_from === "zone_center"
            ? ", about " + center.distance_km + " km from the zone\u2019s center. "
            : ", " + center.distance_km + " km away. ";
    }

    function checkInArea(alert) {
        const area = el("div", "mt-3");
        const checkIn = alert.check_in;
        if (checkIn.answered) {
            if (checkIn.response === "help") {
                const note = el("p", "mb-0", "You asked for help. If you still need it, ");
                if (helpUrl) {
                    const link = el("a", "alert-link", "report an emergency");
                    link.href = helpUrl;
                    note.appendChild(link);
                    note.appendChild(document.createTextNode(" or call Rescue 1122 or Edhi 115 below."));
                } else {
                    note.appendChild(document.createTextNode("call Rescue 1122 or Edhi 115 below."));
                }
                area.appendChild(note);
            } else {
                area.appendChild(el("p", "mb-0", "You checked in: you\u2019re OK. Keep drinking water."));
            }
            return area;
        }
        area.appendChild(el("p", "fw-semibold mb-2", "Are you OK?"));
        const buttons = el("div", "d-grid gap-2 d-sm-flex");
        const setDisabled = function (disabled) {
            buttons.querySelectorAll("button").forEach(function (b) { b.disabled = disabled; });
        };

        const ok = el("button", "btn btn-primary", "I\u2019m OK");
        ok.type = "button";
        ok.addEventListener("click", function () {
            setDisabled(true);
            post(checkIn.respond_url, { response: "ok" }).then(function () {
                checkIn.answered = true;
                checkIn.response = "ok";
                render(alert);
            }).catch(function () {
                setDisabled(false);
                area.appendChild(el("p", "text-danger mt-2 mb-0", "Could not save your answer. Try again."));
            });
        });

        const help = el("button", "btn btn-emergency", "I need help");
        help.type = "button";
        help.addEventListener("click", function () {
            setDisabled(true);
            // Someone asking for help must never be stuck on a failed save: log it if we can,
            // then open the emergency report form either way.
            post(checkIn.respond_url, { response: "help" }).then(
                function () { checkIn.answered = true; checkIn.response = "help"; },
                function () {}
            ).then(function () {
                if (helpUrl) { goToHelp(); return; }
                render(alert);
                const emergency = document.getElementById("emergency-title");
                if (emergency) emergency.scrollIntoView({ behavior: "smooth", block: "center" });
            });
        });

        buttons.appendChild(ok);
        buttons.appendChild(help);
        area.appendChild(buttons);
        if (helpUrl) {
            area.appendChild(el("p", "form-text mb-0 mt-2",
                "\u201cI need help\u201d takes you to the emergency report form."));
        }
        return area;
    }

    function render(alert) {
        const key = keyOf(alert);
        if (key === shown) {
            if (distanceNode && alert.center) distanceNode.nodeValue = distanceText(alert.center);
            return;   // nothing changed: leave the banner alone
        }
        shown = key;
        distanceNode = null;
        box.replaceChildren();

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
            near.appendChild(document.createTextNode(alert.center.distance_from === "zone_center"
                ? "Nearest open cooling center to this zone: " : "Nearest open cooling center: "));
            near.appendChild(el("strong", "", alert.center.name));
            distanceNode = document.createTextNode(distanceText(alert.center));
            near.appendChild(distanceNode);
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

    function clear() {
        if (shown === null) return;
        shown = null;
        distanceNode = null;
        box.replaceChildren();
        box.hidden = true;
    }

    function showHint() {
        if (shown === "hint") return;
        shown = "hint";
        distanceNode = null;
        box.replaceChildren(el("p", "form-text mb-0",
            "Allow location access to see heat warnings for where you are. Warnings for your saved work area still appear."));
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
            if (data.alert) render(data.alert);
            else if (denied) showHint();
            else clear();
        }).catch(function () {
            // Network hiccup: keep showing whatever was there and try again next time.
        });
    }

    check();
    setInterval(check, REFRESH_MS);
    document.addEventListener("visibilitychange", check);
})();
