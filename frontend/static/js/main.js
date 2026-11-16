/**
 * CampusRecover - Client-Side JavaScript
 * Starter script providing UI interactions and form helpers.
 */

document.addEventListener("DOMContentLoaded", () => {
    console.log("CampusRecover UI initialized successfully.");

    // Auto-dismiss alert notifications after 5 seconds
    const alerts = document.querySelectorAll(".alert-dismissible");
    alerts.forEach((alert) => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });

    // Starter image file preview listener (ready for Phase 2 image upload)
    const photoInputs = document.querySelectorAll("input[type='file'][accept*='image']");
    photoInputs.forEach((input) => {
        input.addEventListener("change", (e) => {
            const file = e.target.files[0];
            if (file) {
                console.log(`Image selected: ${file.name} (${Math.round(file.size / 1024)} KB)`);
            }
        });
    });
});
