const slug = new URLSearchParams(window.location.search).get("slug");
const title = document.querySelector("#detail-title");
const introduction = document.querySelector("#detail-introduction");
const content = document.querySelector("#detail-content");
const kicker = document.querySelector("#detail-kicker");

async function loadDetail() {
  if (!slug) {
    title.textContent = "Pagina niet gevonden";
    introduction.textContent = "Kies een onderwerp via de homepage of gebruik de zoekfunctie.";
    return;
  }

  try {
    const result = await window.OpmeerApi.request(
      `/api/content/by-slug/${encodeURIComponent(slug)}`,
    );
    const item = result.item;
    document.title = `${item.title} - Gemeente Opmeer`;
    title.textContent = item.title;
    introduction.textContent = item.summary;
    kicker.textContent = item.category || "GEMEENTE OPMEER";
    content.replaceChildren();

    if (item.image_url) {
      const image = document.createElement("img");
      image.src = item.image_url;
      image.alt = "";
      image.className = "detail-image";
      content.append(image);
    }

    if (item.body) {
      const body = document.createElement("p");
      body.textContent = item.body;
      content.append(body);
    }

    const back = document.createElement("a");
    back.className = "detail-action";
    back.href = "../index.html";
    back.textContent = "Terug naar overzicht";
    content.append(back);
  } catch (error) {
    title.textContent = "Pagina niet beschikbaar";
    introduction.textContent = error.message;
    content.replaceChildren();
  }
}

loadDetail();
