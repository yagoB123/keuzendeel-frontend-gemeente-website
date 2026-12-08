(function () {
  let csrfToken = "";
  const backendUnavailable =
    "De Flask-backend is niet bereikbaar. Start `python backend\\app.py` vanuit de projectmap en open http://127.0.0.1:5000/. Live Server ondersteunt deze API niet.";

  async function fetchApi(path, options) {
    let response;
    try {
      response = await fetch(path, options);
    } catch (_error) {
      throw new Error(backendUnavailable);
    }

    if (!response.headers.get("content-type")?.includes("application/json")) {
      throw new Error(backendUnavailable);
    }

    try {
      return { response, result: await response.json() };
    } catch (_error) {
      throw new Error(backendUnavailable);
    }
  }

  async function initialize() {
    const { response, result } = await fetchApi("/api/session", {
      credentials: "same-origin",
    });
    if (!response.ok) {
      throw new Error(result.message || "De verbinding met de server is mislukt.");
    }
    csrfToken = result.csrfToken;
    return result;
  }

  async function request(path, options) {
    const settings = options || {};
    const method = (settings.method || "GET").toUpperCase();
    const headers = new Headers(settings.headers || {});

    if (method !== "GET" && method !== "HEAD") {
      if (!csrfToken) await initialize();
      headers.set("X-CSRF-Token", csrfToken);
    }
    if (settings.body && !(settings.body instanceof FormData)) {
      headers.set("Content-Type", "application/json");
    }

    const { response, result } = await fetchApi(path, {
      ...settings,
      method,
      headers,
      credentials: "same-origin",
    });
    if (!response.ok) {
      throw new Error(result.message || "De aanvraag kon niet worden verwerkt.");
    }
    if (result.csrfToken) csrfToken = result.csrfToken;
    return result;
  }

  window.OpmeerApi = { initialize, request };
})();
