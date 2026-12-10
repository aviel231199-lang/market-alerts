/* Shared by every page: footer, accessibility menu, contact details. */
(function () {
  const YEAR = new Date().getFullYear();
  const root = document.documentElement;

  /* Footer */
  const footer = document.getElementById("siteFooter");
  if (footer) {
    footer.className = "site-footer a11y-target";
    footer.innerHTML = `<div class="container">
      <div class="footer-top">
        <div>
          <div class="footer-brand">סוכן החופשות</div>
          <p class="footer-tagline">טיסות, מלונות וחופשות בזול, באופן עצמאי ובלי סוכנים. מחפשים, משווים ומקבלים התראה כשהמחיר יורד.</p>
        </div>
        <div class="footer-cols">
          <div class="footer-col">
            <h3>האתר</h3>
            <a href="/#flights">טיסות</a>
            <a href="/#hotels">מלונות וצימרים</a>
            <a href="/#alerts">התראות בטלגרם</a>
          </div>
          <div class="footer-col">
            <h3>מידע משפטי</h3>
            <a href="/terms">תנאי שימוש</a>
            <a href="/privacy">מדיניות פרטיות</a>
            <a href="/accessibility">הצהרת נגישות</a>
          </div>
          <div class="footer-col">
            <h3>יצירת קשר</h3>
            <span data-contact-link></span>
            <button type="button" data-open-a11y>תפריט נגישות</button>
          </div>
        </div>
      </div>
      <div class="footer-bottom">
        <span>© ${YEAR} סוכן החופשות. כל הזכויות שמורות.</span>
        <span class="footer-disclaimer">האתר אינו סוכנות נסיעות ואינו מוכר כרטיסים. המחירים מגיעים מאתרי שותפים, מתעדכנים כל הזמן ועשויים להשתנות. ההזמנה והתשלום מתבצעים באתר השותף, והאתר עשוי לקבל ממנו עמלה.</span>
      </div>
    </div>`;
  }

  /* Contact details come from the server (CONTACT_EMAIL) */
  fetch("/api/meta").then(r => r.json()).then(m => {
    document.querySelectorAll("[data-contact-link]").forEach(el => {
      if (m.contact_email) el.innerHTML = `<a href="mailto:${m.contact_email}">${m.contact_email}</a>`;
      else el.innerHTML = `<a href="/accessibility#contact">פרטי יצירת קשר</a>`;
    });
    document.querySelectorAll("[data-contact]").forEach(el => {
      el.innerHTML = m.contact_email ? `<a href="mailto:${m.contact_email}">${m.contact_email}</a>` : "כתובת המייל תפורסם כאן בקרוב";
    });
  }).catch(() => {});

  /* Accessibility menu */
  const OPTS = [
    ["contrast", "ניגודיות גבוהה"], ["gray", "גווני אפור"], ["links", "הדגשת קישורים"],
    ["font", "גופן קריא"], ["spacing", "ריווח טקסט"], ["still", "עצירת אנימציות"], ["cursor", "סמן גדול"]
  ];
  let state = {};
  try { state = JSON.parse(localStorage.getItem("a11y") || "{}"); } catch (e) {}
  const save = () => localStorage.setItem("a11y", JSON.stringify(state));
  function apply() {
    OPTS.forEach(([k]) => root.classList.toggle("a11y-" + k, !!state[k]));
    root.style.setProperty("--a11y-zoom", state.zoom || 1);
    document.querySelectorAll("[data-a11y]").forEach(b => b.setAttribute("aria-pressed", String(!!state[b.dataset.a11y])));
    const z = document.getElementById("a11yZoom"); if (z) z.textContent = Math.round((state.zoom || 1) * 100) + "%";
  }

  const btn = document.createElement("button");
  btn.type = "button"; btn.className = "a11y-toggle"; btn.setAttribute("aria-label", "פתיחת תפריט נגישות");
  btn.setAttribute("aria-expanded", "false"); btn.setAttribute("aria-controls", "a11yPanel");
  btn.innerHTML = `<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="4" r="1.8"/><path d="M5 8.5l7 1.5 7-1.5"/><path d="M12 10v5l-3.5 6.5"/><path d="M12 15l3.5 6.5"/></svg>`;
  const panel = document.createElement("div");
  panel.className = "a11y-panel"; panel.id = "a11yPanel"; panel.setAttribute("role", "dialog"); panel.setAttribute("aria-label", "תפריט נגישות");
  panel.innerHTML = `<div class="a11y-head"><h2>נגישות</h2><button type="button" class="a11y-close" aria-label="סגירת תפריט הנגישות">✕</button></div>
    <div class="a11y-grid">
      <div class="a11y-size"><button type="button" data-zoom="-1" aria-label="הקטנת טקסט">−</button><span>גודל טקסט <b id="a11yZoom">100%</b></span><button type="button" data-zoom="1" aria-label="הגדלת טקסט">+</button></div>
      ${OPTS.map(([k, label]) => `<button type="button" class="a11y-opt" data-a11y="${k}" aria-pressed="false">${label}</button>`).join("")}
    </div>
    <div class="a11y-foot"><a href="/accessibility">הצהרת נגישות</a><button type="button" id="a11yReset">איפוס הגדרות</button></div>`;
  document.body.append(btn, panel);

  const open = show => { panel.classList.toggle("is-open", show); btn.setAttribute("aria-expanded", String(show)); if (show) panel.querySelector(".a11y-close").focus(); };
  btn.addEventListener("click", () => open(!panel.classList.contains("is-open")));
  panel.querySelector(".a11y-close").addEventListener("click", () => { open(false); btn.focus(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && panel.classList.contains("is-open")) { open(false); btn.focus(); } });
  document.querySelectorAll("[data-open-a11y]").forEach(b => b.addEventListener("click", () => open(true)));
  panel.querySelectorAll("[data-a11y]").forEach(b => b.addEventListener("click", () => { const k = b.dataset.a11y; state[k] = !state[k]; save(); apply(); }));
  panel.querySelectorAll("[data-zoom]").forEach(b => b.addEventListener("click", () => {
    state.zoom = Math.min(1.6, Math.max(0.9, Math.round(((state.zoom || 1) + 0.1 * +b.dataset.zoom) * 10) / 10)); save(); apply();
  }));
  panel.querySelector("#a11yReset").addEventListener("click", () => { state = {}; save(); apply(); });
  apply();
})();
