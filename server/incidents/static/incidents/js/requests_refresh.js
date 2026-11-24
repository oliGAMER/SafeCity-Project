// Emergency requests (US-4.2): every 10 seconds, ask the server which requests are
// waiting. If the list changed (a new request arrived, or one was taken), reload the
// page so the volunteer sees it within 15 seconds. Pauses while the tab is hidden.
(function () {
    const box = document.getElementById("emergency-requests");
    if (!box || !window.fetch) return;
    const shown = box.dataset.pingIds;
    const REFRESH_MS = 10000;

    function check() {
        if (document.hidden) return;
        fetch(box.dataset.refreshUrl, { headers: { Accept: "application/json" } })
            .then(function (response) {
                return response.ok ? response.json() : Promise.reject(response.status);
            })
            .then(function (data) {
                if (data.pings.join() !== shown) window.location.reload();
            })
            .catch(function () {
                // Network hiccup: try again next time.
            });
    }

    setInterval(check, REFRESH_MS);
    document.addEventListener("visibilitychange", function () {
        if (!document.hidden) check();
    });
})();
