/* Background choice: black, cream or yellow. Applied before paint; picker placed in the header. */
(function () {
  const BGS = [["dark", "רקע שחור", "#0f0f0f"], ["cream", "רקע שמנת", "#f6f0e4"], ["yellow", "רקע צהוב", "#f7dc5a"]];
  let bg = "dark";
  try { bg = localStorage.getItem("bg") || "dark"; } catch (e) {}
  if (!BGS.some(b => b[0] === bg)) bg = "dark";
  const root = document.documentElement;
  const setMeta = () => { const m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = BGS.find(b => b[0] === bg)[2]; };
  root.setAttribute("data-bg", bg);
  document.addEventListener("DOMContentLoaded", () => {
    setMeta();
    const slot = document.querySelector(".header-actions") || document.querySelector(".site-header .container");
    if (!slot) return;
    const T = s => (window.T ? window.T(s) : s);
    const box = document.createElement("div");
    box.className = "bg-pick"; box.setAttribute("role", "radiogroup"); box.setAttribute("aria-label", T("צבע רקע"));
    box.innerHTML = BGS.map(([k, label]) =>
      `<button type="button" role="radio" class="bg-sw bg-${k}" data-bg="${k}" aria-checked="${k === bg}" aria-label="${T(label)}" title="${T(label)}"></button>`).join("");
    const paint = () => box.querySelectorAll(".bg-sw").forEach(b => b.setAttribute("aria-checked", String(b.dataset.bg === bg)));
    box.addEventListener("click", e => {
      const b = e.target.closest(".bg-sw"); if (!b) return;
      const small = window.matchMedia("(max-width: 640px)").matches;
      if (small && !box.classList.contains("is-open") && b.dataset.bg === bg) { box.classList.add("is-open"); return; }
      bg = b.dataset.bg; box.classList.remove("is-open");
      root.setAttribute("data-bg", bg); setMeta(); paint();
      try { localStorage.setItem("bg", bg); } catch (err) {}
      window.dispatchEvent(new CustomEvent("bg:change", {detail: bg}));
    });
    document.addEventListener("click", e => { if (!box.contains(e.target)) box.classList.remove("is-open"); });
    slot.prepend(box);
  });
})();
