document.addEventListener("DOMContentLoaded", () => {
    const target = document.getElementById("time-json");
    const button = document.getElementById("refresh-button");

    async function fetchTime() {
        target.textContent = "Loading…";

        try {
            const response = await fetch(target.dataset.endpoint);
            if (!response.ok) {
                throw new Error(`Request failed with status ${response.status}`);
            }
            const payload = await response.json();
            target.textContent = JSON.stringify(payload, null, 2);
        } catch (error) {
            target.textContent = error.message;
        }
    }

    if (button && target) {
        button.addEventListener("click", fetchTime);
        fetchTime();
    }
});

