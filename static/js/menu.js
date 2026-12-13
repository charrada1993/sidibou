/* Interactive Smart Menu Controller */
window.SmartMenu = (function () {
  const grid = document.getElementById("menuGrid");
  if (!grid) return {};

  const searchInput = document.getElementById("searchInput");
  const sortSelect = document.getElementById("sortSelect");
  const categoryPills = document.getElementById("categoryPills");
  const clearBtn = document.getElementById("clearFiltersBtn");
  const favToggle = document.getElementById("favoritesToggle");
  const unverifiedAlert = document.getElementById("unverifiedAlert");

  // Modal elements
  const modal = document.getElementById("dishModal");
  const closeModalBtn = document.getElementById("closeDishModal");
  const modalImg = document.getElementById("modalDishImg");
  const modalCat = document.getElementById("modalDishCategory");
  const modalTitle = document.getElementById("modalDishTitle");
  const modalPrice = document.getElementById("modalDishPrice");
  const modalBadges = document.getElementById("modalDishBadges");
  const modalDesc = document.getElementById("modalDishDesc");
  const modalIng = document.getElementById("modalDishIngredients");
  const modalAllergens = document.getElementById("modalDishAllergens");
  const modalOptWrap = document.getElementById("modalOptionsWrap");
  const modalOptList = document.getElementById("modalOptionsList");
  const modalAddBtn = document.getElementById("modalAddBtn");

  const tMenu = (window.App.t && window.App.t.menu) || {};
  const tBadges = (window.App.t && window.App.t.badges) || {};
  const esc = window.App.escapeHtml;
  const cur = window.App.currency();

  const urlParams = new URLSearchParams(window.location.search);
  let state = {
    category: urlParams.get("category") || "all",
    q: "",
    diet: new Set(),
    allergenAvoid: new Set(),
    sort: "popular",
    favoritesOnly: false,
  };

  let dishesCache = [];
  let favorites = new Set();
  try {
    const savedFav = JSON.parse(localStorage.getItem("sbs_favorites_v1") || "[]");
    if (Array.isArray(savedFav)) favorites = new Set(savedFav.map(Number));
  } catch (_) {}

  let activeDish = null;
  let activeOption = "";
  let activeExtraPrice = 0;

  function saveFavorites() {
    try {
      localStorage.setItem("sbs_favorites_v1", JSON.stringify([...favorites]));
    } catch (_) {}
  }

  function syncCategoryPills() {
    if (!categoryPills) return;
    categoryPills.querySelectorAll(".cat-pill").forEach((pill) => {
      pill.classList.toggle("active", pill.dataset.category === state.category);
    });
  }

  async function fetchDishes() {
    const params = new URLSearchParams({
      lang: window.App.lang(),
      category: state.category,
      q: state.q,
      diet: [...state.diet].join(","),
      allergen_free: [...state.allergenAvoid].join(","),
      sort: state.sort,
    });
    const res = await fetch(`/api/dishes?${params.toString()}`);
    const json = await res.json();
    if (!json.ok) {
      grid.innerHTML = `<div class="empty-state">${esc(tMenu.no_results || "Error")}</div>`;
      return;
    }
    dishesCache = json.data || [];

    if (unverifiedAlert) {
      if (json.unverified_excluded > 0) {
        unverifiedAlert.style.display = "block";
        unverifiedAlert.textContent = `ℹ️ ${json.unverified_excluded} ${tMenu.unverified_note || ""}`;
      } else {
        unverifiedAlert.style.display = "none";
      }
    }

    renderDishes();
    if (window.Recommendations) {
      window.Recommendations.load([...state.diet].join(","), [...favorites]);
    }
  }

  function renderDishes() {
    let list = dishesCache;
    if (state.favoritesOnly) {
      list = list.filter((d) => favorites.has(d.id));
    }

    if (list.length === 0) {
      grid.innerHTML = `<div class="empty-state">${esc(tMenu.no_results || "No dishes found")}</div>`;
      return;
    }

    grid.innerHTML = list.map((d) => {
      const isFav = favorites.has(d.id);
      const badgeLabel = d.badge_key && tBadges[d.badge_key] ? tBadges[d.badge_key] : "";
      const dietTags = [];
      if (d.dietary.vegetarian) dietTags.push(tMenu.diet_vegetarian);
      if (d.dietary.vegan) dietTags.push(tMenu.diet_vegan);
      if (d.dietary.spicy) dietTags.push("🌶 " + (tMenu.diet_spicy || "Spicy"));
      if (d.dietary.seafood) dietTags.push(tMenu.diet_seafood);

      return `
        <article class="dish-card" style="${d.is_available ? "" : "opacity:0.72;"}">
          <div class="dish-card-media" style="cursor:pointer;" data-open-dish="${d.id}">
            <img src="${esc(d.image || "/static/images/dorade.jpg")}" alt="${esc(d.name)}" loading="lazy">
            <div class="card-badges">
              ${badgeLabel ? `<span class="badge badge-gold">${esc(badgeLabel)}</span>` : ""}
              ${d.is_demo ? `<span class="badge badge-demo">${esc(tMenu.demo_tag || "Demo")}</span>` : ""}
              ${!d.is_available ? `<span class="badge badge-red">${esc(tMenu.unavailable || "Unavailable")}</span>` : ""}
            </div>
            <button type="button" class="fav-btn ${isFav ? "active" : ""}" data-fav-id="${d.id}" aria-label="${esc(tMenu.favorite || "Favorite")}">${isFav ? "♥" : "♡"}</button>
          </div>
          <div class="dish-card-body">
            <div class="dish-card-meta">
              <span>${esc(d.category_name)}</span>
              ${d.preparation_time ? `<span>⏱ ${d.preparation_time} ${esc(tMenu.prep_time || "min")}</span>` : ""}
            </div>
            <h3 class="dish-card-title" style="cursor:pointer;" data-open-dish="${d.id}">${esc(d.name)}</h3>
            <p class="dish-card-desc">${esc(d.short_description)}</p>
            ${dietTags.length ? `<div style="display:flex; flex-wrap:wrap; gap:.3rem;">${dietTags.map((tg) => `<span class="badge badge-muted">${esc(tg)}</span>`).join("")}</div>` : ""}
            <div class="dish-card-footer">
              <span class="price-tag">${esc(d.price)} ${esc(cur)}</span>
              <div class="card-actions">
                <button type="button" class="btn btn-outline-dark btn-sm" data-open-dish="${d.id}">${esc(tMenu.view_details || "Details")}</button>
                ${d.is_available ? `<button type="button" class="btn btn-primary btn-sm" data-add-dish="${d.id}">+</button>` : ""}
              </div>
            </div>
          </div>
        </article>
      `;
    }).join("");

    grid.querySelectorAll("[data-open-dish]").forEach((el) => {
      el.addEventListener("click", (e) => {
        if (e.target.closest("[data-fav-id]")) return;
        openModal(Number(el.dataset.openDish));
      });
    });

    grid.querySelectorAll("[data-add-dish]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const d = dishesCache.find((x) => x.id === Number(btn.dataset.addDish));
        if (d && window.Cart) window.Cart.addItem(d);
      });
    });

    grid.querySelectorAll("[data-fav-id]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        const id = Number(btn.dataset.favId);
        if (favorites.has(id)) favorites.delete(id);
        else favorites.add(id);
        saveFavorites();
        renderDishes();
      });
    });
  }

  async function openModal(dishId) {
    let dish = dishesCache.find((x) => x.id === dishId);
    try {
      const res = await fetch(`/api/dishes/${dishId}?lang=${window.App.lang()}&track=1`);
      const json = await res.json();
      if (json.ok && json.data) dish = json.data;
    } catch (_) {}
    if (!dish || !modal) return;

    activeDish = dish;
    activeOption = "";
    activeExtraPrice = 0;

    modalImg.src = dish.image || "/static/images/dorade.jpg";
    modalImg.alt = dish.name;
    modalCat.textContent = dish.category_name;
    modalTitle.textContent = dish.name;
    modalPrice.textContent = `${dish.price} ${cur}`;
    modalDesc.textContent = dish.description || dish.short_description;
    modalIng.textContent = dish.ingredients_text || "—";

    const badges = [];
    if (dish.is_demo) badges.push(`<span class="badge badge-demo">${esc(tMenu.demo_tag || "Demo")}</span>`);
    if (dish.image_is_illustrative) badges.push(`<span class="badge badge-muted">${esc(tMenu.illustrative_img || "Illustrative")}</span>`);
    if (dish.preparation_time) badges.push(`<span class="badge badge-muted">⏱ ${dish.preparation_time} ${esc(tMenu.prep_time || "min")}</span>`);
    if (!dish.is_available) badges.push(`<span class="badge badge-red">${esc(tMenu.unavailable || "Unavailable")}</span>`);
    modalBadges.innerHTML = badges.join("");

    if (dish.allergens_verified) {
      if (dish.allergens && dish.allergens.length > 0) {
        modalAllergens.innerHTML = dish.allergens.map((a) => `<span class="badge badge-muted">${esc(a.name)}</span>`).join("") +
          `<span class="badge badge-green">${esc(tMenu.allergens_verified || "Verified")}</span>`;
      } else {
        modalAllergens.innerHTML = `<span class="badge badge-green">${esc(tMenu.no_allergens || "None")}</span>`;
      }
    } else {
      modalAllergens.innerHTML = `<span class="badge badge-demo">${esc(tMenu.allergens_unverified || "Confirm with staff")}</span>`;
    }

    if (dish.options && dish.options.length > 0) {
      modalOptWrap.style.display = "block";
      modalOptList.innerHTML = dish.options.map((opt, idx) => {
        const extra = Number(opt.extra_price || 0);
        const label = `${opt.label}${extra > 0 ? ` (+${extra.toFixed(2)} ${cur})` : ""}`;
        return `<button type="button" class="option-pill" data-opt-idx="${idx}">${esc(label)}</button>`;
      }).join("");
      modalOptList.querySelectorAll("[data-opt-idx]").forEach((pill) => {
        pill.addEventListener("click", () => {
          modalOptList.querySelectorAll(".option-pill").forEach((p) => p.classList.remove("active"));
          pill.classList.add("active");
          const opt = dish.options[Number(pill.dataset.optIdx)];
          activeOption = opt.label;
          activeExtraPrice = Number(opt.extra_price || 0);
        });
      });
    } else {
      modalOptWrap.style.display = "none";
      modalOptList.innerHTML = "";
    }

    modalAddBtn.disabled = !dish.is_available;
    modalAddBtn.textContent = dish.is_available ? (tMenu.add_to_cart || "Add to cart") : (tMenu.unavailable || "Unavailable");
    modal.classList.add("open");
  }

  function closeModal() {
    if (modal) modal.classList.remove("open");
  }

  if (closeModalBtn) closeModalBtn.addEventListener("click", closeModal);
  if (modal) {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closeModal();
    });
  }
  if (modalAddBtn) {
    modalAddBtn.addEventListener("click", () => {
      if (!activeDish || !activeDish.is_available) return;
      if (window.Cart) window.Cart.addItem(activeDish, activeOption, activeExtraPrice);
      closeModal();
    });
  }

  let searchTimer = null;
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        state.q = searchInput.value.trim();
        fetchDishes();
      }, 180);
    });
  }

  if (sortSelect) {
    sortSelect.addEventListener("change", () => {
      state.sort = sortSelect.value;
      fetchDishes();
    });
  }

  if (categoryPills) {
    categoryPills.querySelectorAll(".cat-pill").forEach((pill) => {
      pill.addEventListener("click", () => {
        state.category = pill.dataset.category;
        syncCategoryPills();
        fetchDishes();
      });
    });
  }

  document.querySelectorAll("[data-diet]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const key = chip.dataset.diet;
      if (state.diet.has(key)) state.diet.delete(key);
      else state.diet.add(key);
      chip.classList.toggle("active", state.diet.has(key));
      fetchDishes();
    });
  });

  document.querySelectorAll("[data-allergen-avoid]").forEach((chip) => {
    chip.addEventListener("click", () => {
      const key = chip.dataset.allergenAvoid;
      if (state.allergenAvoid.has(key)) state.allergenAvoid.delete(key);
      else state.allergenAvoid.add(key);
      chip.classList.toggle("active", state.allergenAvoid.has(key));
      fetchDishes();
    });
  });

  if (favToggle) {
    favToggle.addEventListener("click", () => {
      state.favoritesOnly = !state.favoritesOnly;
      favToggle.classList.toggle("btn-primary", state.favoritesOnly);
      favToggle.classList.toggle("btn-outline-dark", !state.favoritesOnly);
      renderDishes();
    });
  }

  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      state = { category: "all", q: "", diet: new Set(), allergenAvoid: new Set(), sort: "popular", favoritesOnly: false };
      if (searchInput) searchInput.value = "";
      if (sortSelect) sortSelect.value = "popular";
      document.querySelectorAll("[data-diet], [data-allergen-avoid]").forEach((c) => c.classList.remove("active"));
      if (favToggle) {
        favToggle.classList.remove("btn-primary");
        favToggle.classList.add("btn-outline-dark");
      }
      syncCategoryPills();
      fetchDishes();
    });
  }

  syncCategoryPills();
  fetchDishes();
  return { openModal, fetchDishes };
})();
