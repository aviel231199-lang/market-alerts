/* Site languages: Hebrew (the page's own text), English and Russian.
   The language comes from the visitor's choice (saved) or their phone/browser language, never from their IP.
   Hebrew text on the page is translated in place by looking it up in I18N_DICT (exact strings) and
   I18N_PATTERNS (strings with numbers or names in them); anything not found stays in Hebrew. */
(() => {
  const SUPPORTED = ["he", "en", "ru"];
  function pick() {
    const saved = localStorage.getItem("lang");
    if (SUPPORTED.includes(saved)) return saved;
    for (const l of navigator.languages || [navigator.language || ""]) {
      const c = (l || "").slice(0, 2).toLowerCase();
      if (c === "iw" || c === "he") return "he";
      if (c === "ru" || c === "uk" || c === "be" || c === "kk") return "ru";
      if (c === "en") return "en";
    }
    // Any other language: English is easier to follow than Hebrew
    return (navigator.language || "he").toLowerCase().startsWith("he") ? "he" : "en";
  }
  const LANG = pick();
  window.LANG = LANG;
  window.LOCALE = {he: "he-IL", en: "en-GB", ru: "ru-RU"}[LANG];
  document.cookie = `lang=${LANG}; path=/; max-age=31536000; samesite=lax`;  // the server writes its texts in this language
  const col = LANG === "en" ? 0 : 1;
  const HEB = /[֐-׿]/;
  const dict = Object.create(null);
  const patterns = [];
  const misses = window.I18N_MISSES = new Set();
  Object.assign(dict, window.I18N_DICT || {});
  patterns.push(...(window.I18N_PATTERNS || []));

  function look(core) {
    const hit = dict[core];
    if (hit) return hit[col];
    for (const [re, out] of patterns) {
      const m = core.match(re);
      if (m) {
        const tpl = out[col];
        return typeof tpl === "function" ? tpl(...m.slice(1)) : tpl.replace(/\$(\d)/g, (_, i) => find(m[+i] || "") ?? m[+i] ?? "");
      }
    }
    return null;
  }
  function find(core, depth = 0) {
    if (!HEB.test(core)) return core;
    let out = look(core);
    if (out != null || depth > 3) return out;
    const lead = core.match(/^([^\u0590-\u05FFA-Za-z0-9"'(]+)([\s\S]+)$/);   // leading emoji / symbols
    if (lead) { const r = find(lead[2], depth + 1); if (r != null) return lead[1] + r; }
    const tail = core.match(/^([\s\S]+?)([^\u0590-\u05FFA-Za-z0-9")]+)$/);    // trailing ":" / "…"
    if (tail) { const r = find(tail[1], depth + 1); if (r != null) return r + tail[2]; }
    for (const sep of [" · ", ", "]) {                                             // "Rome · 3 nights"
      if (!core.includes(sep)) continue;
      const parts = core.split(sep).map(x => find(x.trim(), depth + 1));
      if (parts.every(x => x != null)) return parts.join(sep);
    }
    const kv = core.match(/^([^:]+):\s+([\s\S]+)$/);                              // "label: value"
    if (kv) { const k = find(kv[1], depth + 1), v = find(kv[2], depth + 1); if (k != null && v != null) return k + ": " + v; }
    return null;
  }
  function tr(s) {
    if (LANG === "he" || !s || !HEB.test(s)) return s;
    const m = s.match(/^(\s*)([\s\S]*?)(\s*)$/);
    const out = find(m[2]);
    if (out == null) { misses.add(m[2]); return s; }
    return m[1] + out + m[3];
  }
  window.T = (s, vars) => {
    let r = tr(s);
    if (vars) r = r.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
    return r;
  };
  window.I18N_ADD = (d, p) => {
    Object.assign(dict, d || {});
    if (p) patterns.push(...p);
    if (LANG !== "he" && document.body) walk(document.body);
  };

  const ATTRS = ["placeholder", "aria-label", "title", "alt"];
  const SKIP = new Set(["SCRIPT", "STYLE", "TEXTAREA", "CODE", "NOSCRIPT"]);
  function walk(root) {
    if (root.nodeType === 3) { const v = tr(root.nodeValue); if (v !== root.nodeValue) root.nodeValue = v; return; }
    if (root.nodeType !== 1 || SKIP.has(root.tagName) || root.closest?.("[data-no-i18n]")) return;
    for (const a of ATTRS) {
      const v = root.getAttribute?.(a);
      if (v && HEB.test(v)) { const t = tr(v); if (t !== v) root.setAttribute(a, t); }
    }
    if (root.tagName === "INPUT" && /^(button|submit)$/.test(root.type) && HEB.test(root.value)) { const t = tr(root.value); if (t !== root.value) root.value = t; }
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: n => n.nodeType === 1 && (SKIP.has(n.tagName) || n.hasAttribute("data-no-i18n")) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    let n = w.nextNode();
    while (n) {
      if (n.nodeType === 3) { if (n.nodeValue.trim() === "→") n.nodeValue = n.nodeValue.replace("→", "←"); else if (HEB.test(n.nodeValue)) { const v = tr(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v; } }
      else for (const a of ATTRS) { const v = n.getAttribute(a); if (v && HEB.test(v)) { const t = tr(v); if (t !== v) n.setAttribute(a, t); } }
      n = w.nextNode();
    }
  }

  if (LANG !== "he") {
    document.documentElement.lang = LANG;
    document.documentElement.dir = "ltr";
    document.documentElement.classList.add("is-ltr");
    const start = () => {
      walk(document.body);
      if (document.title && HEB.test(document.title)) document.title = tr(document.title);
      new MutationObserver(list => {
        for (const r of list) {
          if (r.type === "characterData") walk(r.target);
          else if (r.type === "attributes") walk(r.target);
          else r.addedNodes.forEach(walk);
        }
      }).observe(document.body, {childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS});
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  }

  /* Language switcher, placed in the header */
  window.setLang = l => { localStorage.setItem("lang", l); document.cookie = `lang=${l}; path=/; max-age=31536000; samesite=lax`; location.reload(); };
  const FLAGS = {
    he: '<svg viewBox="0 0 30 22" preserveAspectRatio="xMidYMid slice"><rect width="30" height="22" fill="#fff"/><rect y="2.5" width="30" height="3" fill="#0038b8"/><rect y="16.5" width="30" height="3" fill="#0038b8"/><g fill="none" stroke="#0038b8" stroke-width="1.1"><path d="M15 6.6l3.6 6.2h-7.2z"/><path d="M15 15.4l-3.6-6.2h7.2z"/></g></svg>',
    en: '<svg viewBox="0 0 60 30" preserveAspectRatio="xMidYMid slice"><rect width="60" height="30" fill="#012169"/><path d="M0,0 60,30M60,0 0,30" stroke="#fff" stroke-width="6"/><path d="M0,0 60,30M60,0 0,30" stroke="#c8102e" stroke-width="2.4"/><path d="M30,0v30M0,15h60" stroke="#fff" stroke-width="10"/><path d="M30,0v30M0,15h60" stroke="#c8102e" stroke-width="6"/></svg>',
    ru: '<svg viewBox="0 0 30 21" preserveAspectRatio="xMidYMid slice"><rect width="30" height="7" fill="#fff"/><rect y="7" width="30" height="7" fill="#0039a6"/><rect y="14" width="30" height="7" fill="#d52b1e"/></svg>',
  };
  const LANGS = [["he", "עברית", "HE"], ["en", "English", "EN"], ["ru", "Русский", "RU"]];
  window.FLAG_SVG = FLAGS;
  document.addEventListener("DOMContentLoaded", () => {
    const slot = document.querySelector(".header-actions") || document.querySelector(".site-header .container");
    if (!slot) return;
    const box = document.createElement("div");
    box.className = "lang-menu"; box.setAttribute("data-no-i18n", "");
    const cur = LANGS.find(l => l[0] === LANG) || LANGS[0];
    box.innerHTML = `<button type="button" class="lang-btn" aria-haspopup="true" aria-expanded="false" aria-label="Language / שפה / Язык: ${cur[1]}">
        <span class="flag" aria-hidden="true">${FLAGS[cur[0]]}</span><span class="lang-code">${cur[2]}</span><span class="lang-caret" aria-hidden="true">▾</span></button>
      <div class="lang-list" role="menu" hidden>${LANGS.map(([k, name]) =>
        `<button type="button" role="menuitemradio" aria-checked="${k === LANG}" lang="${k}" data-lang="${k}"><span class="flag" aria-hidden="true">${FLAGS[k]}</span><span>${name}</span></button>`).join("")}</div>`;
    const btn = box.querySelector(".lang-btn"), list = box.querySelector(".lang-list");
    const show = on => { list.hidden = !on; btn.setAttribute("aria-expanded", String(on)); };
    btn.addEventListener("click", e => { e.stopPropagation(); show(list.hidden); if (!list.hidden) list.querySelector('[aria-checked="true"]').focus(); });
    list.addEventListener("click", e => { const o = e.target.closest("[data-lang]"); if (o) { show(false); if (o.dataset.lang !== LANG) window.setLang(o.dataset.lang); } });
    document.addEventListener("click", e => { if (!box.contains(e.target)) show(false); });
    document.addEventListener("keydown", e => { if (e.key === "Escape" && !list.hidden) { show(false); btn.focus(); } });
    slot.prepend(box);
  });
})();
