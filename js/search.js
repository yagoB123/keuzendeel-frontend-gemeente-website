const params = new URLSearchParams(window.location.search);
const initialQuery = params.get("q") || "";
const input = document.querySelector("#page-search-input");
const form = document.querySelector("#page-search-form");
const resultContainer = document.querySelector("#search-results");
const summary = document.querySelector("#result-summary");

input.value = initialQuery;

function renderResults(items, query) {
  resultContainer.replaceChildren();
  summary.textContent =
    items.length === 1
      ? `1 resultaat voor "${query}"`
      : `${items.length} resultaten voor "${query}"`;

  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "no-results";
    empty.textContent = "Geen resultaten gevonden. Probeer bijvoorbeeld: paspoort, belasting, afval of wonen.";
    resultContainer.append(empty);
    return;
  }

  items.forEach((item) => {
    const article = document.createElement("article");
    article.className = "search-result";
    const heading = document.createElement("h2");
    const link = document.createElement("a");
    link.href = `detail.html?slug=${encodeURIComponent(item.slug)}`;
    link.textContent = item.title;
    heading.append(link);
    const description = document.createElement("p");
    description.textContent = item.summary;
    article.append(heading, description);
    resultContainer.append(article);
  });
}

async function runSearch(query) {
  if (!query.trim()) {
    summary.textContent = "Vul een zoekwoord in.";
    resultContainer.replaceChildren();
    input.focus();
    return;
  }

  summary.textContent = "Zoekresultaten laden...";
  try {
    const result = await window.OpmeerApi.request(`/api/search?q=${encodeURIComponent(query)}`);
    renderResults(result.items, query);
    const newUrl = new URL(window.location.href);
    newUrl.searchParams.set("q", query);
    window.history.replaceState({}, "", newUrl);
  } catch (error) {
    summary.textContent = error.message;
    resultContainer.replaceChildren();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  runSearch(input.value.trim());
});

if (initialQuery) runSearch(initialQuery);
