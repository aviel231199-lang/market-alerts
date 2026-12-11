/* Live world map in the hero: planes fly from Tel Aviv / Haifa to the destinations on screen,
   and a few more cross the rest of the world. Pause button; still under reduced motion. */
(function () {
  const host = document.getElementById("heroMap");
  if (!host) return;
  const NS = "http://www.w3.org/2000/svg";
  const stage = host.closest(".hero-stage");
  const pauseBtn = document.getElementById("mapPause");
  const ticket = document.getElementById("heroTicket");
  const routesBox = document.getElementById("heroRoutes");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const self = document.currentScript || document.querySelector('script[src*="worldmap.js"]');
  const ver = (self && (self.src.split("?v=")[1] || "")) || "";
  const T = s => (window.T ? window.T(s) : s);
  const LOC = () => window.LOCALE || "he-IL";

  const PLANE = "M7,0 L2.4,-1.1 L-0.6,-6.6 L-2.2,-6.6 L-0.4,-1.2 L-4.2,-1 L-5.6,-3 L-6.6,-3 L-5.8,0 L-6.6,3 L-5.6,3 L-4.2,1 L-0.4,1.2 L-2.2,6.6 L-0.6,6.6 L2.4,1.1 Z";
  const DEFAULT = ["ATH", "LCA", "BUD", "PRG", "FCO", "BCN", "LON", "PAR", "DXB", "BKK", "TBS", "VIE", "RHO", "IST"];
  const WORLD = [["NYC", "LON"], ["LAX", "NRT"], ["GRU", "LIS"], ["JNB", "DXB"], ["SIN", "SYD"], ["HKG", "NRT"], ["YYZ", "PAR"],
    ["MIA", "MAD"], ["DEL", "LON"], ["CAI", "IST"], ["NBO", "DXB"], ["MEX", "MAD"], ["BKK", "HKG"], ["CPT", "GRU"], ["NYC", "LAX"], ["DXB", "SIN"]];

  let W = null, photo = null, svg, gLand, gRoutes, gTrails, gPlanes, gDots, gLabels, hubDot = {};
  let hubRoutes = [], worldRoutes = [], planes = [], running = true, visible = true, last = 0, raf = 0, unit = 1;
  let trips = null, routeTrips = {};

  const el = (name, attrs, parent) => {
    const n = document.createElementNS(NS, name);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  };

  function arcD(a, b) {
    const [x1, y1] = a, [x2, y2] = b;
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2, dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy);
    let nx = -dy / len, ny = dx / len;
    if (ny > 0) { nx = -nx; ny = -ny; }            // bow the arc toward the north
    const h = Math.min(len * 0.28, 70);
    return `M${x1},${y1} Q${(mx + nx * h).toFixed(1)},${(my + ny * h).toFixed(1)} ${x2},${y2}`;
  }

  function build(data) {
    W = data;
    svg = el("svg", { viewBox: `0 0 ${W.w} ${W.h}`, preserveAspectRatio: "xMidYMid slice", role: "presentation", focusable: "false" });
    const defs = el("defs", {}, svg);
    const pat = el("pattern", { id: "wmDots", width: 6, height: 6, patternUnits: "userSpaceOnUse" }, defs);
    el("circle", { cx: 1, cy: 1, r: 0.55, class: "wm-ocean-dot" }, pat);
    const ocean = el("radialGradient", { id: "wmOcean", cx: "0.55", cy: "0.42", r: "0.75" }, defs);
    el("stop", { offset: "0", "stop-color": "#5b9cc9" }, ocean);
    el("stop", { offset: "0.55", "stop-color": "#3b7cb0" }, ocean);
    el("stop", { offset: "1", "stop-color": "#1f5684" }, ocean);
    const glow = el("radialGradient", { id: "wmGlow" }, defs);
    el("stop", { offset: "0", "stop-color": "#dafa9c", "stop-opacity": "0.22" }, glow);
    el("stop", { offset: "1", "stop-color": "#dafa9c", "stop-opacity": "0" }, glow);

    el("rect", { x: -2000, y: -2000, width: 5000, height: 5000, fill: "url(#wmDots)" }, svg);
    el("rect", { x: -2000, y: -2000, width: 5000, height: 5000, class: "wm-ocean", fill: "url(#wmOcean)" }, svg);
    el("path", { d: W.countries.map(c => c[1]).join(""), class: "wm-shore" }, svg);
    el("path", { d: W.countries.map(c => c[1]).join(""), class: "wm-shore wm-shore-2" }, svg);
    gLand = el("g", { class: "wm-countries" }, svg);
    for (const [cc, d] of W.countries) {
      const p = el("path", { d, class: "wm-c", "data-cc": cc }, gLand);
      p.style.setProperty("--bio", biome(cc));
    }
    gRoutes = el("g", {}, svg);
    gTrails = el("g", {}, svg);
    gDots = el("g", {}, svg);
    // hubs
    for (const code of ["TLV", "HFA"]) {
      const [x, y] = W.pts[code];
      const g = el("g", {}, gDots);
      if (code === "TLV") el("circle", { cx: x, cy: y, r: 26, fill: "url(#wmGlow)" }, g);
      el("circle", { cx: x, cy: y, r: 3, class: "wm-ring" }, g);
      el("circle", { cx: x, cy: y, r: 3, class: "wm-ring r2" }, g);
      el("circle", { cx: x, cy: y, r: code === "TLV" ? 2.6 : 1.8, class: "wm-hub" }, g);
      hubDot[code] = g;
    }
    gPlanes = el("g", {}, svg);
    gLabels = el("g", {}, svg);
    /* Satellite photo layer (cream background): a real image of the Earth with slow drifting clouds */
    photo = document.createElement("div");
    photo.className = "wm-photo";
    photo.innerHTML = '<img class="wm-earth" alt="" decoding="async"><div class="wm-clouds"></div>';
    host.appendChild(photo);
    host.appendChild(svg);
    loadPhoto();

    worldRoutes = WORLD.filter(([a, b]) => W.pts[a] && W.pts[b]).map(([a, b]) => makeRoute(a, b, true));
    for (const r of worldRoutes) {
      el("circle", { cx: W.pts[r.from][0], cy: W.pts[r.from][1], r: 1.3, class: "wm-dot is-world" }, gDots);
      el("circle", { cx: W.pts[r.to][0], cy: W.pts[r.to][1], r: 1.3, class: "wm-dot is-world" }, gDots);
    }
    setHubRoutes(trips || null);
    fit();
    spawnAll();
    if (!reduce.matches) start(); else still();
  }

  /* Natural colours per country, by its main land cover (used by the cream background) */
  const BIOMES = {
    rain: ["#3d6b30", "BR CO VE GY SR EC PE CD CG GA CM CF GQ ID MY PG BN PH LA KH VN MM LR SL CR PA NI HN GT BZ LK TW UG RW BI SB TL"],
    forest: ["#56803f", "RU CA FI SE NO EE LV LT BY PL DE CZ SK AT CH SI HR BA RS ME XK RO HU UA MD FR BE NL LU DK GB IE JP KR KP NZ GE BG AL MK IT PT US CL TH BD JM CU DO HT PR BS FJ VU"],
    savanna: ["#8b8f4c", "AO ZM ZW MZ MW TZ KE ET SS NG BJ TG GH CI GN GW SN GM BF MX AR UY PY BO ZA IN NP BT CN ES GR TR CY AZ AM MG LS SZ TT"],
    steppe: ["#b0915e", "KZ MN UZ KG TJ AF IR IQ SY LB IL PS PK NA BW SO DJ ER TN MA AU FK"],
    desert: ["#cfa96c", "EG LY DZ MR ML NE TD SD EH SA YE OM AE QA KW TM JO"],
    ice: ["#eef1ee", "GL AQ TF"],
    tundra: ["#9d9a82", "IS"],
  };
  const BIO = {};
  for (const [, [col, list]] of Object.entries(BIOMES)) for (const c of list.split(" ")) BIO[c] = col;
  function biome(cc) {
    const base = BIO[cc] || "#8f8a55";
    let h = 0; for (const ch of cc) h = (h * 31 + ch.charCodeAt(0)) % 997;
    const j = ((h % 13) - 6) * 2.2;                       // small per-country shift, so neighbours differ a little
    const n = parseInt(base.slice(1), 16), f = v => Math.max(0, Math.min(255, Math.round(v + j)));
    return `rgb(${f(n >> 16)}, ${f((n >> 8) & 255)}, ${f(n & 255)})`;
  }

  function loadPhoto() {
    if (!photo || document.documentElement.getAttribute("data-bg") !== "cream") return;
    const img = photo.querySelector(".wm-earth");
    if (!img.getAttribute("src")) {
      img.onload = () => photo.classList.add("is-on");
      img.src = "/static/img/earth-map.webp" + (ver ? "?v=" + ver : "");
      photo.querySelector(".wm-clouds").style.backgroundImage = `url(/static/img/clouds.webp${ver ? "?v=" + ver : ""})`;
    }
  }
  window.addEventListener("bg:change", loadPhoto);

  function makeRoute(from, to, world, trip) {
    const d = arcD(W.pts[from], W.pts[to]);
    const path = el("path", { d, class: "wm-route" + (world ? " is-world" : "") }, gRoutes);
    return { from, to, world, trip, path, len: path.getTotalLength() };
  }

  function setHubRoutes(list) {
    if (!W) return;
    for (const r of hubRoutes) { r.path.remove(); if (r.dot) r.dot.remove(); }
    hubRoutes = [];
    routeTrips = {};
    let picks = [];
    if (list && list.length) {
      const seen = new Set();
      list.forEach((t, i) => {
        const to = t.destination, from = (t.outbound && t.outbound.segments && t.outbound.segments[0] && t.outbound.segments[0].origin) || "TLV";
        if (!W.pts[to] || seen.has(to)) return;
        seen.add(to);
        picks.push({ from: W.pts[from] ? from : "TLV", to, trip: { name: t.destination_name || to, price: t.total_price, i, t } });
      });
    }
    if (!picks.length) picks = DEFAULT.filter(c => W.pts[c]).map(to => ({ from: "TLV", to, trip: null }));
    picks = picks.slice(0, 14);
    for (const p of picks) {
      const r = makeRoute(p.from, p.to, false, p.trip);
      r.dot = el("circle", { cx: W.pts[p.to][0], cy: W.pts[p.to][1], r: 1.9, class: "wm-dot" }, gDots);
      hubRoutes.push(r);
    }
    // retarget hub planes
    planes.filter(p => !p.route.world).forEach((p, k) => assign(p, hubRoutes[k % hubRoutes.length], Math.random() * 0.8));
    renderChips(list);
    markCountries(list);
    if (reduce.matches || !running) still();
  }

  function fit() {
    if (!svg) return;
    const r = host.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const a = r.width / r.height, mobile = r.width < 1060;
    const rtl = document.documentElement.dir === "rtl";
    const [hx, hy] = W.pts.TLV;
    let vw, fx, fy;
    if (r.width < 1060) { vw = Math.max(400, Math.min(700, r.width * 0.78)); fx = 0.5; fy = 0.5; }
    else { vw = Math.min(W.w * 1.02, W.h * a); fx = rtl ? 0.40 : 0.64; fy = 0.43; }
    const vh = vw / a;
    let x0 = hx - fx * vw, y0 = hy - fy * vh;
    if (!mobile && vw >= W.w * 0.95) y0 = Math.max(-20, Math.min(y0, W.h - vh + 10));
    svg.setAttribute("viewBox", `${x0.toFixed(1)} ${y0.toFixed(1)} ${vw.toFixed(1)} ${vh.toFixed(1)}`);
    unit = vw / r.width;                         // svg units per CSS pixel
    if (photo) {                                 // keep the photo exactly under the vector map
      const k = r.width / vw;
      photo.style.width = (W.w * k).toFixed(1) + "px"; photo.style.height = (W.h * k).toFixed(1) + "px";
      photo.style.transform = `translate(${(-x0 * k).toFixed(1)}px, ${(-y0 * k).toFixed(1)}px)`;
    }
    for (const p of planes) p.node.setAttribute("data-s", (p.route.world ? 1.15 : 1.5) * unit);
  }

  function spawnAll() {
    const nHub = Math.min(6, Math.max(3, hubRoutes.length));
    const nWorld = Math.min(5, worldRoutes.length);
    for (let k = 0; k < nHub; k++) planes.push(makePlane(false, hubRoutes[k % hubRoutes.length], k / nHub));
    const shuffled = worldRoutes.slice().sort(() => Math.random() - 0.5);
    for (let k = 0; k < nWorld; k++) planes.push(makePlane(true, shuffled[k], Math.random()));
  }

  function makePlane(world, route, t) {
    const trail = el("path", { class: "wm-trail" + (world ? " is-world" : "") }, gTrails);
    const node = el("path", { d: PLANE, class: "wm-plane" + (world ? " is-world" : "") }, gPlanes);
    const p = { world, trail, node, route: null, t: 0, back: false, dur: 6 };
    assign(p, route, t);
    p.node.setAttribute("data-s", (world ? 1.15 : 1.5) * unit);
    return p;
  }

  function assign(p, route, t) {
    if (!route) return;
    p.route = route; p.t = t || 0; p.back = false;
    p.dur = 3.2 + route.len / (route.world ? 34 : 30);
    p.trail.setAttribute("d", route.path.getAttribute("d"));
  }

  const ease = t => 0.5 - Math.cos(Math.PI * t) / 2;

  function place(p) {
    const r = p.route; if (!r) return;
    const e = ease(Math.min(1, Math.max(0, p.t)));
    const s = p.back ? 1 - e : e;
    const pos = s * r.len;
    const a = r.path.getPointAtLength(pos);
    const b = r.path.getPointAtLength(Math.min(r.len, Math.max(0, pos + (p.back ? -0.6 : 0.6))));
    let ang = Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI;
    if (pos >= r.len - 0.6 && !p.back) {
      const c = r.path.getPointAtLength(r.len - 0.6); ang = Math.atan2(a.y - c.y, a.x - c.x) * 180 / Math.PI;
    }
    const sc = parseFloat(p.node.getAttribute("data-s")) || 1;
    p.node.setAttribute("transform", `translate(${a.x.toFixed(2)},${a.y.toFixed(2)}) rotate(${ang.toFixed(1)}) scale(${sc.toFixed(3)})`);
    const trail = Math.min(r.len, 46 * Math.min(1, unit * 1.4) + 6);
    const head = pos, tail = p.back ? Math.min(r.len, head + trail) : Math.max(0, head - trail);
    const startAt = Math.min(head, tail), span = Math.abs(head - tail);
    p.trail.setAttribute("stroke-dasharray", `0 ${startAt.toFixed(2)} ${span.toFixed(2)} ${(r.len + 10).toFixed(2)}`);
    const fade = Math.min(1, p.t * 6, (1 - p.t) * 6);
    p.trail.style.opacity = fade.toFixed(2);
  }

  function land(p) {
    const r = p.route;
    if (!r.world) {
      const at = p.back ? r.from : r.to;
      if (!p.back && r.trip) label(r, at);
      if (!p.back && r.trip && p === planes[0]) setTicket(r);
      if (!p.back) { p.back = true; p.t = 0; return; }   // fly home on the same route
      assign(p, hubRoutes[Math.floor(Math.random() * hubRoutes.length)], 0); p.back = false;
    } else {
      const free = worldRoutes.filter(w => !planes.some(q => q.route === w));
      assign(p, free.length ? free[Math.floor(Math.random() * free.length)] : r, 0);
    }
  }

  const money = v => Math.round(v).toLocaleString(LOC()) + " ₪";

  const shown = [];
  function label(r, code) {
    let [x, y] = W.pts[code];
    const k = Math.max(0.5, unit);
    const now = performance.now();
    for (let i = shown.length - 1; i >= 0; i--) if (now - shown[i].at > 3100) shown.splice(i, 1);
    if (shown.some(o => Math.abs(o.x - x) < 120 * k && Math.abs(o.y - y) < 28 * k)) return;   // keep labels apart
    shown.push({ x, y, at: now });
    const g = el("g", { class: "wm-label", opacity: 0 }, gLabels);
    const fs = 11.5 * k;
    const t = el("text", { x: 0, y: 0, "font-size": fs.toFixed(2), "text-anchor": "middle", "dominant-baseline": "central" }, g);
    const n = document.createElementNS(NS, "tspan"); n.textContent = T(r.trip.name.replace(/\s*\(.*\)/, "")) + "  "; t.appendChild(n);
    const pr = document.createElementNS(NS, "tspan"); pr.setAttribute("class", "wm-price"); pr.textContent = money(r.trip.price); t.appendChild(pr);
    let w = 90 * k;
    try { w = t.getComputedTextLength() + 16 * k; } catch (e) {}
    const h = 22 * k;
    const rect = el("rect", { x: (-w / 2).toFixed(2), y: (-h / 2).toFixed(2), width: w.toFixed(2), height: h.toFixed(2), rx: (h / 2).toFixed(2) });
    g.insertBefore(rect, t);
    const vb = svg.viewBox.baseVal, pad = 6 * k;
    x = Math.max(vb.x + w / 2 + pad, Math.min(vb.x + vb.width - w / 2 - pad, x));   // stay on screen
    g.setAttribute("transform", `translate(${x.toFixed(1)},${(y - 16 * k).toFixed(1)})`);
    requestAnimationFrame(() => g.setAttribute("opacity", 1));
    setTimeout(() => { g.setAttribute("opacity", 0); setTimeout(() => g.remove(), 450); }, 2600);
    while (gLabels.childNodes.length > 4) gLabels.firstChild.remove();
  }

  function setTicket(r) {
    if (!ticket || !r || !r.trip) return;
    ticketTrip = r.trip.t || null;
    const html = `<small>${r.from} → ${r.to}</small><div class="tk-row"><strong>${esc(T(r.trip.name.replace(/\s*\(.*\)/, "")))}</strong><b>${money(r.trip.price)}</b></div><span class="tk-cta">${esc(T("לפרטים ולהזמנה"))} <span aria-hidden="true">←</span></span>`;
    if (ticket.hidden) { ticket.innerHTML = html; ticket.hidden = false; return; }
    ticket.classList.add("is-swap");
    setTimeout(() => { ticket.innerHTML = html; ticket.classList.remove("is-swap"); }, 260);
  }

  let ticketTrip = null;
  if (ticket) ticket.addEventListener("click", () => { if (ticketTrip && window.openBooking) window.openBooking(ticketTrip); });

  /* ---- Hover a country: its name and the cheapest deal there; click opens it ---- */
  const tip = document.createElement("div");
  tip.className = "wm-tip"; tip.hidden = true; tip.setAttribute("role", "status");
  if (stage) stage.appendChild(tip);
  const LANGC = () => (window.LANG || document.documentElement.lang || "he");
  let names = null;
  const cname = cc => {
    try { if (!names || names.l !== LANGC()) names = { l: LANGC(), dn: new Intl.DisplayNames([LANGC()], { type: "region" }), he: new Intl.DisplayNames(["he"], { type: "region" }) }; return names.dn.of(cc); }
    catch (e) { return cc; }
  };
  const heName = cc => { try { cname(cc); return names.he.of(cc); } catch (e) { return cc; } };
  let byCountry = {};
  function markCountries(list) {
    byCountry = {};
    (list || []).forEach((t, i) => {
      const cc = W.cc[t.destination]; if (!cc) return;
      const cur = byCountry[cc];
      if (!cur) byCountry[cc] = { best: t, n: 1 };
      else { cur.n++; if (t.total_price < cur.best.total_price) cur.best = t; }
    });
    if (!gLand) return;
    gLand.querySelectorAll(".wm-c").forEach(p => p.classList.toggle("has-deal", !!byCountry[p.dataset.cc]));
  }
  let hot = null, tapped = null;
  function showTip(path, ev) {
    if (hot !== path) { if (hot) hot.classList.remove("is-hot"); hot = path; path.classList.add("is-hot"); gLand.appendChild(path); }
    const cc = path.dataset.cc, d = byCountry[cc];
    const name = cname(cc);
    tip.innerHTML = d
      ? `<strong>${esc(name)}</strong><span class="wm-tip-row">${esc(T(d.best.destination_name || d.best.destination))} · <b>${money(d.best.total_price)}</b></span><span class="wm-tip-cta">${esc(T("לחצו לדיל"))}</span>`
      : `<strong>${esc(name)}</strong><span class="wm-tip-cta">${esc(T("אין דיל כרגע · לחצו לחיפוש"))}</span>`;
    tip.classList.toggle("has-deal", !!d);
    tip.hidden = false;
    const box = stage.getBoundingClientRect();
    let x = ev.clientX - box.left, y = ev.clientY - box.top;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    x = Math.max(8, Math.min(box.width - w - 8, x - w / 2));
    y = y - h - 16 < 8 ? y + 22 : y - h - 16;
    tip.style.transform = `translate(${x.toFixed(0)}px, ${y.toFixed(0)}px)`;
  }
  function hideTip() { tip.hidden = true; if (hot) hot.classList.remove("is-hot"); hot = null; }
  function act(path) {
    const cc = path.dataset.cc, d = byCountry[cc];
    hideTip();
    if (d && window.openBooking) { window.openBooking(d.best); return; }
    const box = document.getElementById("askText"), form = document.getElementById("searchForm");
    if (box && form) { box.value = "טיסה ל" + heName(cc); form.requestSubmit ? form.requestSubmit() : form.dispatchEvent(new Event("submit", { cancelable: true })); }
  }
  host.addEventListener("pointermove", e => {
    if (e.pointerType === "touch") return;
    const p = e.target.closest && e.target.closest(".wm-c");
    p ? showTip(p, e) : hideTip();
  });
  host.addEventListener("pointerleave", hideTip);
  host.addEventListener("click", e => {
    const p = e.target.closest && e.target.closest(".wm-c");
    if (!p) { hideTip(); tapped = null; return; }
    const touch = e.pointerType === "touch" || (window.matchMedia && matchMedia("(hover: none)").matches);
    if (touch && tapped !== p) { tapped = p; showTip(p, e); return; }   // first tap shows, second opens
    tapped = null; act(p);
  });

  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function renderChips(list) {
    if (!routesBox) return;
    if (!list || !list.length) { routesBox.innerHTML = ""; return; }
    const seen = new Set();
    const best = list.map((t, i) => ({ t, i })).filter(({ t }) => { if (seen.has(t.destination)) return false; seen.add(t.destination); return true; })
      .sort((a, b) => a.t.total_price - b.t.total_price).slice(0, 3);
    routesBox.innerHTML = best.map(({ t, i }) =>
      `<button type="button" class="route-chip" data-trip="${i}">${esc(t.destination_name || t.destination)} <b>${money(t.total_price)}</b></button>`).join("");
    const first = hubRoutes.find(r => r.trip);
    if (first && ticket && ticket.hidden) setTicket(first);
  }
  if (routesBox) routesBox.addEventListener("click", e => {
    const b = e.target.closest(".route-chip"); if (!b) return;
    const card = document.getElementById("trip-" + b.dataset.trip);
    if (card) { card.scrollIntoView({ behavior: reduce.matches ? "auto" : "smooth", block: "center" }); card.classList.add("is-flash"); setTimeout(() => card.classList.remove("is-flash"), 1600); }
  });

  function frame(now) {
    raf = 0;
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 0;
    last = now;
    for (const p of planes) {
      p.t += dt / p.dur;
      if (p.t >= 1) land(p);
      place(p);
    }
    if (running && visible) raf = requestAnimationFrame(frame);
  }
  function start() { if (!raf && running && visible && !reduce.matches) { last = 0; raf = requestAnimationFrame(frame); } }
  function stop() { if (raf) cancelAnimationFrame(raf); raf = 0; }
  function still() { stop(); planes.forEach((p, k) => { if (p.t < 0.15 || p.t > 0.85) p.t = 0.35 + (k % 4) * 0.12; place(p); }); }

  if (pauseBtn) pauseBtn.addEventListener("click", () => {
    running = !running;
    pauseBtn.setAttribute("aria-pressed", String(!running));
    pauseBtn.setAttribute("aria-label", running ? T("עצירת האנימציה") : T("הפעלת האנימציה"));
    pauseBtn.innerHTML = `<span aria-hidden="true">${running ? "❚❚" : "▶"}</span>`;
    stage && stage.classList.toggle("is-paused", !running);
    running ? start() : stop();
  });
  reduce.addEventListener && reduce.addEventListener("change", () => (reduce.matches ? still() : start()));
  if ("IntersectionObserver" in window) new IntersectionObserver(es => { visible = es[0].isIntersecting; visible ? start() : stop(); }).observe(host);
  document.addEventListener("visibilitychange", () => (document.hidden ? stop() : start()));
  let rz = 0;
  window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { fit(); if (!raf) planes.forEach(place); }, 120); });
  window.addEventListener("trips:shown", e => { trips = e.detail || []; setHubRoutes(trips); });

  fetch("/static/world.json" + (ver ? "?v=" + ver : ""), { cache: "force-cache" })
    .then(r => r.json()).then(build).catch(() => { host.classList.add("is-off"); });
})();
