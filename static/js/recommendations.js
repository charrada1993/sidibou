/* Transparent Rule-Based Smart Recommendations */
window.Recommendations = (function () {
  const grid = document.getElementById("recGrid");
  const section = document.getElementById("recommendationsSection");
  const tabsWrap = document.getElementById("recTabs");
  let cachedSections = {};
  let activeTab = "for_you";

  function renderActiveTab() {
    if (!grid || !section) return;
    const list = cachedSections[activeTab] || [];
    if (list.length === 0) {
      grid.innerHTML = `<div style="grid-column:1/-1; color:var(--muted); font-size:0.86rem;">—</div>`;
      return;
    }
    const esc = window.App.escapeHtml;
    const cur = window.App.currency();
    grid.innerHTML = list.map((d) => `
      <button type="button" class="rec-card" data-open-dish="${d.id}">
        <img src="${esc(d.image || "/static/images/dorade.jpg")}" alt="${esc(d.name)}" loading="lazy">
        <div class="rec-card-info">
          <strong>${esc(d.name)}</strong>
          <span>${esc(d.price)} ${esc(cur)}</span>
        </div>
      </button>
    `).join("");

    grid.querySelectorAll("[data-open-dish]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (window.SmartMenu) window.SmartMenu.openModal(Number(btn.dataset.openDish));
      });
    });
  }

  if (tabsWrap) {
    tabsWrap.querySelectorAll("[data-rec-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.recTab;
        tabsWrap.querySelectorAll("[data-rec-tab]").forEach((b) => {
          b.classList.toggle("active", b === btn);
        });
        renderActiveTab();
      });
    });
  }

  async function load(diet = "", favorites = []) {
    if (!grid || !section) return;
    const params = new URLSearchParams({
      lang: window.App.lang(),
      diet,
      favorites: favorites.join(","),
    });
    try {
      const res = await fetch(`/api/recommendations?${params.toString()}`);
      const json = await res.json();
      if (!json.ok || !json.data || !json.data.sections) return;
      cachedSections = json.data.sections;
      const anyItems = Object.values(cachedSections).some((arr) => Array.isArray(arr) && arr.length > 0);
      if (!anyItems) {
        section.style.display = "none";
        return;
      }
      section.style.display = "block";
      renderActiveTab();
    } catch (_) {}
  }

  return { load };
})();
