/* Core Frontend Utilities & Language Switcher */
window.App = (function () {
  const i18nEl = document.getElementById("i18n-data");
  const t = i18nEl ? JSON.parse(i18nEl.textContent) : {};
  const body = document.body;

  function lang() {
    return body.dataset.lang || "fr";
  }

  function currency() {
    return body.dataset.currency || "TND";
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function toast(message) {
    const container = document.getElementById("toastContainer");
    if (!container) return;
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      setTimeout(() => el.remove(), 250);
    }, 2800);
  }

  // Mobile nav toggle
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.getElementById("navLinks");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => navLinks.classList.toggle("open"));
  }

  // Language persistence & switching
  document.querySelectorAll("[data-set-lang]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const next = btn.dataset.setLang;
      try {
        localStorage.setItem("sbs_lang", next);
      } catch (_) {}
      const url = new URL(window.location.href);
      url.searchParams.set("lang", next);
      window.location.href = url.toString();
    });
  });

  return { t, lang, currency, escapeHtml, toast };
})();
