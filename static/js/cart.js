/* Interactive Cart & Order Submission */
window.Cart = (function () {
  const STORAGE_KEY = "sbs_cart_v1";
  let items = [];

  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) items = JSON.parse(saved);
    if (!Array.isArray(items)) items = [];
  } catch (_) {
    items = [];
  }

  const fab = document.getElementById("cartFab");
  const fabCount = document.getElementById("cartCount");
  const fabTotal = document.getElementById("cartFabTotal");
  const backdrop = document.getElementById("cartDrawerBackdrop");
  const closeBtn = document.getElementById("closeCartBtn");
  const listEl = document.getElementById("cartItems");
  const totalEl = document.getElementById("cartTotal");
  const notesEl = document.getElementById("orderNotes");
  const clearBtn = document.getElementById("clearCartBtn");
  const submitBtn = document.getElementById("submitOrderBtn");
  const waBtn = document.getElementById("whatsappOrderBtn");
  const waNote = document.getElementById("whatsappNote");
  const confirmModal = document.getElementById("orderConfirmModal");
  const confirmNum = document.getElementById("confirmOrderNumber");
  const confirmTot = document.getElementById("confirmOrderTotal");
  const closeConfirmBtn = document.getElementById("closeConfirmBtn");

  const whatsappNumber = (document.body.dataset.whatsapp || "").replace(/\D+/g, "");
  if (whatsappNumber && waBtn && waNote) {
    waBtn.style.display = "inline-flex";
    waNote.style.display = "block";
  }

  function save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch (_) {}
  }

  function getTotal() {
    return items.reduce((sum, it) => sum + Number(it.unit_price) * it.quantity, 0);
  }

  function getCount() {
    return items.reduce((sum, it) => sum + it.quantity, 0);
  }

  function render() {
    const cur = window.App.currency();
    const esc = window.App.escapeHtml;
    const tCart = (window.App.t && window.App.t.cart) || {};

    const count = getCount();
    const total = getTotal();
    if (fabCount) fabCount.textContent = String(count);
    if (fabTotal) fabTotal.textContent = `${total.toFixed(2)} ${cur}`;
    if (totalEl) totalEl.textContent = `${total.toFixed(2)} ${cur}`;

    if (!listEl) return;
    if (items.length === 0) {
      listEl.innerHTML = `<div class="empty-state" style="padding:2rem;">${esc(tCart.empty || "Empty cart")}</div>`;
      return;
    }

    listEl.innerHTML = items.map((it, idx) => `
      <div class="cart-item">
        <div style="flex:1;">
          <strong style="color:var(--navy); font-size:0.92rem;">${esc(it.name)}</strong>
          ${it.selected_option ? `<div style="font-size:0.78rem; color:var(--muted);">${esc(it.selected_option)}</div>` : ""}
          <div style="font-size:0.84rem; color:var(--blue); font-weight:700;">${(Number(it.unit_price) * it.quantity).toFixed(2)} ${esc(cur)}</div>
        </div>
        <div class="qty-controls">
          <button type="button" class="qty-btn" data-qty-idx="${idx}" data-delta="-1" aria-label="Decrease">−</button>
          <span style="min-width:20px; text-align:center; font-weight:700;">${it.quantity}</span>
          <button type="button" class="qty-btn" data-qty-idx="${idx}" data-delta="1" aria-label="Increase">+</button>
        </div>
      </div>
    `).join("");

    listEl.querySelectorAll("[data-qty-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const i = Number(btn.dataset.qtyIdx);
        const delta = Number(btn.dataset.delta);
        if (!items[i]) return;
        items[i].quantity += delta;
        if (items[i].quantity <= 0) items.splice(i, 1);
        save();
        render();
      });
    });
  }

  function addItem(dish, selectedOption = "", extraPrice = 0) {
    const unitPrice = Number(dish.price_num ?? dish.price) + Number(extraPrice || 0);
    const existing = items.find(
      (it) => it.dish_id === dish.id && (it.selected_option || "") === (selectedOption || "")
    );
    if (existing) {
      existing.quantity += 1;
    } else {
      items.push({
        dish_id: dish.id,
        name: dish.name,
        unit_price: Number(unitPrice.toFixed(2)),
        quantity: 1,
        selected_option: selectedOption || "",
      });
    }
    save();
    render();
    window.App.toast(`${dish.name} ✓`);
  }

  function clear() {
    items = [];
    save();
    render();
  }

  function open() {
    if (backdrop) backdrop.classList.add("open");
  }

  function close() {
    if (backdrop) backdrop.classList.remove("open");
  }

  if (fab) fab.addEventListener("click", open);
  if (closeBtn) closeBtn.addEventListener("click", close);
  if (backdrop) {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) close();
    });
  }
  if (clearBtn) clearBtn.addEventListener("click", clear);
  if (closeConfirmBtn && confirmModal) {
    closeConfirmBtn.addEventListener("click", () => confirmModal.classList.remove("open"));
  }

  if (submitBtn) {
    submitBtn.addEventListener("click", async () => {
      if (items.length === 0) return;
      submitBtn.disabled = true;
      try {
        const res = await fetch("/api/orders", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            table_code: document.body.dataset.tableCode || "",
            customer_notes: notesEl ? notesEl.value.trim() : "",
            items: items.map((it) => ({
              dish_id: it.dish_id,
              quantity: it.quantity,
              selected_option: it.selected_option || "",
            })),
          }),
        });
        const json = await res.json();
        if (!res.ok || !json.ok) {
          window.App.toast(json.error || "Order error");
          return;
        }
        clear();
        if (notesEl) notesEl.value = "";
        close();
        if (confirmNum) confirmNum.textContent = json.data.order_number;
        if (confirmTot) confirmTot.textContent = `${json.data.total} ${json.data.currency}`;
        if (confirmModal) confirmModal.classList.add("open");
      } catch (_) {
        window.App.toast("Network error. Please retry.");
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  if (waBtn && whatsappNumber) {
    waBtn.addEventListener("click", () => {
      if (items.length === 0) return;
      const cur = window.App.currency();
      const lines = items.map((it) => `- ${it.quantity}x ${it.name}${it.selected_option ? ` (${it.selected_option})` : ""} : ${(it.unit_price * it.quantity).toFixed(2)} ${cur}`);
      const table = document.body.dataset.tableName;
      const msg = [
        `Sidi Bou Saïd Resto${table ? ` — ${table}` : ""}`,
        ...lines,
        `Total: ${getTotal().toFixed(2)} ${cur}`,
        notesEl && notesEl.value.trim() ? `Notes: ${notesEl.value.trim()}` : "",
      ].filter(Boolean).join("\n");
      window.open(`https://wa.me/${whatsappNumber}?text=${encodeURIComponent(msg)}`, "_blank", "noopener");
    });
  }

  render();
  return { addItem, clear, open, close, render };
})();
