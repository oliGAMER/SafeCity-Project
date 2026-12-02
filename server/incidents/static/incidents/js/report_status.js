// Reporter's status page (US-4.3): every 10 seconds, ask the server whether anything changed
// (a center accepted, or no center is left to answer) and reload to show it, so the reporter
// sees it within 15 seconds. Pauses while the tab is hidden and checks again when it comes back.
// If the server can't be reached, say so instead of quietly showing an old status.
// A resolved (US-4.5) or archived (US-4.8) report won't change again, so its page doesn't check.
(function () {
    const box = document.getElementById("report-status");
    if (!box || !window.fetch || "final" in box.dataset) return;
    const warning = document.getElementById("status-connection");
    const REFRESH_MS = 10000;

    function check() {
        if (document.hidden) return;
        fetch(box.dataset.statusUrl, { headers: { Accept: "application/json" } })
            .then(function (response) {
                return response.ok ? response.json() : Promise.reject(response.status);
            })
            .then(function (data) {
                warning.hidden = true;
                if (data.state !== box.dataset.state) window.location.reload();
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
