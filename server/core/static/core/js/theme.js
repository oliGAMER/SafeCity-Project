// Light/dark toggle. Light is the default; a saved "dark" is applied in base.html's <head>
// before the page draws, so this file only keeps the button and the phone's top bar in step.
(function () {
    const root = document.documentElement;
    const meta = document.querySelector('meta[name="theme-color"]');
    const buttons = document.querySelectorAll("[data-theme-toggle]");

    function apply(dark) {
        if (dark) {
            root.setAttribute("data-bs-theme", "dark");
        } else {
            root.removeAttribute("data-bs-theme");
        }
        if (meta) meta.content = dark ? "#1c1917" : "#ffffff";
        buttons.forEach(function (button) {
            button.setAttribute("aria-pressed", dark ? "true" : "false");
        });
    }

    apply(root.getAttribute("data-bs-theme") === "dark");

    buttons.forEach(function (button) {
        button.addEventListener("click", function () {
            const dark = root.getAttribute("data-bs-theme") !== "dark";
            apply(dark);
            try {
                localStorage.setItem("sc-theme", dark ? "dark" : "light");
            } catch (e) {
                // Private browsing can block storage: the switch still works until the page reloads.
            }
        });
    });
})();
