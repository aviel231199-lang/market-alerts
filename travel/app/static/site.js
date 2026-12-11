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
            <a href="/#lastminute">טיסות רגע אחרון</a>
            <a href="/guides">מדריכי יעדים</a>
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
        <span>© ${YEAR} סוכן החופשות. כל הזכויות שמורות. תמונת כדור הארץ: NASA Blue Marble.</span>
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
  /* Floating, draggable button with a minimise switch; position and state are remembered */
  const wrap = document.createElement("div");
  wrap.className = "a11y-float";
  const minBtn = document.createElement("button");
  minBtn.type = "button"; minBtn.className = "a11y-min"; minBtn.setAttribute("aria-label", "מזעור כפתור הנגישות"); minBtn.innerHTML = '<span aria-hidden="true">–</span>';
  wrap.append(btn, minBtn);
  document.body.append(wrap, panel);
  let pos = null, mini = false;
  try { pos = JSON.parse(localStorage.getItem("a11yPos") || "null"); mini = localStorage.getItem("a11yMin") === "1"; } catch (e) {}
  const place = () => {
    if (!pos) { wrap.style.left = wrap.style.top = ""; return; }
    const w = wrap.offsetWidth || 56, h = wrap.offsetHeight || 56;
    const x = Math.max(6, Math.min(innerWidth - w - 6, pos.x * innerWidth)), y = Math.max(6, Math.min(innerHeight - h - 6, pos.y * innerHeight));
    wrap.style.left = x + "px"; wrap.style.top = y + "px"; wrap.style.right = "auto"; wrap.style.bottom = "auto";
  };
  const setMini = m => {
    mini = m; wrap.classList.toggle("is-min", m);
    btn.setAttribute("aria-label", m ? "הצגת כפתור הנגישות" : "פתיחת תפריט נגישות");
    try { localStorage.setItem("a11yMin", m ? "1" : "0"); } catch (e) {}
    requestAnimationFrame(place);
  };
  setMini(mini); place();
  addEventListener("resize", place);
  let drag = null, moved = false;
  btn.addEventListener("pointerdown", e => {
    if (e.button !== 0) return;
    const r = wrap.getBoundingClientRect();
    drag = {dx: e.clientX - r.left, dy: e.clientY - r.top, sx: e.clientX, sy: e.clientY}; moved = false;
    btn.setPointerCapture(e.pointerId);
  });
  btn.addEventListener("pointermove", e => {
    if (!drag) return;
    if (!moved && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) < 6) return;
    moved = true; wrap.classList.add("is-drag");
    pos = {x: (e.clientX - drag.dx) / innerWidth, y: (e.clientY - drag.dy) / innerHeight}; place();
    if (panel.classList.contains("is-open")) near();
  });
  const endDrag = () => {
    if (!drag) return; drag = null; wrap.classList.remove("is-drag");
    if (moved) try { localStorage.setItem("a11yPos", JSON.stringify(pos)); } catch (e) {}
  };
  btn.addEventListener("pointerup", endDrag); btn.addEventListener("pointercancel", endDrag);
  minBtn.addEventListener("click", () => { open(false); setMini(true); });
  /* Keyboard: arrow keys move the button too */
  btn.addEventListener("keydown", e => {
    const k = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key]; if (!k || !e.altKey) return;
    e.preventDefault(); const r = wrap.getBoundingClientRect();
    pos = {x: (r.left + k[0] * 24) / innerWidth, y: (r.top + k[1] * 24) / innerHeight}; place();
    try { localStorage.setItem("a11yPos", JSON.stringify(pos)); } catch (err) {}
  });
  function near() {
    const r = wrap.getBoundingClientRect(), pw = panel.offsetWidth, ph = panel.offsetHeight;
    let x = r.right - pw; if (x < 8) x = Math.min(innerWidth - pw - 8, r.left);
    let y = r.top - ph - 10; if (y < 8) y = Math.min(innerHeight - ph - 8, r.bottom + 10);
    panel.style.left = Math.max(8, x) + "px"; panel.style.top = Math.max(8, y) + "px"; panel.style.right = "auto"; panel.style.bottom = "auto";
  }

  const open = show => { panel.classList.toggle("is-open", show); btn.setAttribute("aria-expanded", String(show)); if (show) { near(); panel.querySelector(".a11y-close").focus(); } };
  btn.addEventListener("click", e => {
    if (moved) { moved = false; e.preventDefault(); return; }
    if (mini) { setMini(false); return; }
    open(!panel.classList.contains("is-open"));
  });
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
  const fmt = n => Math.round(n).toLocaleString(window.LOCALE || "he-IL");
  async function post(path, body, timeoutMs = 90000) {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), timeoutMs);
    let r;
    try { r = await fetch(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body || {}), signal: ctl.signal}); }
    catch (e) { throw new Error(e.name === "AbortError" ? "זה לוקח יותר מדי זמן. נסו שוב בעוד רגע." : "אין חיבור לשרת. בדקו את האינטרנט ונסו שוב."); }
    finally { clearTimeout(timer); }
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
    const u = window.AUTH.user;
    if (!u) { b.textContent = "התחברות"; b.classList.remove("is-user"); b.removeAttribute("title"); return; }
    const short = u.username.split("@")[0];
    b.innerHTML = `<span class="login-avatar" aria-hidden="true">${esc(short.charAt(0).toUpperCase())}</span><span class="login-name">${esc(short)}</span>`;
    b.classList.add("is-user"); b.title = u.username;
    b.setAttribute("aria-label", `החשבון של ${u.username}`);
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
  const menu = document.createElement("div");
  menu.className = "user-menu"; menu.hidden = true;
  menu.innerHTML = `<div class="user-menu-name"></div><button type="button" id="logoutBtn">יציאה מהחשבון</button>`;
  document.body.append(menu);
  const closeMenu = () => { menu.hidden = true; };
  document.addEventListener("click", e => { if (!menu.hidden && !menu.contains(e.target) && e.target.closest("#loginBtn") === null) closeMenu(); });
  menu.querySelector("#logoutBtn").addEventListener("click", async () => {
    closeMenu(); await post("/api/auth/logout"); window.AUTH.user = null; paintLoginBtn(); announce();
  });
  document.getElementById("loginBtn")?.addEventListener("click", e => {
    if (!window.AUTH.user) return window.openLogin();
    const r = e.currentTarget.getBoundingClientRect();
    menu.querySelector(".user-menu-name").textContent = `מחובר/ת בתור ${window.AUTH.user.username}`;
    menu.style.top = (r.bottom + window.scrollY + 8) + "px";
    menu.style.left = Math.max(12, r.left) + "px";
    menu.hidden = !menu.hidden;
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
    box.innerHTML = list.map((t, i) => {
      const d = new Date(String(t.outbound.segments[0].depart).slice(0, 10) + "T12:00:00");
      const when = d.toLocaleDateString(window.LOCALE || "he-IL", {day: "numeric", month: "long"});
      return `<div class="agent-trip"><div><b>${esc(t.destination_name || t.destination)}</b><span>${when}${t.nights ? " · " + t.nights + " לילות" : ""} · ${t.outbound.stops ? t.outbound.stops + " עצירות" : "ישיר"}</span></div>
        <div style="text-align:left"><div class="agent-price">${fmt(t.total_price)} ₪</div><button type="button" class="agent-book" data-i="${i}">איפה להזמין</button></div></div>`;
    }).join("");
    box.querySelectorAll(".agent-book").forEach(b => b.addEventListener("click", () => window.openBooking(list[b.dataset.i])));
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
    const slow = setTimeout(() => { if (wait.isConnected && wait.classList.contains("typing")) wait.textContent = "מחפש בכמה מקורות, עוד רגע…"; }, 8000);
    try {
      const r = await post("/api/chat", {messages: history});
      clearTimeout(slow); wait.remove(); bubble("bot", r.reply); trips(r.trips); history.push({role: "assistant", text: r.reply});
    } catch (e) { wait.classList.remove("typing"); wait.textContent = e.message || "משהו השתבש, נסו שוב בעוד רגע."; history.pop(); }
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

/* ---- Booking options: the airline's own site + every big flight search engine ---- */
(() => {
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  // IATA code -> [name, official site]. Unknown codes fall back to a web search for the official site.
  const AIRLINES = {
    LY: ["אל על", "https://www.elal.com/he-il/"], E2: ["אייר חיפה", "https://airhaifa.com/"], IZ: ["ארקיע", "https://www.arkia.co.il/"], "6H": ["ישראייר", "https://www.israir.co.il/"],
    W6: ["וויז אייר", "https://wizzair.com/he-il"], W4: ["וויז אייר", "https://wizzair.com/he-il"], W9: ["וויז אייר", "https://wizzair.com/he-il"], "5W": ["וויז אייר", "https://wizzair.com/he-il"],
    FR: ["ריינאייר", "https://www.ryanair.com/"], RK: ["ריינאייר", "https://www.ryanair.com/"], U2: ["איזיג'ט", "https://www.easyjet.com/"], EC: ["איזיג'ט", "https://www.easyjet.com/"], DS: ["איזיג'ט", "https://www.easyjet.com/"],
    A3: ["אגיאן", "https://www.aegeanair.com/"], OA: ["אולימפיק", "https://www.aegeanair.com/"], TK: ["טורקיש איירליינס", "https://www.turkishairlines.com/"],
    PC: ["פגסוס", "https://www.flypgs.com/en"], VF: ["AJet", "https://ajet.com/"], XQ: ["סאן אקספרס", "https://www.sunexpress.com/"],
    LH: ["לופטהנזה", "https://www.lufthansa.com/"], LX: ["סוויס", "https://www.swiss.com/"], OS: ["אוסטריאן", "https://www.austrian.com/"], SN: ["בריסל איירליינס", "https://www.brusselsairlines.com/"],
    EW: ["יורווינגס", "https://www.eurowings.com/"], LO: ["לוט", "https://www.lot.com/"], AZ: ["ITA איירווייז", "https://www.ita-airways.com/"],
    AF: ["אייר פראנס", "https://www.airfrance.com/"], KL: ["KLM", "https://www.klm.com/"], HV: ["טרנסאוויה", "https://www.transavia.com/"], TO: ["טרנסאוויה", "https://www.transavia.com/"],
    BA: ["בריטיש איירווייז", "https://www.britishairways.com/"], IB: ["איבריה", "https://www.iberia.com/"], VY: ["וואלינג", "https://www.vueling.com/"], UX: ["אייר אירופה", "https://www.aireuropa.com/"],
    TP: ["TAP פורטוגל", "https://www.flytap.com/"], FB: ["בולגריה אייר", "https://www.air.bg/"], RO: ["טרום", "https://www.tarom.ro/"], JU: ["אייר סרביה", "https://www.airserbia.com/"],
    OU: ["קרואטיה איירליינס", "https://www.croatiaairlines.com/"], QS: ["סמארטווינגס", "https://www.smartwings.com/"], OK: ["צ'כיה איירליינס", "https://www.csa.cz/"],
    BT: ["אייר בלטיק", "https://www.airbaltic.com/"], DY: ["נורוויג'ן", "https://www.norwegian.com/"], D8: ["נורוויג'ן", "https://www.norwegian.com/"], SK: ["SAS", "https://www.flysas.com/"], AY: ["פינאייר", "https://www.finnair.com/"],
    CY: ["סייפרוס איירווייז", "https://www.cyprusairways.com/"], H4: ["HiSky", "https://hisky.aero/"], "4U": ["יורווינגס", "https://www.eurowings.com/"],
    FZ: ["פליי דובאי", "https://www.flydubai.com/"], EK: ["אמירייטס", "https://www.emirates.com/"], EY: ["אתיחאד", "https://www.etihad.com/"], QR: ["קטאר איירווייז", "https://www.qatarairways.com/"],
    G9: ["אייר עריביה", "https://www.airarabia.com/"], MS: ["אג'יפט אייר", "https://www.egyptair.com/"], RJ: ["רויאל ג'ורדניאן", "https://www.rj.com/"], ET: ["אתיופיאן", "https://www.ethiopianairlines.com/"],
    HY: ["אוזבקיסטן איירווייז", "https://www.uzairways.com/"], KC: ["אייר אסטנה", "https://airastana.com/"], AI: ["אייר אינדיה", "https://www.airindia.com/"], UA: ["יונייטד", "https://www.united.com/"],
    DL: ["דלתא", "https://www.delta.com/"], AA: ["אמריקן איירליינס", "https://www.aa.com/"], AC: ["אייר קנדה", "https://www.aircanada.com/"], "3F": ["פליי וואן", "https://www.flyone.eu/"],
  };
  const airline = code => {
    const a = AIRLINES[code];
    return a ? {name: a[0], url: a[1]} : {name: code, url: `https://www.google.com/search?q=${encodeURIComponent(code + " airline official site")}`};
  };
  window.airlineName = code => airline(code).name;

  const day = dt => String(dt).slice(0, 10);
  const yymmdd = d => d.slice(2).replace(/-/g, "");
  function engines(t) {
    const out = t.outbound, s = out.segments, o = s[0].origin, d = s[s.length - 1].destination;
    const d1 = day(s[0].depart), d2 = t.inbound ? day(t.inbound.segments[0].depart) : "";
    const path = d2 ? `${d1}/${d2}` : d1;
    return [
      ["Google Flights", "מנוע החיפוש של גוגל, משווה כמעט את כל החברות", "https://www.google.com/travel/flights?hl=iw&curr=ILS&q=" +
        encodeURIComponent(`Flights from ${o} to ${d} on ${d1}` + (d2 ? ` through ${d2}` : " one way"))],
      ["Skyscanner", "משווה מאות סוכנויות וחברות תעופה", `https://www.skyscanner.co.il/transport/flights/${o.toLowerCase()}/${d.toLowerCase()}/${yymmdd(d1)}/${d2 ? yymmdd(d2) + "/" : ""}?adultsv2=1&cabinclass=economy&rtn=${d2 ? 1 : 0}`],
      ["Kayak", "השוואת מחירים עם גרף מחירים לפי ימים", `https://www.kayak.com/flights/${o}-${d}/${path}?sort=price_a`],
      ["Momondo", "לפעמים מוצא סוכנויות זולות שאחרים מפספסים", `https://www.momondo.com/flight-search/${o}-${d}/${path}?sort=price_a`],
    ];
  }

  const modal = document.createElement("div");
  modal.className = "modal-backdrop";
  modal.innerHTML = `<div class="modal book-modal" role="dialog" aria-modal="true" aria-labelledby="bookTitle"><div id="bookBody"></div>
    <div class="modal-actions"><button type="button" class="btn-secondary" data-close style="flex:1">סגירה</button></div></div>`;
  document.body.append(modal);
  modal.addEventListener("click", e => { if (e.target === modal || e.target.matches("[data-close]")) modal.classList.remove("is-open"); });

  const row = (title, sub, url, cls = "") => `<a class="book-opt ${cls}" href="${esc(url)}" target="_blank" rel="noopener">
      <span><b>${esc(title)}</b><small>${esc(sub)}</small></span><span class="book-go" aria-hidden="true">←</span></a>`;

  /* ---- eSIM for the trip: the owner's iSIM referral code ---- */
  const ESIM = {
    app: "MobiMatter", code: "AVIEL44116",
    ios: "https://apps.apple.com/app/id1478409175",
    android: "https://play.google.com/store/search?q=MobiMatter&c=apps",
  };
  window.esimCard = () => {
    const android = /android/i.test(navigator.userAgent);
    return `<div class="esim-card">
      <div class="esim-head"><span aria-hidden="true">📶</span><div><b>אינטרנט בחו״ל עם ${ESIM.app}</b><small>כרטיס eSIM דיגיטלי, בלי לחפש סים בשדה. בקנייה הראשונה מקבלים החזר של עד 5$</small></div></div>
      <a class="esim-get" href="${android ? ESIM.android : ESIM.ios}" target="_blank" rel="noopener">להורדת האפליקציה</a>
      <p class="esim-hint" hidden>✓ קוד ההטבה הועתק. בקנייה הראשונה בחרו <b>Reward Options</b> ← <b>Referral Bonus</b> והדביקו.</p>
      <small class="esim-note">ההטבה ניתנת דרך קוד הזמנה של מפתח האתר</small></div>`;
  };
  const copyCode = () => {
    try { navigator.clipboard?.writeText(ESIM.code).catch(() => {}); } catch {}
    try {  // fallback for browsers without the clipboard API
      const ta = Object.assign(document.createElement("textarea"), { value: ESIM.code });
      ta.style.cssText = "position:fixed;opacity:0"; document.body.append(ta); ta.select(); document.execCommand("copy"); ta.remove();
    } catch {}
  };
  // capture phase: runs before the external-link notice, while the tap still counts as a user gesture
  document.addEventListener("click", e => {
    const a = e.target.closest?.(".esim-get"); if (!a) return;
    copyCode();
    a.closest(".esim-card").querySelector(".esim-hint").hidden = false;
  }, true);
  const slot = document.getElementById("esimSlot");
  if (slot) slot.innerHTML = window.esimCard();

  window.openBooking = t => {
    const its = [t.outbound, t.inbound].filter(Boolean);
    const codes = [...new Set(its.flatMap(x => x.segments.map(s => s.airline)).filter(Boolean))];
    const found = t.outbound.booking_links?.[0];
    const selfT = its.some(x => x.self_transfer);
    const fmt = n => Math.round(n).toLocaleString(window.LOCALE || "he-IL");
    let host = ""; try { host = new URL(found).hostname.replace(/^www\./, ""); } catch {}
    modal.querySelector("#bookBody").innerHTML = `
      <h2 id="bookTitle">איפה להזמין?</h2>
      <p>${esc(t.destination_name || t.destination)} · המחיר שמצאנו: <b>${fmt(t.total_price)} ₪</b>. כדאי לבדוק בכמה מקומות, המחיר משתנה בין האתרים.</p>
      ${found ? `<div class="book-group">המחיר שמצאנו</div>${row(host || "לאתר ההזמנה", "האתר שבו נמצא המחיר הזה", found, "is-best")}` : ""}
      ${codes.length ? `<div class="book-group">ישירות בחברת התעופה</div>${codes.map(c => { const a = airline(c); return row(a.name, "האתר הרשמי של החברה, בלי מתווכים", a.url); }).join("")}` : ""}
      ${selfT ? `<p class="book-note">⚠️ זה קונקשן עצמאי: צריך להזמין כל טיסה בנפרד, אצל כל חברה.</p>` : ""}
      <div class="book-group">השוואה בכל מנועי החיפוש</div>${engines(t).map(e => row(...e)).join("")}
      ${window.esimCard ? window.esimCard() : ""}`;
    modal.classList.add("is-open");
    modal.querySelector(".book-opt")?.focus();
  };

  /* ---- Leaving the site: notice before every external link ---- */
  const leave = document.createElement("div");
  leave.className = "modal-backdrop leave-backdrop";
  leave.innerHTML = `<div class="modal leave-modal" role="alertdialog" aria-modal="true" aria-labelledby="leaveTitle" aria-describedby="leaveText">
    <div class="leave-icon" aria-hidden="true">✈️</div>
    <h2 id="leaveTitle">הינך מועבר/ת לאתר חיצוני</h2>
    <div class="leave-host" id="leaveHost"></div>
    <p id="leaveText">ההזמנה, התשלום, המחיר הסופי ותנאי הביטול נקבעים באתר החיצוני בלבד. סוכן החופשות הוא כלי חינמי להשוואת מחירים, <b>ולמפתח אין שום אחריות</b> על האתר החיצוני, על המחירים, הזמינות, ההזמנה או השירות שם. לפני תשלום כדאי לבדוק את המחיר הסופי, הכבודה ותנאי הביטול.</p>
    <label class="leave-skip"><input type="checkbox" id="leaveSkip"> לא להציג שוב בביקור הזה</label>
    <div class="modal-actions"><button type="button" class="btn-primary" id="leaveGo">המשך לאתר</button><button type="button" class="btn-secondary" data-close>ביטול</button></div></div>`;
  document.body.append(leave);
  let pending = null, opener = null;
  const closeLeave = () => { leave.classList.remove("is-open"); pending = null; opener?.focus(); };
  leave.addEventListener("click", e => { if (e.target === leave || e.target.matches("[data-close]")) closeLeave(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && leave.classList.contains("is-open")) closeLeave(); });
  leave.querySelector("#leaveGo").addEventListener("click", () => {
    if (leave.querySelector("#leaveSkip").checked) sessionStorage.setItem("leaveOk", "1");
    const url = pending; closeLeave();
    if (url) window.open(url, "_blank", "noopener");
  });
  document.addEventListener("click", e => {
    const a = e.target.closest?.("a[href]");
    if (!a || e.defaultPrevented || e.button !== 0) return;
    let u; try { u = new URL(a.href, location.href); } catch { return; }
    if (!/^https?:$/.test(u.protocol) || u.hostname === location.hostname) return;
    if (sessionStorage.getItem("leaveOk")) return;
    e.preventDefault();
    pending = u.href; opener = a;
    leave.querySelector("#leaveHost").textContent = u.hostname.replace(/^www\./, "");
    leave.querySelector("#leaveSkip").checked = false;
    leave.classList.add("is-open");
    leave.querySelector("#leaveGo").focus();
  }, true);
})();

/* ---- Progress line: fills when you open something on the site (tab, window, page, search), then disappears ---- */
(() => {
  const bar = document.createElement("div");
  bar.className = "top-load"; bar.setAttribute("aria-hidden", "true"); bar.innerHTML = "<span></span>";
  document.body.append(bar);
  const fill = bar.firstChild;
  let busy = 0, level = 0, creep = null, hideT = null;
  const set = v => { level = v; fill.style.transform = `scaleX(${v})`; };
  function start() {
    clearTimeout(hideT);
    if (!bar.classList.contains("is-on")) { fill.style.transition = "none"; set(0); fill.offsetWidth; fill.style.transition = ""; }
    bar.classList.add("is-on"); set(Math.max(level, 0.3));
    clearInterval(creep);
    creep = setInterval(() => set(level + (0.9 - level) * 0.12), 250);  // slows down as it nears 90%
  }
  function done() {
    if (busy > 0) return;
    clearInterval(creep); set(1);
    hideT = setTimeout(() => { bar.classList.remove("is-on"); setTimeout(() => { if (!bar.classList.contains("is-on")) set(0); }, 400); }, 300);
  }
  const pulse = () => { start(); setTimeout(done, 350); };
  window.progress = {start, done, pulse};

  // server calls (searches, deals, packages...)
  const quiet = /\/api\/(auth\/me|meta)\b/;
  const orig = window.fetch.bind(window);
  window.fetch = (input, init) => {
    const url = typeof input === "string" ? input : input?.url || "";
    if (!url.includes("/api/") || quiet.test(url)) return orig(input, init);
    busy++; start();
    return orig(input, init).finally(() => { busy = Math.max(0, busy - 1); done(); });
  };
  // opening a tab, a window or another page of the site
  document.addEventListener("click", e => {
    const t = e.target.closest?.(".tab-btn, .btn-book, .rail-btn, #loginBtn, .back-btn, .btn-back-deals, .back-link");
    if (t) pulse();
    const a = e.target.closest?.("a[href]");
    if (a && !a.target && a.origin === location.origin && !a.hash && !e.defaultPrevented) start();
  });
  window.addEventListener("pageshow", () => { if (!busy) done(); });
})();

/* ---- "Back" everywhere: a back button in every window, and the phone's back gesture closes it ---- */
(() => {
  const closeOverlay = el => {
    const c = el.querySelector("[data-close]:not(.back-btn), .a11y-close");
    if (c) c.click(); else el.classList.remove("is-open");
  };
  const overlays = [...document.querySelectorAll(".modal-backdrop, .agent-drawer, .a11y-panel")];
  overlays.forEach(el => {
    const box = el.querySelector(".modal");
    if (box) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "back-btn"; b.innerHTML = '<span aria-hidden="true">→</span> חזור';
      b.addEventListener("click", () => closeOverlay(el));
      box.prepend(b);
    }
  });
  const head = document.querySelector(".agent-head [data-close]");
  if (head) { head.classList.add("head-back"); head.innerHTML = '<span aria-hidden="true">→</span> חזור'; head.setAttribute("aria-label", "חזור"); }

  const stack = []; let ignorePops = 0;
  const watch = new MutationObserver(records => records.forEach(({target: el}) => {
    const open = el.classList.contains("is-open");
    if (open && !stack.includes(el)) { stack.push(el); history.pushState({overlay: true}, ""); }
    else if (!open && stack.includes(el)) {
      stack.splice(stack.indexOf(el), 1);
      if (el._byPop) el._byPop = false;
      else { ignorePops++; history.back(); }
    }
  }));
  overlays.forEach(el => watch.observe(el, {attributes: true, attributeFilter: ["class"]}));
  window.addEventListener("popstate", () => {
    if (ignorePops > 0) { ignorePops--; return; }
    const el = stack[stack.length - 1];
    if (el) { el._byPop = true; closeOverlay(el); }
  });

  // Legal pages: a back link above the title
  const legal = document.querySelector("main.legal");
  if (legal) {
    const a = document.createElement("a");
    a.className = "back-link"; a.href = "/"; a.innerHTML = '<span aria-hidden="true">→</span> חזרה לאתר';
    a.addEventListener("click", e => {
      if (document.referrer && new URL(document.referrer).origin === location.origin) { e.preventDefault(); history.back(); }
    });
    legal.prepend(a);
  }
})();
