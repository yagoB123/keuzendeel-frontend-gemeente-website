const menuButton = document.querySelector(".menu-button");
const navigation = document.querySelector(".main-navigation");
const searchForm = document.querySelector("#search-form");
const searchInput = document.querySelector("#site-search");
const searchStatus = document.querySelector("#search-status");
const servicesGrid = document.querySelector("#services-grid");
const projectsGrid = document.querySelector("#projects-grid");
const pagesGrid = document.querySelector("#pages-grid");
const newsGrid = document.querySelector("#news-grid");
const categoryFilter = document.querySelector("#service-category-filter");
const groupFilter = document.querySelector("#service-group-filter");

let services = [];

menuButton.addEventListener("click", () => {
  const isOpen = menuButton.getAttribute("aria-expanded") === "true";
  menuButton.setAttribute("aria-expanded", String(!isOpen));
  navigation.classList.toggle("is-open", !isOpen);
});

document.querySelector(".header-search").addEventListener("click", () => {
  searchInput.focus();
  document.querySelector(".hero").scrollIntoView({ behavior: "smooth" });
});

const contrastButton = document.querySelector("[data-high-contrast]");
contrastButton.addEventListener("click", () => {
  document.body.classList.toggle("high-contrast");
  contrastButton.setAttribute(
    "aria-pressed",
    String(document.body.classList.contains("high-contrast")),
  );
});

const textSizeButton = document.querySelector("[data-text-size]");
textSizeButton.addEventListener("click", () => {
  document.body.classList.toggle("large-text");
  textSizeButton.setAttribute(
    "aria-pressed",
    String(document.body.classList.contains("large-text")),
  );
});

searchForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const query = searchInput.value.trim();

  if (!query) {
    searchStatus.textContent = "Vul een zoekwoord in.";
    searchInput.focus();
    return;
  }

  window.location.href = `pages/search.html?q=${encodeURIComponent(query)}`;
});

function addText(parent, tagName, text, className) {
  const element = document.createElement(tagName);
  element.textContent = text;
  if (className) element.className = className;
  parent.append(element);
  return element;
}

function detailUrl(item) {
  return `pages/detail.html?slug=${encodeURIComponent(item.slug)}`;
}

function fillFilter(select, values, placeholder) {
  select.replaceChildren(new Option(placeholder, ""));
  [...new Set(values.filter(Boolean))]
    .sort((a, b) => a.localeCompare(b, "nl"))
    .forEach((value) => select.add(new Option(value, value)));
}

function renderServices() {
  const filtered = services.filter(
    (item) =>
      (!categoryFilter.value || item.category === categoryFilter.value) &&
      (!groupFilter.value || item.target_group === groupFilter.value),
  );
  servicesGrid.replaceChildren();

  if (!filtered.length) {
    addText(servicesGrid, "p", "Geen diensten gevonden voor deze filters.");
    return;
  }

  filtered.forEach((item) => {
    const link = document.createElement("a");
    link.className = "quick-link";
    link.href = detailUrl(item);
    const copy = document.createElement("span");
    copy.className = "quick-link-copy";
    addText(copy, "span", item.category || "Dienst", "quick-category");
    addText(copy, "strong", item.title);
    link.append(copy);
    addText(link, "span", "›", "quick-arrow");
    servicesGrid.append(link);
  });
}

async function loadNews() {
  try {
    const { items } = await window.OpmeerApi.request("/api/content/news");
    newsGrid.replaceChildren();
    if (!items.length) {
      addText(newsGrid, "p", "Er zijn nog geen nieuwsberichten gepubliceerd.");
      return;
    }

    items.forEach((item) => {
      const card = document.createElement("article");
      card.className = "news-card";
      addText(card, "p", item.category, "news-category");
      const time = addText(card, "time", item.published_at);
      time.dateTime = item.published_at;
      const heading = addText(card, "h3", "");
      const link = addText(heading, "a", item.title);
      link.href = detailUrl(item);
      addText(card, "p", item.summary);
      newsGrid.append(card);
    });
  } catch (error) {
    newsGrid.replaceChildren();
    addText(newsGrid, "p", error.message, "load-error");
  }
}

async function loadServices() {
  try {
    const result = await window.OpmeerApi.request("/api/content/services");
    services = result.items;
    fillFilter(categoryFilter, services.map((item) => item.category), "Alle thema's");
    fillFilter(groupFilter, services.map((item) => item.target_group), "Alle doelgroepen");
    renderServices();
  } catch (error) {
    servicesGrid.replaceChildren();
    addText(servicesGrid, "p", error.message, "load-error");
  }
}

async function loadProjects() {
  try {
    const { items } = await window.OpmeerApi.request("/api/content/projects");
    projectsGrid.replaceChildren();
    if (!items.length) {
      addText(projectsGrid, "p", "Er zijn nog geen projecten gepubliceerd.");
      return;
    }
    items.forEach((item) => {
      const link = document.createElement("a");
      link.href = detailUrl(item);
      addText(link, "strong", item.title);
      addText(link, "span", item.summary);
      addText(link, "em", "Meer informatie ›");
      projectsGrid.append(link);
    });
  } catch (error) {
    projectsGrid.replaceChildren();
    addText(projectsGrid, "p", error.message, "load-error");
  }
}

async function loadManagedPages() {
  try {
    const { items } = await window.OpmeerApi.request("/api/content/pages");
    pagesGrid.replaceChildren();
    items.forEach((item) => {
      const link = document.createElement("a");
      link.href = detailUrl(item);
      addText(link, "strong", item.title);
      addText(link, "span", item.summary);
      addText(link, "em", "Meer informatie ›");
      pagesGrid.append(link);
    });
  } catch (error) {
    pagesGrid.replaceChildren();
    addText(pagesGrid, "p", error.message, "load-error");
  }
}

categoryFilter.addEventListener("change", renderServices);
groupFilter.addEventListener("change", renderServices);

Promise.all([loadNews(), loadServices(), loadProjects(), loadManagedPages()]);
