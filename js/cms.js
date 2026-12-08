const contentForm = document.querySelector("#cms-content-form");
const contentList = document.querySelector("#cms-content-list");
const contentMessage = document.querySelector("#cms-status-message");
const submissionMessage = document.querySelector("#cms-submission-status");
const editId = document.querySelector("#cms-edit-id");
const typeInput = document.querySelector("#cms-type");
const statusInput = document.querySelector("#cms-status");
const dateInput = document.querySelector("#cms-date");
const titleInput = document.querySelector("#cms-title");
const slugInput = document.querySelector("#cms-slug");
const categoryInput = document.querySelector("#cms-category");
const groupInput = document.querySelector("#cms-target-group");
const summaryInput = document.querySelector("#cms-summary");
const bodyInput = document.querySelector("#cms-body");
const keywordsInput = document.querySelector("#cms-keywords");
const imageInput = document.querySelector("#cms-image");
const imageFileInput = document.querySelector("#cms-image-file");
const imageStatus = document.querySelector("#cms-image-status");
const contentListFilter = document.querySelector("#cms-list-filter");
const submissionsList = document.querySelector("#cms-submissions-list");

function appendText(parent, tag, value, className) {
  const element = document.createElement(tag);
  element.textContent = value;
  if (className) element.className = className;
  parent.append(element);
  return element;
}

function resetContentForm() {
  contentForm.reset();
  editId.value = "";
  dateInput.value = new Date().toISOString().slice(0, 10);
  document.querySelector("#cms-content-title").textContent = "Nieuws, diensten en projecten";
  document.querySelector("#cms-cancel-edit").hidden = true;
}

async function loadContent() {
  try {
    const type = contentListFilter.value;
    const result = await window.OpmeerApi.request(`/api/content/${type}?all=1`);
    contentList.replaceChildren();
    if (!result.items.length) {
      appendText(contentList, "p", "Er is nog geen inhoud voor dit onderdeel.");
      return;
    }

    result.items.forEach((item) => {
      const card = document.createElement("article");
      card.className = "cms-news-item";
      const details = document.createElement("div");
      appendText(details, "h3", item.title);
      appendText(
        details,
        "p",
        `${item.status === "published" ? "Gepubliceerd" : "Concept"} - ${item.category || "Geen thema"} - ${item.published_at}`,
      );
      appendText(details, "p", item.summary);
      if (item.image_url) appendText(details, "p", `Afbeelding: ${item.image_url}`);

      const actions = document.createElement("div");
      actions.className = "cms-news-actions";
      const edit = appendText(actions, "button", "Bewerken");
      edit.type = "button";
      edit.dataset.edit = String(item.id);
      const remove = appendText(actions, "button", "Verwijderen");
      remove.type = "button";
      remove.dataset.delete = String(item.id);
      card.append(details, actions);
      contentList.append(card);
    });
  } catch (error) {
    contentList.replaceChildren();
    appendText(contentList, "p", error.message, "load-error");
  }
}

function contentPayload() {
  return {
    title: titleInput.value.trim(),
    slug: slugInput.value.trim(),
    summary: summaryInput.value.trim(),
    category: categoryInput.value.trim(),
    target_group: groupInput.value.trim(),
    body: bodyInput.value.trim(),
    keywords: keywordsInput.value.trim(),
    status: statusInput.value,
    published_at: dateInput.value,
    image_url: imageInput.value.trim(),
  };
}

contentForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  contentMessage.textContent = "";
  const id = editId.value;
  const type = typeInput.value;

  try {
    if (id) {
      await window.OpmeerApi.request(`/api/content/${type}/${id}`, {
        method: "PUT",
        body: JSON.stringify(contentPayload()),
      });
      contentMessage.textContent = "De pagina is bijgewerkt.";
    } else {
      await window.OpmeerApi.request(`/api/content/${type}`, {
        method: "POST",
        body: JSON.stringify(contentPayload()),
      });
      contentMessage.textContent = "De pagina is aangemaakt.";
    }
    resetContentForm();
    contentListFilter.value = type;
    await loadContent();
  } catch (error) {
    contentMessage.textContent = error.message;
  }
});

contentList.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  const type = contentListFilter.value;

  if (button.dataset.edit) {
    try {
      const result = await window.OpmeerApi.request(`/api/content/${type}?all=1`);
      const item = result.items.find((entry) => String(entry.id) === button.dataset.edit);
      if (!item) throw new Error("Deze pagina is niet meer beschikbaar.");
      editId.value = String(item.id);
      typeInput.value = item.type;
      statusInput.value = item.status;
      dateInput.value = item.published_at;
      titleInput.value = item.title;
      slugInput.value = item.slug;
      categoryInput.value = item.category;
      groupInput.value = item.target_group;
      summaryInput.value = item.summary;
      bodyInput.value = item.body;
      keywordsInput.value = item.keywords;
      imageInput.value = item.image_url;
      document.querySelector("#cms-content-title").textContent = "Pagina bewerken";
      document.querySelector("#cms-cancel-edit").hidden = false;
      titleInput.focus();
    } catch (error) {
      contentMessage.textContent = error.message;
    }
    return;
  }

  if (button.dataset.delete && window.confirm("Weet u zeker dat u deze pagina wilt verwijderen?")) {
    try {
      await window.OpmeerApi.request(`/api/content/${type}/${button.dataset.delete}`, {
        method: "DELETE",
      });
      contentMessage.textContent = "De pagina is verwijderd.";
      await loadContent();
    } catch (error) {
      contentMessage.textContent = error.message;
    }
  }
});

