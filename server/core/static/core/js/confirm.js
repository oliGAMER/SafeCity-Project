// "Are you sure?" step for critical actions (archive, edit, close, approve, reject).
// A submit button or form with data-confirm opens the SafeCity dialog instead of submitting;
// only "confirm" sends the form, with the same button (so formaction and name/value still work).
(function () {
    const dialogEl = document.getElementById("sc-confirm");
    if (!dialogEl || !window.bootstrap) return;
    const dialog = bootstrap.Modal.getOrCreateInstance(dialogEl);
    const titleEl = document.getElementById("sc-confirm-title");
    const bodyEl = document.getElementById("sc-confirm-body");
    const okButton = dialogEl.querySelector("[data-confirm-ok]");
    const cancelButton = dialogEl.querySelector("[data-confirm-cancel]");
    let pending = null;  // { form, submitter } waiting for an answer

    // Does any field differ from its saved value? Compared with what's saved on the server
    // (not with the page-load value), so it's still right after a save that failed validation.
    function watchedFieldChanged(el) {
        if (!el.dataset.confirmSaved) return false;
        const saved = JSON.parse(el.dataset.confirmSaved);
        return Object.keys(saved).some(function (selector) {
            const field = document.querySelector(selector);
            if (!field) return false;
            const now = field.value.trim();
            const before = String(saved[selector]).trim();
            if (field.type === "number" && now !== "" && before !== "") {
                return Number(now) !== Number(before);  // 24.86 and 24.860000 are the same pin
            }
            return now !== before;
        });
    }

    document.addEventListener("submit", function (event) {
        const form = event.target;
        const submitter = event.submitter || null;
        const source = (submitter && submitter.dataset.confirm !== undefined) ? submitter
            : (form.dataset.confirm !== undefined ? form : null);
        if (!source || form.dataset.confirmed === "yes") return;

        event.preventDefault();

        // A required field (like a reject reason) is empty: point to it instead of asking.
        const needed = source.dataset.confirmNeeds && document.querySelector(source.dataset.confirmNeeds);
        if (needed && !needed.value.trim()) {
            needed.setCustomValidity(source.dataset.confirmNeedsMessage || "Fill this in first.");
            needed.reportValidity();
            // Clear it once they type or leave the field, so it never blocks Approve.
            const clear = function () { needed.setCustomValidity(""); };
            needed.addEventListener("input", clear, { once: true });
            needed.addEventListener("blur", clear, { once: true });
            return;
        }

        pending = { form: form, submitter: submitter };
        titleEl.textContent = source.dataset.confirm || "Are you sure?";
        bodyEl.textContent = (watchedFieldChanged(source) && source.dataset.confirmChangedBody)
            || source.dataset.confirmBody || "";
        okButton.textContent = source.dataset.confirmOk || "Confirm";
        okButton.className = "btn " + (source.dataset.confirmDanger !== undefined ? "btn-emergency" : "btn-primary");
        okButton.disabled = false;
        dialog.show();
    }, true);

    // Cancel gets the focus, so pressing Enter by mistake doesn't confirm.
    dialogEl.addEventListener("shown.bs.modal", function () {
        cancelButton.focus();
    });

    dialogEl.addEventListener("hidden.bs.modal", function () {
        pending = null;
    });

    okButton.addEventListener("click", function () {
        if (!pending) return;
        const form = pending.form;
        const submitter = pending.submitter;
        okButton.disabled = true;  // one click only
        form.dataset.confirmed = "yes";
        if (form.requestSubmit) {
            form.requestSubmit(submitter);
        } else {
            // Older browsers: copy the button's name/value and formaction by hand.
            if (submitter && submitter.name) {
                const input = document.createElement("input");
                input.type = "hidden";
                input.name = submitter.name;
                input.value = submitter.value;
                form.appendChild(input);
            }
            if (submitter && submitter.hasAttribute("formaction")) form.action = submitter.formAction;
            form.submit();
        }
    });
})();
