const loginForm = document.querySelector("#employee-login-form");
const loginStatus = document.querySelector("#employee-login-status");
const passwordField = document.querySelector("#employee-password");

async function prepareLogin() {
  try {
    const session = await window.OpmeerApi.initialize();
    if (session.user) window.location.replace("cms.html");
  } catch (error) {
    loginStatus.textContent = error.message;
  }
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginStatus.textContent = "";

  try {
    await window.OpmeerApi.request("/api/login", {
      method: "POST",
      body: JSON.stringify({
        username: document.querySelector("#employee-username").value.trim(),
        password: passwordField.value,
      }),
    });
    passwordField.value = "";
    window.location.href = "cms.html";
  } catch (error) {
    loginStatus.textContent = error.message;
  }
});

prepareLogin();
