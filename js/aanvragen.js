const requestForm = document.querySelector("#citizen-request-form");
const requestType = document.querySelector("#request-type");
const locationField = document.querySelector("#request-location-field");
const locationInput = document.querySelector("#request-location");
const dateField = document.querySelector("#request-date-field");
const dateInput = document.querySelector("#request-date");
const requestStatus = document.querySelector("#request-status");

function updateRequestFields() {
  const isAppointment = requestType.value === "appointment";
  locationField.hidden = isAppointment;
  locationInput.required = !isAppointment;
  dateField.hidden = !isAppointment;
  dateInput.required = isAppointment;
}

requestType.addEventListener("change", updateRequestFields);
updateRequestFields();

requestForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  requestStatus.textContent = "";

  try {
    await window.OpmeerApi.initialize();
    const result = await window.OpmeerApi.request("/api/submissions", {
      method: "POST",
      body: JSON.stringify({
        type: requestType.value,
        name: document.querySelector("#request-name").value.trim(),
        email: document.querySelector("#request-email").value.trim(),
        phone: document.querySelector("#request-phone").value.trim(),
        location: locationInput.value.trim(),
        requestedDate: dateInput.value,
        message: document.querySelector("#request-message").value.trim(),
        privacyAccepted: document.querySelector("#request-consent").checked,
      }),
    });
    requestStatus.textContent = `${result.message} Referentienummer: ${result.reference}`;
    requestForm.reset();
    updateRequestFields();
  } catch (error) {
    requestStatus.textContent = error.message;
  }
});
