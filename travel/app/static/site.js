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

/* ---------- Accounts, the chat agent, install-as-app (shared by every page) ---------- */
(function () {
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const fmt = n => Math.round(n).toLocaleString("he-IL");
  async function post(path, body) {
    const r = await fetch(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body || {})});
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.detail || "משהו השתבש");
    return data;
  }

  /* Service worker: makes the site installable */
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});

  /* ---- Accounts ---- */
  window.AUTH = {user: null};
  const announce = () => document.dispatchEvent(new CustomEvent("auth-change", {detail: window.AUTH.user}));
  function paintLoginBtn() {
    const b = document.getElementById("loginBtn"); if (!b) return;
    b.textContent = window.AUTH.user ? `שלום, ${window.AUTH.user.username} · יציאה` : "התחברות";
  }
  fetch("/api/auth/me").then(r => r.json()).then(d => { window.AUTH.user = d.user; paintLoginBtn(); announce(); }).catch(() => {});

  const loginModal = document.createElement("div");
  loginModal.className = "modal-backdrop";
  loginModal.innerHTML = `<div class="modal" role="dialog" aria-modal="true" aria-labelledby="loginTitle">
    <h2 id="loginTitle">החשבון שלי</h2>
    <p>עם חשבון, ההתראות וההעדפות שלך נשמרות רק לך. אין צורך במייל או בטלפון.</p>
    <div class="modal-tabs"><button type="button" class="is-selected" data-mode="login">התחברות</button><button type="button" data-mode="register">הרשמה</button></div>
    <form id="loginForm">
      <label>שם משתמש<input name="username" autocomplete="username" required minlength="2" maxlength="40" autocapitalize="none" autocorrect="off"></label>
      <label>סיסמה (4 תווים ומעלה, אפשר גם מספרים פשוטים)<span class="pw-wrap"><input name="password" type="password" autocomplete="current-password" required minlength="4"><button type="button" class="pw-eye" aria-label="הצגת הסיסמה" aria-pressed="false">👁</button></span></label>
      <div class="form-error" id="loginError" role="alert"></div>
      <div class="modal-actions"><button type="submit" class="btn-primary" id="loginSubmit">התחברות</button><button type="button" class="btn-secondary" data-close>ביטול</button></div>
    </form></div>`;
  document.body.append(loginModal);
  const pw = loginModal.querySelector("[name=password]"), eye = loginModal.querySelector(".pw-eye");
  eye.addEventListener("click", () => {
    const show = pw.type === "password";
    pw.type = show ? "text" : "password";
    eye.textContent = show ? "🙈" : "👁";
    eye.setAttribute("aria-pressed", String(show));
    eye.setAttribute("aria-label", show ? "הסתרת הסיסמה" : "הצגת הסיסמה");
  });
  let mode = "login";
  loginModal.querySelectorAll("[data-mode]").forEach(b => b.addEventListener("click", () => {
    mode = b.dataset.mode;
    loginModal.querySelectorAll("[data-mode]").forEach(x => x.classList.toggle("is-selected", x === b));
    loginModal.querySelector("#loginSubmit").textContent = mode === "login" ? "התחברות" : "יצירת חשבון";
    loginModal.querySelector("[name=password]").autocomplete = mode === "login" ? "current-password" : "new-password";
  }));
  const closeLogin = () => loginModal.classList.remove("is-open");
  loginModal.querySelector("[data-close]").addEventListener("click", closeLogin);
  loginModal.addEventListener("click", e => { if (e.target === loginModal) closeLogin(); });
  loginModal.querySelector("#loginForm").addEventListener("submit", async e => {
    e.preventDefault();
    const f = e.target, err = loginModal.querySelector("#loginError"); err.textContent = "";
    try {
      window.AUTH.user = await post(`/api/auth/${mode}`, {username: f.username.value, password: f.password.value});
      f.reset(); closeLogin(); paintLoginBtn(); announce();
    } catch (ex) { err.textContent = ex.message; }
  });
  window.openLogin = (asRegister) => {
    if (asRegister) loginModal.querySelector('[data-mode="register"]').click();
    loginModal.classList.add("is-open"); loginModal.querySelector("[name=username]").focus();
  };
  document.getElementById("loginBtn")?.addEventListener("click", async () => {
    if (!window.AUTH.user) return window.openLogin();
    await post("/api/auth/logout"); window.AUTH.user = null; paintLoginBtn(); announce();
  });

  /* ---- Side rail ---- */
  const rail = document.createElement("div");
  rail.className = "side-rail";
  rail.innerHTML = `<button type="button" class="rail-btn rail-install" id="installBtn" aria-label="הורדה כאפליקציה" hidden><span class="rail-label">📲 הורדה כאפליקציה</span></button>
    <button type="button" class="rail-btn rail-agent" id="agentBtn" aria-controls="agentDrawer" aria-expanded="false">💬 <span class="rail-label">שאל את </span>הסוכן</button>`;
  document.body.append(rail);

  /* ---- Install as an app ---- */
  const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  const isIOS = /iphone|ipad|ipod/i.test(navigator.userAgent);
  const installBtn = rail.querySelector("#installBtn");
  let deferred = null;
  if (!standalone) {
    if (isIOS) installBtn.hidden = false;
    window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); deferred = e; installBtn.hidden = false; });
  }
  window.addEventListener("appinstalled", () => { installBtn.hidden = true; });
  const iosModal = document.createElement("div");
  iosModal.className = "modal-backdrop";
  iosModal.innerHTML = `<div class="modal" role="dialog" aria-modal="true" aria-labelledby="iosTitle">
    <h2 id="iosTitle">התקנה באייפון</h2>
    <p>באייפון מתקינים דרך Safari, בשלושה צעדים:</p>
    <ol><li>לוחצים על כפתור השיתוף <b>⬆️</b> בתחתית המסך.</li><li>גוללים ובוחרים <b>"הוספה למסך הבית"</b>.</li><li>לוחצים <b>"הוסף"</b>. האייקון יופיע לך במסך הבית.</li></ol>
    <div class="modal-actions"><button type="button" class="btn-primary" data-close>הבנתי</button></div></div>`;
  document.body.append(iosModal);
  iosModal.addEventListener("click", e => { if (e.target === iosModal || e.target.matches("[data-close]")) iosModal.classList.remove("is-open"); });
  installBtn.addEventListener("click", async () => {
    if (deferred) { deferred.prompt(); await deferred.userChoice; deferred = null; installBtn.hidden = true; }
    else iosModal.classList.add("is-open");
  });

  /* ---- The chat agent ---- */
  const drawer = document.createElement("aside");
  drawer.className = "agent-drawer"; drawer.id = "agentDrawer"; drawer.setAttribute("aria-label", "הסוכן");
  drawer.innerHTML = `<div class="agent-head"><div><h2>הסוכן</h2><small>כתבו בחופשיות, כמו לחבר</small></div><button type="button" aria-label="סגירה" data-close>✕</button></div>
    <div class="agent-log" id="agentLog" aria-live="polite"></div>
    <form class="agent-form" id="agentForm"><input id="agentInput" placeholder="למשל: לאן אפשר לטוס בחנוכה עד 1,000 ש&quot;ח?" autocomplete="off" aria-label="הודעה לסוכן"><button type="submit">שליחה</button></form>`;
  document.body.append(drawer);
  const log = drawer.querySelector("#agentLog"), input = drawer.querySelector("#agentInput"), agentBtn = rail.querySelector("#agentBtn");
  const history = [];
  function bubble(role, text) {
    const d = document.createElement("div"); d.className = "msg " + role; d.textContent = text; log.append(d); log.scrollTop = log.scrollHeight; return d;
  }
  function trips(list) {
    if (!list?.length) return;
    const box = document.createElement("div"); box.className = "agent-trips";
    box.innerHTML = list.map(t => {
      const d = new Date(String(t.outbound.segments[0].depart).slice(0, 10) + "T12:00:00");
      const when = d.toLocaleDateString("he-IL", {day: "numeric", month: "long"});
      const link = t.outbound.booking_links?.[0];
      return `<div class="agent-trip"><div><b>${esc(t.destination_name || t.destination)}</b><span>${when}${t.nights ? " · " + t.nights + " לילות" : ""} · ${t.outbound.stops ? t.outbound.stops + " עצירות" : "ישיר"}</span></div>
        <div style="text-align:left"><div class="agent-price">${fmt(t.total_price)} ₪</div>${link ? `<a href="${esc(link)}" target="_blank" rel="noopener">להזמנה</a>` : ""}</div></div>`;
    }).join("");
    log.append(box); log.scrollTop = log.scrollHeight;
  }
  const SUGGEST = ["סופ\"ש זול באירופה בחודש הקרוב", "לאן הכי זול לטוס בפברואר?", "מה כדאי לדעת על קונקשן עצמאי?", "איך חוסכים על כבודה?"];
  function greet() {
    bubble("bot", "היי! אני הסוכן 👋\nספרו לי לאן, מתי ובכמה, ואחפש לכם. אפשר גם לשאול שאלות על טיולים וחיסכון.");
    const s = document.createElement("div"); s.className = "agent-suggest";
    s.innerHTML = SUGGEST.map(q => `<button type="button">${esc(q)}</button>`).join("");
    s.querySelectorAll("button").forEach(b => b.addEventListener("click", () => { s.remove(); send(b.textContent); }));
    log.append(s);
  }
  async function send(text) {
    bubble("user", text); history.push({role: "user", text});
    const wait = bubble("bot typing", "חושב…");
    try {
      const r = await post("/api/chat", {messages: history});
      wait.remove(); bubble("bot", r.reply); trips(r.trips); history.push({role: "assistant", text: r.reply});
    } catch (e) { wait.textContent = "משהו השתבש, נסו שוב בעוד רגע."; }
  }
  const openAgent = show => {
    drawer.classList.toggle("is-open", show); agentBtn.setAttribute("aria-expanded", String(show));
    if (show) { if (!log.children.length) greet(); setTimeout(() => input.focus(), 250); }
  };
  window.openAgent = openAgent;
  agentBtn.addEventListener("click", () => openAgent(!drawer.classList.contains("is-open")));
  drawer.querySelector("[data-close]").addEventListener("click", () => { openAgent(false); agentBtn.focus(); });
  document.addEventListener("keydown", e => {
    if (e.key !== "Escape") return;
    if (drawer.classList.contains("is-open")) openAgent(false);
    loginModal.classList.remove("is-open"); iosModal.classList.remove("is-open");
  });
  drawer.querySelector("#agentForm").addEventListener("submit", e => {
    e.preventDefault(); const t = input.value.trim(); if (!t) return; input.value = ""; send(t);
  });
})();
