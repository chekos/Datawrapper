// The buttons at the top of the gallery that show only the charts using one technique.
// docs/_ext/gallery_pages.py writes them, hidden. Without this script every chart shows.
(() => {
  const filter = document.querySelector(".gallery-filter");
  if (!filter) return;
  const status = document.querySelector(".gallery-filter-status");
  const buttons = [...filter.querySelectorAll("button")];
  const grids = [...document.querySelectorAll(".gallery-index")];

  const show = (chosen) => {
    let total = 0;
    for (const grid of grids) {
      let shown = 0;
      for (const card of grid.querySelectorAll(".gallery-card")) {
        const wanted = !chosen || card.classList.contains(chosen);
        card.hidden = !wanted;
        shown += wanted;
      }
      // Hide the heading too when a family has nothing to show.
      grid.closest("section").hidden = shown === 0;
      total += shown;
    }
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.shows === chosen));
    }
    status.textContent = chosen ? `Showing ${total} charts.` : "";
  };

  filter.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (button) show(button.dataset.shows);
  });

  // A link to one family, such as #maps, has to find it on the page.
  window.addEventListener("hashchange", () => {
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (target?.closest("section")?.hidden) {
      show("");
      target.scrollIntoView();
    }
  });

  filter.hidden = false;
})();