contentListFilter.addEventListener("change", loadContent);
document.querySelector("#cms-cancel-edit").addEventListener("click", resetContentForm);
imageFileInput.addEventListener("change", async () => {
  const file = imageFileInput.files[0];
  imageStatus.textContent = "";
  if (!file) return;
  const upload = new FormData();
  upload.append("image", file);
  try {
    const result = await window.OpmeerApi.request("/api/admin/images", {
      method: "POST",
      body: upload,
    });
    imageInput.value = result.image_url;
    imageStatus.textContent = "Afbeelding geüpload. Sla de pagina op om deze te gebruiken.";
  } catch (error) {
    imageStatus.textContent = error.message;
    imageFileInput.value = "";
  }
});

function submissionStatusOptions(selected) {
  const options = [
    ["received", "Ontvangen"],
    ["in_progress", "In behandeling"],
    ["completed", "Afgehandeld"],
    ["rejected", "Afgewezen"],
  ];
  return options.map(([value, label]) => {
    const option = new Option(label, value);
    option.selected = value === selected;
    return option;
  });
}

async function loadSubmissions() {
  try {
    const result = await window.OpmeerApi.request("/api/admin/submissions");
    submissionsList.replaceChildren();
    if (!result.items.length) {
      appendText(submissionsList, "p", "Er zijn nog geen inwonersinzendingen.");
      return;
    }

    result.items.forEach((item) => {
      const card = document.createElement("article");
      card.className = "cms-news-item";
      const details = document.createElement("div");
      appendText(details, "h3", item.type === "report" ? "Melding openbare ruimte" : "Afspraakaanvraag");
      appendText(details, "p", `${item.name} - ${item.email}${item.phone ? ` - ${item.phone}` : ""}`);
      if (item.location) appendText(details, "p", `Locatie: ${item.location}`);
      if (item.requested_date) appendText(details, "p", `Gewenste datum: ${item.requested_date}`);
      appendText(details, "p", item.message);
      appendText(details, "p", `Ontvangen: ${item.created_at}`);

      const actions = document.createElement("div");
      actions.className = "cms-submission-actions";
      const status = document.createElement("select");
      status.setAttribute("aria-label", `Status van inzending ${item.id}`);
      status.replaceChildren(...submissionStatusOptions(item.status));
      status.addEventListener("change", async () => {
        try {
          await window.OpmeerApi.request(`/api/admin/submissions/${item.id}`, {
            method: "PATCH",
            body: JSON.stringify({ status: status.value }),
          });
          submissionMessage.textContent = "De afhandelstatus is opgeslagen.";
        } catch (error) {
          submissionMessage.textContent = error.message;
        }
      });
      const remove = appendText(actions, "button", "Verwijderen");
      remove.type = "button";
      remove.addEventListener("click", async () => {
        if (!window.confirm("Weet u zeker dat u deze inzending wilt verwijderen?")) return;
        try {
          await window.OpmeerApi.request(`/api/admin/submissions/${item.id}`, {
            method: "DELETE",
          });
          submissionMessage.textContent = "De inzending is verwijderd.";
          await loadSubmissions();
        } catch (error) {
          submissionMessage.textContent = error.message;
        }
      });
      actions.append(status);
      card.append(details, actions);
      submissionsList.append(card);
    });
  } catch (error) {
    submissionsList.replaceChildren();
    appendText(submissionsList, "p", error.message, "load-error");
  }
}

document.querySelectorAll("[data-cms-panel]").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll("[data-cms-panel]").forEach((otherTab) => {
      const selected = otherTab === tab;
      otherTab.classList.toggle("is-active", selected);
      otherTab.removeAttribute("aria-current");
      if (selected) otherTab.setAttribute("aria-current", "page");
      document.querySelector(`#${otherTab.dataset.cmsPanel}`).hidden = !selected;
    });
    if (tab.dataset.cmsPanel === "submissions-panel") loadSubmissions();
  });
});

document.querySelector("#cms-logout").addEventListener("click", async () => {
  try {
    await window.OpmeerApi.request("/api/logout", { method: "POST" });
    window.location.replace("login.html");
  } catch (error) {
    submissionMessage.textContent = error.message;
  }
});

async function startCms() {
  try {
    const session = await window.OpmeerApi.initialize();
    if (!session.user) {
      window.location.replace("login.html");
      return;
    }
    document.querySelector("#cms-current-user").textContent =
      `${session.user.username} (${session.user.role})`;
    dateInput.value = new Date().toISOString().slice(0, 10);
    await loadContent();
  } catch (error) {
    contentMessage.textContent = error.message;
  }
}

startCms();
