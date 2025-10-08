document.addEventListener("DOMContentLoaded", () => {
    const modalTriggers = document.querySelectorAll("[data-modal-id]");
    let activeModal = null;
    let lastFocusedTrigger = null;

    function findModal(modalId) {
        if (!modalId) {
            return null;
        }
        return document.getElementById(modalId);
    }

    function openModal(modal, trigger) {
        if (!modal) {
            return;
        }

        modal.hidden = false;
        modal.classList.add("is-open");
        document.body.classList.add("modal-open");
        const dialog = modal.querySelector("[data-modal-dialog]");
        if (dialog instanceof HTMLElement) {
            dialog.focus();
        }
        activeModal = modal;
        lastFocusedTrigger = trigger instanceof HTMLElement ? trigger : null;
        if (trigger instanceof HTMLElement) {
            trigger.setAttribute("aria-expanded", "true");
        }
    }

    function closeModal(modal) {
        if (!modal) {
            return;
        }

        modal.classList.remove("is-open");
        modal.hidden = true;
        document.body.classList.remove("modal-open");
        if (lastFocusedTrigger instanceof HTMLElement) {
            lastFocusedTrigger.setAttribute("aria-expanded", "false");
            lastFocusedTrigger.focus();
        }
        activeModal = null;
    }

    modalTriggers.forEach((trigger) => {
        trigger.addEventListener("click", () => {
            const modal = findModal(trigger.dataset.modalId);
            openModal(modal, trigger);
        });
    });

    document.addEventListener("click", (event) => {
        const dismissControl = event.target instanceof HTMLElement
            ? event.target.closest("[data-modal-dismiss]")
            : null;
        if (dismissControl) {
            const modal = dismissControl.closest("[data-modal]");
            if (modal) {
                closeModal(modal);
            }
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && activeModal) {
            closeModal(activeModal);
        }
    });
});
