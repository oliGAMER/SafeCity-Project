// New emergency requests on any page (decided on #30, US-4.3): a volunteer sees a banner as
// soon as a request for one of their centers is waiting, e.g. while updating My centers.
// Checks on load and every 10 seconds (paused while the tab is hidden). The message only
// changes when the number changes, so screen readers announce it once, not on every check.
// Not used on the Emergency requests page itself, which lists the requests.
(function () {
    const box = document.getElementById("requests-alert");
    if (!box || !window.fetch || document.getElementById("emergency-requests")) return;
    const message = box.querySelector("[data-requests-message]");
    const REFRESH_MS = 10000;
    let shown = 0;

    function show(waiting) {
        if (waiting === shown) return;
        shown = waiting;
        box.hidden = waiting === 0;
        message.textContent = waiting === 1
            ? "1 emergency request is waiting for an answer."
            : waiting + " emergency requests are waiting for an answer.";
    }

    function check() {
        if (document.hidden) return;
        fetch(box.dataset.refreshUrl, { headers: { Accept: "application/json" } })
            .then(function (response) { return response.ok ? response.json() : null; })
            .then(function (data) {
                if (data && typeof data.waiting === "number") show(data.waiting);
            })
            .catch(function () {});  // Logged out or offline: the next check tries again.
    }

    check();
    setInterval(check, REFRESH_MS);
    document.addEventListener("visibilitychange", function () {
        if (!document.hidden) check();
    });
})();
