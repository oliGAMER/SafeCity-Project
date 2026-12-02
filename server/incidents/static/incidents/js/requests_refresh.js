// Emergency requests (US-4.2, US-4.3): every 10 seconds, ask the server which requests are
// listed and how each was answered. If that changed (a new request arrived, or another
// center took one), reload the page so the volunteer sees it within 15 seconds.
// Pauses while the tab is hidden.
// If the login has expired, reload so the login page shows; if the server can't be
// reached, show a warning instead of quietly showing an old list.
(function () {
    const box = document.getElementById("emergency-requests");
    if (!box || !window.fetch) return;
    const shown = box.dataset.pingIds;
    const warning = document.getElementById("requests-connection");
    const REFRESH_MS = 10000;

    function check() {
        if (document.hidden) return;
        fetch(box.dataset.refreshUrl, { headers: { Accept: "application/json" } })
            .then(function (response) {
                const isJson = (response.headers.get("Content-Type") || "").indexOf("application/json") !== -1;
                if (response.redirected || response.status === 401 || response.status === 403 || (response.ok && !isJson)) {
                    window.location.reload();  // Logged out: the reload shows the login page.
                    return null;
                }
                return response.ok ? response.json() : Promise.reject(response.status);
            })
            .then(function (data) {
                if (!data) return;
                warning.hidden = true;
                if (data.pings.join() !== shown) window.location.reload();
            })
            .catch(function () {
                warning.hidden = false;  // Server error or no connection: keep trying.
            });
    }

    setInterval(check, REFRESH_MS);
    document.addEventListener("visibilitychange", function () {
        if (!document.hidden) check();
    });
})();
