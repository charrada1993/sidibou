/* Admin Dashboard Controller */
window.AdminApp = (function () {
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const csrfToken = csrfMeta ? csrfMeta.content : "";

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function toast(msg) {
    const c = document.getElementById("toastContainer");
    if (!c) return;
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => el.remove(), 3000);
  }

  async function api(url, opts = {}) {
    const headers = Object.assign({}, opts.headers || {});
    if (opts.method && opts.method !== "GET") {
      headers["X-CSRF-Token"] = csrfToken;
    }
    if (opts.body && !(opts.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }
    const res = await fetch(url, Object.assign({}, opts, { headers }));
    const json = await res.json().catch(() => ({ ok: false, error: "Invalid server response" }));
    if (res.status === 401) {
      window.location.href = "/admin/login";
      throw new Error("Unauthorized");
    }
    return { res, json };
  }

  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      await api("/api/admin/logout", { method: "POST" });
      window.location.href = "/admin/login";
    });
  }

  // ---- Dashboard ----
  async function loadDashboard() {
    const { json } = await api("/api/admin/dashboard");
    if (!json.ok) return;
    const k = json.data.kpis;
    const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
    set("kpiTotalDishes", k.total_dishes);
    set("kpiAvailDishes", k.available_dishes);
    set("kpiUnavailDishes", k.unavailable_dishes);
    set("kpiPendingOrders", k.pending_orders);
    set("kpiTotalOrders", k.total_orders);
    set("kpiCompletedOrders", k.completed_orders);
    set("kpiQrScans", k.total_qr_scans);
    set("kpiRevenue", `${k.total_revenue} TND`);

    const ob = document.getElementById("recentOrdersBody");
    if (ob) {
      const orders = json.data.recent_orders || [];
      ob.innerHTML = orders.length
        ? orders.map((o) => `<tr><td><strong>${esc(o.order_number)}</strong></td><td>${esc(o.table_name || "—")}</td><td>${esc(o.total)} ${esc(o.currency)}</td><td><span class="badge badge-blue">${esc(o.status)}</span></td></tr>`).join("")
        : `<tr><td colspan="4">Aucune commande pour le moment.</td></tr>`;
    }

    const pop = document.getElementById("popularDishesList");
    if (pop) {
      pop.innerHTML = (json.data.popular_dishes || []).map((d) => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:.55rem .75rem; background:#F8FAFB; border-radius:10px;">
          <div><strong>${esc(d.name)}</strong><div style="font-size:0.78rem; color:var(--muted);">${esc(d.price)} TND</div></div>
          <span class="badge badge-gold">${d.view_count} vues</span>
        </div>
      `).join("");
    }

    const act = await api("/api/admin/activity");
    const ab = document.getElementById("activityBody");
    if (ab && act.json.ok) {
      ab.innerHTML = (act.json.data || []).slice(0, 10).map((l) => `
        <tr><td>${esc((l.created_at || "").replace("T", " ").slice(0, 16))}</td><td>${esc(l.username)}</td><td><span class="badge badge-muted">${esc(l.action)}</span></td><td>${esc(l.details)}</td></tr>
      `).join("");
    }
  }

  // ---- Dishes CRUD ----
  function initDishesPage() {
    const tbody = document.getElementById("dishesTableBody");
    const panel = document.getElementById("dishFormPanel");
    const form = document.getElementById("dishForm");
    const title = document.getElementById("dishFormTitle");
    let cache = [];

    function resetForm() {
      form.reset();
      document.getElementById("dishId").value = "";
      document.getElementById("dishAvailable").checked = true;
      title.textContent = "Ajouter un plat";
    }

    async function load() {
      const { json } = await api("/api/admin/dishes");
      if (!json.ok) return;
      cache = json.data || [];
      tbody.innerHTML = cache.map((d) => `
        <tr>
          <td><img src="${esc(d.image || "/static/images/dorade.jpg")}" class="thumb" alt=""></td>
          <td><strong>${esc(d.name)}</strong>${d.is_demo ? ' <span class="badge badge-demo">Démo</span>' : ""}</td>
          <td>${esc(d.category_name)}</td>
          <td><strong>${esc(d.price)} TND</strong></td>
          <td>
            <span class="badge ${d.is_available && !d.is_hidden ? "badge-green" : "badge-red"}">
              ${d.is_hidden ? "Masqué" : (d.is_available ? "Disponible" : "Indisponible")}
            </span>
          </td>
          <td>${d.view_count}</td>
          <td style="white-space:nowrap;">
            <button type="button" class="btn btn-outline-dark btn-sm" data-toggle="${d.id}" data-avail="${d.is_available ? 1 : 0}">${d.is_available ? "Pause" : "Activer"}</button>
            <button type="button" class="btn btn-outline-dark btn-sm" data-edit="${d.id}">Éditer</button>
            <button type="button" class="btn btn-outline-dark btn-sm" data-del="${d.id}" style="color:var(--danger);">Suppr.</button>
          </td>
        </tr>
      `).join("");

      tbody.querySelectorAll("[data-toggle]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const id = btn.dataset.toggle;
          const next = btn.dataset.avail !== "1";
          const { json: r } = await api(`/api/admin/dishes/${id}`, {
            method: "PUT",
            body: JSON.stringify({ is_available: next }),
          });
          if (r.ok) { toast("Disponibilité mise à jour"); load(); }
        });
      });

      tbody.querySelectorAll("[data-edit]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const d = cache.find((x) => x.id === Number(btn.dataset.edit));
          if (!d) return;
          document.getElementById("dishId").value = d.id;
          document.getElementById("dishName").value = d.name;
          document.getElementById("dishCategory").value = d.category_id;
          document.getElementById("dishPrice").value = d.price;
          document.getElementById("dishPrep").value = d.preparation_time || "";
          document.getElementById("dishShort").value = d.short_description || "";
          document.getElementById("dishDesc").value = d.description || "";
          document.getElementById("dishIngredients").value = d.ingredients_text || "";
          document.getElementById("dishImageUrl").value = d.image || "";
          document.getElementById("dishAvailFrom").value = d.available_from || "";
          document.getElementById("dishAvailUntil").value = d.available_until || "";
          document.getElementById("dishBadge").value = d.badge_key || "";
          document.getElementById("dishNameEn").value = (d.translations && d.translations.en && d.translations.en.name) || "";
          document.getElementById("dishNameAr").value = (d.translations && d.translations.ar && d.translations.ar.name) || "";
          document.getElementById("dishAvailable").checked = !!d.is_available;
          document.getElementById("dishHidden").checked = !!d.is_hidden;
          document.getElementById("dishFeatured").checked = !!d.is_featured;
          document.getElementById("dishPopular").checked = !!d.is_popular;
          document.getElementById("dishSpecial").checked = !!d.is_special_offer;
          document.getElementById("dishAllergensVerified").checked = !!d.allergens_verified;
          document.getElementById("dishVeg").checked = !!d.dietary.vegetarian;
          document.getElementById("dishVegan").checked = !!d.dietary.vegan;
          document.getElementById("dishGF").checked = !!d.dietary.gluten_free;
          document.getElementById("dishDF").checked = !!d.dietary.dairy_free;
          document.getElementById("dishSpicy").checked = !!d.dietary.spicy;
          document.getElementById("dishSeafood").checked = !!d.dietary.seafood;
          const ac = new Set(d.allergen_codes || []);
          form.querySelectorAll('input[name="allergen_code"]').forEach((cb) => { cb.checked = ac.has(cb.value); });
          title.textContent = `Modifier : ${d.name}`;
          panel.style.display = "block";
          panel.scrollIntoView({ behavior: "smooth" });
        });
      });

      tbody.querySelectorAll("[data-del]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Supprimer ce plat définitivement ?")) return;
          const { json: r } = await api(`/api/admin/dishes/${btn.dataset.del}`, { method: "DELETE" });
          if (r.ok) { toast("Plat supprimé"); load(); }
        });
      });
    }

    document.getElementById("newDishBtn").addEventListener("click", () => {
      resetForm();
      panel.style.display = "block";
    });
    document.getElementById("cancelDishBtn").addEventListener("click", () => { panel.style.display = "none"; });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      let imageUrl = document.getElementById("dishImageUrl").value.trim();
      const fileInput = document.getElementById("dishImageFile");
      if (fileInput.files && fileInput.files[0]) {
        const fd = new FormData();
        fd.append("file", fileInput.files[0]);
        const up = await api("/api/admin/upload", { method: "POST", body: fd });
        if (!up.json.ok) { toast(up.json.error || "Upload error"); return; }
        imageUrl = up.json.data.url;
      }

      const id = document.getElementById("dishId").value;
      const allergenCodes = [...form.querySelectorAll('input[name="allergen_code"]:checked')].map((c) => c.value);
      const nameFr = document.getElementById("dishName").value.trim();
      const nameEn = document.getElementById("dishNameEn").value.trim();
      const nameAr = document.getElementById("dishNameAr").value.trim();

      const payload = {
        name: nameFr,
        category_id: Number(document.getElementById("dishCategory").value),
        price: document.getElementById("dishPrice").value,
        preparation_time: document.getElementById("dishPrep").value,
        short_description: document.getElementById("dishShort").value.trim(),
        description: document.getElementById("dishDesc").value.trim(),
        ingredients_text: document.getElementById("dishIngredients").value.trim(),
        image: imageUrl,
        available_from: document.getElementById("dishAvailFrom").value || "",
        available_until: document.getElementById("dishAvailUntil").value || "",
        badge_key: document.getElementById("dishBadge").value || "",
        image_is_illustrative: false,
        is_demo: false,
        is_available: document.getElementById("dishAvailable").checked,
        is_hidden: document.getElementById("dishHidden").checked,
        is_featured: document.getElementById("dishFeatured").checked,
        is_popular: document.getElementById("dishPopular").checked,
        is_special_offer: document.getElementById("dishSpecial").checked,
        allergens_verified: document.getElementById("dishAllergensVerified").checked,
        is_vegetarian: document.getElementById("dishVeg").checked,
        is_vegan: document.getElementById("dishVegan").checked,
        is_gluten_free: document.getElementById("dishGF").checked,
        is_dairy_free: document.getElementById("dishDF").checked,
        is_spicy: document.getElementById("dishSpicy").checked,
        is_seafood: document.getElementById("dishSeafood").checked,
        allergen_codes: allergenCodes,
        translations: {
          fr: {
            name: nameFr,
            short_description: document.getElementById("dishShort").value.trim(),
            description: document.getElementById("dishDesc").value.trim(),
            ingredients_text: document.getElementById("dishIngredients").value.trim(),
          },
          ...(nameEn ? { en: { name: nameEn } } : {}),
          ...(nameAr ? { ar: { name: nameAr } } : {}),
        },
      };

      const { res, json } = await api(id ? `/api/admin/dishes/${id}` : "/api/admin/dishes", {
        method: id ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
      if (!res.ok || !json.ok) { toast(json.error || "Erreur"); return; }
      toast(id ? "Plat mis à jour" : "Plat créé");
      panel.style.display = "none";
      resetForm();
      load();
    });

    load();
  }

  // ---- Categories CRUD ----
  function initCategoriesPage() {
    const tbody = document.getElementById("categoriesTableBody");
    const form = document.getElementById("catForm");
    const idInput = document.getElementById("catId");
    const titleEl = document.getElementById("catFormTitle");
    const submitBtn = document.getElementById("catSubmitBtn");
    const cancelBtn = document.getElementById("catCancelBtn");
    let cache = [];

    function resetCatForm() {
      form.reset();
      idInput.value = "";
      titleEl.textContent = "Ajouter une catégorie";
      submitBtn.textContent = "Créer la catégorie";
      cancelBtn.style.display = "none";
    }

    cancelBtn.addEventListener("click", resetCatForm);

    async function load() {
      const { json } = await api("/api/admin/categories");
      if (!json.ok) return;
      cache = json.data || [];
      tbody.innerHTML = cache.map((c) => `
        <tr>
          <td>${c.display_order}</td>
          <td><strong>${esc(c.name_fr)}</strong></td>
          <td>${esc(c.name_en)}</td>
          <td dir="rtl">${esc(c.name_ar)}</td>
          <td>${c.dish_count}</td>
          <td><span class="badge ${c.is_active ? "badge-green" : "badge-muted"}">${c.is_active ? "Oui" : "Non"}</span></td>
          <td style="white-space:nowrap;">
            <button type="button" class="btn btn-outline-dark btn-sm" data-cat-edit="${c.id}">Éditer</button>
            <button type="button" class="btn btn-outline-dark btn-sm" data-cat-toggle="${c.id}" data-active="${c.is_active ? 1 : 0}">${c.is_active ? "Désactiver" : "Activer"}</button>
            <button type="button" class="btn btn-outline-dark btn-sm" data-cat-del="${c.id}" style="color:var(--danger);">Suppr.</button>
          </td>
        </tr>
      `).join("");

      tbody.querySelectorAll("[data-cat-edit]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const c = cache.find((x) => x.id === Number(btn.dataset.catEdit));
          if (!c) return;
          idInput.value = c.id;
          document.getElementById("catNameFr").value = c.name_fr || "";
          document.getElementById("catNameEn").value = c.name_en || "";
          document.getElementById("catNameAr").value = c.name_ar || "";
          document.getElementById("catOrder").value = c.display_order || 0;
          titleEl.textContent = `Modifier : ${c.name_fr}`;
          submitBtn.textContent = "Mettre à jour";
          cancelBtn.style.display = "inline-flex";
          form.scrollIntoView({ behavior: "smooth" });
        });
      });

      tbody.querySelectorAll("[data-cat-toggle]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          await api(`/api/admin/categories/${btn.dataset.catToggle}`, {
            method: "PUT",
            body: JSON.stringify({ is_active: btn.dataset.active !== "1" }),
          });
          load();
        });
      });

      tbody.querySelectorAll("[data-cat-del]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const { res, json: r } = await api(`/api/admin/categories/${btn.dataset.catDel}`, { method: "DELETE" });
          if (!res.ok) toast(r.error || "Impossible de supprimer");
          else { toast("Catégorie supprimée"); load(); }
        });
      });
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const cid = idInput.value;
      const { res, json } = await api(cid ? `/api/admin/categories/${cid}` : "/api/admin/categories", {
        method: cid ? "PUT" : "POST",
        body: JSON.stringify({
          name_fr: document.getElementById("catNameFr").value.trim(),
          name_en: document.getElementById("catNameEn").value.trim(),
          name_ar: document.getElementById("catNameAr").value.trim(),
          display_order: Number(document.getElementById("catOrder").value || 0),
        }),
      });
      if (!res.ok || !json.ok) { toast(json.error || "Erreur"); return; }
      resetCatForm();
      toast(cid ? "Catégorie mise à jour" : "Catégorie ajoutée");
      load();
    });

    load();
  }

  // ---- Orders ----
  function initOrdersPage() {
    const tbody = document.getElementById("ordersTableBody");
    const filter = document.getElementById("orderStatusFilter");
    const statuses = ["pending", "confirmed", "preparing", "ready", "completed", "cancelled"];

    async function load() {
      const qs = filter.value ? `?status=${encodeURIComponent(filter.value)}` : "";
      const { json } = await api(`/api/admin/orders${qs}`);
      if (!json.ok) return;
      const list = json.data || [];
      tbody.innerHTML = list.length ? list.map((o) => `
        <tr>
          <td><strong>${esc(o.order_number)}</strong></td>
          <td>${esc(o.table_name || "—")}</td>
          <td>${(o.items || []).map((i) => `${i.quantity}× ${esc(i.dish_name)}${i.selected_option ? ` (${esc(i.selected_option)})` : ""}`).join("<br>")}</td>
          <td><strong>${esc(o.total)} ${esc(o.currency)}</strong></td>
          <td style="font-size:0.82rem; color:var(--muted);">${esc(o.customer_notes || "—")}</td>
          <td style="font-size:0.8rem;">${esc((o.created_at || "").replace("T", " ").slice(0, 16))}</td>
          <td>
            <select class="form-control" style="min-height:36px; padding:.2rem .5rem;" data-order-status="${o.id}">
              ${statuses.map((s) => `<option value="${s}" ${o.status === s ? "selected" : ""}>${s}</option>`).join("")}
            </select>
          </td>
        </tr>
      `).join("") : `<tr><td colspan="7">Aucune commande.</td></tr>`;

      tbody.querySelectorAll("[data-order-status]").forEach((sel) => {
        sel.addEventListener("change", async () => {
          const { json: r } = await api(`/api/admin/orders/${sel.dataset.orderStatus}/status`, {
            method: "PUT",
            body: JSON.stringify({ status: sel.value }),
          });
          if (r.ok) toast("Statut mis à jour");
        });
      });
    }

    filter.addEventListener("change", load);
    load();
  }

  // ---- Tables & QR ----
  function initTablesPage() {
    const grid = document.getElementById("qrGrid");
    const form = document.getElementById("tableForm");

    async function load() {
      const { json } = await api("/api/admin/qr/tables");
      if (!json.ok) return;
      grid.innerHTML = (json.data || []).map((t) => `
        <div class="qr-card" style="${t.is_active ? "" : "opacity:0.65;"}">
          <strong>${esc(t.name)}</strong>
          <div style="font-size:0.8rem; color:var(--muted);">${esc(t.zone)} • ${t.seats} places • ${t.scan_count} scans</div>
          <img src="${esc(t.qr_image_url)}" alt="QR ${esc(t.name)}">
          <div style="font-size:0.78rem; color:var(--gold); font-weight:700;">${esc(t.code)} • ${t.is_active ? "Active" : "Inactive"}</div>
          <div style="display:flex; flex-wrap:wrap; gap:.35rem; justify-content:center;">
            <a href="${esc(t.qr_image_url)}?download=1" class="btn btn-primary btn-sm">Télécharger</a>
            <a href="${esc(t.print_url)}" target="_blank" class="btn btn-outline-dark btn-sm">Imprimer</a>
            <button type="button" class="btn btn-outline-dark btn-sm" data-rename-table="${t.id}" data-current-name="${esc(t.name)}">Renommer</button>
            <button type="button" class="btn btn-outline-dark btn-sm" data-toggle-table="${t.id}" data-active="${t.is_active ? 1 : 0}">${t.is_active ? "Pause" : "Activer"}</button>
            <button type="button" class="btn btn-outline-dark btn-sm" data-del-table="${t.id}" style="color:var(--danger);">✕</button>
          </div>
        </div>
      `).join("");

      grid.querySelectorAll("[data-rename-table]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const next = prompt("Nouveau nom de la table :", btn.dataset.currentName || "");
          if (!next || !next.trim()) return;
          const { json: r } = await api(`/api/admin/qr/tables/${btn.dataset.renameTable}`, {
            method: "PUT",
            body: JSON.stringify({ name: next.trim() }),
          });
          if (r.ok) { toast("Table renommée"); load(); }
        });
      });

      grid.querySelectorAll("[data-toggle-table]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const next = btn.dataset.active !== "1";
          const { json: r } = await api(`/api/admin/qr/tables/${btn.dataset.toggleTable}`, {
            method: "PUT",
            body: JSON.stringify({ is_active: next }),
          });
          if (r.ok) { toast("Table mise à jour"); load(); }
        });
      });

      grid.querySelectorAll("[data-del-table]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          if (!confirm("Supprimer cette table ?")) return;
          await api(`/api/admin/qr/tables/${btn.dataset.delTable}`, { method: "DELETE" });
          load();
        });
      });
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const { res, json } = await api("/api/admin/qr/tables", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("tableName").value.trim(),
          seats: Number(document.getElementById("tableSeats").value || 4),
          zone: document.getElementById("tableZone").value.trim() || "Salle",
        }),
      });
      if (!res.ok || !json.ok) { toast(json.error || "Erreur"); return; }
      form.reset();
      toast("Table et QR code créés");
      load();
    });

    load();
  }

  // ---- Analytics ----
  function initAnalyticsPage() {
    const rangeSel = document.getElementById("analyticsRange");

    async function load() {
      const { json } = await api(`/api/admin/analytics?days=${rangeSel.value}`);
      if (!json.ok) return;
      const d = json.data;
      document.getElementById("anToday").textContent = d.totals.today_orders;
      document.getElementById("anWeek").textContent = d.totals.weekly_orders;
      document.getElementById("anMonth").textContent = d.totals.monthly_orders;
      document.getElementById("anScans").textContent = d.totals.total_qr_scans;

      const slice = (d.daily || []).slice(-14);
      const maxVal = Math.max(1, ...slice.map((x) => x.orders));
      document.getElementById("ordersChart").innerHTML = slice.map((x) => `
        <div class="chart-bar-col" title="${esc(x.date)} : ${x.orders} cmd / ${x.scans} scans">
          <div class="chart-bar" style="height:${Math.round((x.orders / maxVal) * 130) + 4}px;"></div>
          <span class="chart-label">${esc(x.date.slice(5))}</span>
        </div>
      `).join("");

      const tob = document.getElementById("topOrderedBody");
      tob.innerHTML = (d.top_ordered_dishes || []).length
        ? d.top_ordered_dishes.map((r) => `<tr><td>${esc(r.name)}</td><td>${r.quantity}</td><td>${r.revenue.toFixed(2)} TND</td></tr>`).join("")
        : `<tr><td colspan="3">Aucune commande enregistrée.</td></tr>`;

      const tcb = document.getElementById("topCatBody");
      tcb.innerHTML = (d.popular_categories || []).map((c) => `<tr><td>${esc(c.name)}</td><td>${c.dish_count}</td><td>${c.views}</td></tr>`).join("");
    }

    rangeSel.addEventListener("change", load);
    load();
  }

  // ---- Settings ----
  function initSettingsPage() {
    const form = document.getElementById("settingsForm");

    async function load() {
      const { json } = await api("/api/admin/settings");
      if (!json.ok) return;
      const s = json.data;
      document.getElementById("setName").value = s.name || "";
      document.getElementById("setCurrency").value = s.currency || "TND";
      document.getElementById("setPhone").value = s.phone || "";
      document.getElementById("setWhatsapp").value = s.whatsapp || "";
      document.getElementById("setAddress").value = s.address || "";
      document.getElementById("setHours").value = s.opening_hours || "";
      document.getElementById("setInstagram").value = s.instagram_url || "";
      document.getElementById("setLogoUrl").value = s.logo_url || "";
      document.getElementById("setTaglineFr").value = s.tagline_fr || "";
      document.getElementById("setTaglineEn").value = s.tagline_en || "";
      document.getElementById("setTaglineAr").value = s.tagline_ar || "";
      document.getElementById("setDescFr").value = s.description_fr || "";
      document.getElementById("setDescEn").value = s.description_en || "";
      document.getElementById("setDescAr").value = s.description_ar || "";
      document.getElementById("setDefaultLang").value = s.default_language || "fr";
      document.getElementById("setOrderingEnabled").checked = !!s.ordering_enabled;
      document.getElementById("setDemoNotice").checked = !!s.demo_notice_enabled;
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      let logoUrl = document.getElementById("setLogoUrl").value.trim();
      const logoFile = document.getElementById("setLogoFile");
      if (logoFile && logoFile.files && logoFile.files[0]) {
        const fd = new FormData();
        fd.append("file", logoFile.files[0]);
        const up = await api("/api/admin/upload", { method: "POST", body: fd });
        if (!up.json.ok) { toast(up.json.error || "Upload error"); return; }
        logoUrl = up.json.data.url;
        document.getElementById("setLogoUrl").value = logoUrl;
      }

      const { res, json } = await api("/api/admin/settings", {
        method: "PUT",
        body: JSON.stringify({
          name: document.getElementById("setName").value.trim(),
          currency: document.getElementById("setCurrency").value.trim() || "TND",
          phone: document.getElementById("setPhone").value.trim(),
          whatsapp: document.getElementById("setWhatsapp").value.trim(),
          address: document.getElementById("setAddress").value.trim(),
          opening_hours: document.getElementById("setHours").value.trim(),
          instagram_url: document.getElementById("setInstagram").value.trim(),
          logo_url: logoUrl,
          tagline_fr: document.getElementById("setTaglineFr").value.trim(),
          tagline_en: document.getElementById("setTaglineEn").value.trim(),
          tagline_ar: document.getElementById("setTaglineAr").value.trim(),
          description_fr: document.getElementById("setDescFr").value.trim(),
          description_en: document.getElementById("setDescEn").value.trim(),
          description_ar: document.getElementById("setDescAr").value.trim(),
          default_language: document.getElementById("setDefaultLang").value,
          ordering_enabled: document.getElementById("setOrderingEnabled").checked,
          demo_notice_enabled: document.getElementById("setDemoNotice").checked,
        }),
      });
      if (!res.ok || !json.ok) { toast(json.error || "Erreur"); return; }
      toast("Paramètres enregistrés");
    });

    load();
  }

  return {
    loadDashboard,
    initDishesPage,
    initCategoriesPage,
    initOrdersPage,
    initTablesPage,
    initAnalyticsPage,
    initSettingsPage,
  };
})();
