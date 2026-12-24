// ===== PelNavPlan หน้าโชว์โปรเจค – interactions =====
document.addEventListener("DOMContentLoaded", () => {
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => document.querySelectorAll(s);
  const thDate = (iso) => new Date(iso + "T00:00:00").toLocaleDateString("th-TH", { month: "short", year: "2-digit" });

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ---- ช่วงเวลาของแต่ละส่วน (แปลงเป็นวันที่ไทย) ----
  $$(".d[data-start]").forEach((el) => (el.textContent = `${thDate(el.dataset.start)} – ${thDate(el.dataset.end)}`));

  // ---- Reveal + เริ่ม animation ส่วน progress ----
  let started = false, ringTimer;
  const io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (!en.isIntersecting) return;
      en.target.classList.add("visible");
      if (en.target.id === "progress" && !started) { started = true; startProgress(); }
      io.unobserve(en.target);
    });
  }, { threshold: 0.1 });
  $$(".reveal").forEach((s) => io.observe(s));

  function startProgress() {
    const ring = $("#ringFg");
    if (!ring) return;
    const pct = Number(ring.dataset.pct);
    ring.style.strokeDashoffset = 2 * Math.PI * 52 * (1 - pct / 100);
    let n = 0;
    clearInterval(ringTimer);
    ringTimer = setInterval(() => {
      n = Math.min(pct, n + 1);
      $("#ringNum").textContent = n;
      if (n >= pct) clearInterval(ringTimer);
    }, 1400 / Math.max(pct, 1));
    $$(".fill").forEach((f, i) => setTimeout(() => (f.style.width = f.dataset.pct + "%"), 120 * i));
  }

  // ---- ข้อมูลความคืบหน้าสดจาก Google Sheet (ถ้าตั้งลิงก์ไว้) ----
  window.PNPLive.watch(window.PNP.sheet, window.PNP.owners, (tasks) => {
    const s = window.PNPLive.summarize(tasks, window.PNPLive.today());
    $("#heroPct").textContent = s.overall + "%";
    $$("[data-n]").forEach((el) => (el.textContent = s.count[el.dataset.n]));
    $("#ringFg").dataset.pct = s.overall;
    $("#phases").innerHTML = s.groups.map((g) => `<div class="phase">
      <div class="row"><span>${esc(g.name)} <small class="d">${thDate(g.start)} – ${thDate(g.end)}</small></span><b>${g.pct}%</b></div>
      <div class="bar"><div class="fill ${g.pct === 100 ? "full" : ""}" data-pct="${g.pct}"></div></div></div>`).join("");
    if (started) startProgress();
  });

  // ---- Nav ไฮไลต์ section ปัจจุบัน + ปุ่มกลับด้านบน ----
  const toTop = $("#toTop");
  const links = [...$$(".nav-links a")];
  const targets = links.map((a) => $(a.getAttribute("href")));
  window.addEventListener("scroll", () => {
    toTop.classList.toggle("show", window.scrollY > 600);
    let cur = -1;
    targets.forEach((t, i) => { if (t && t.getBoundingClientRect().top < 160) cur = i; });
    links.forEach((a, i) => a.classList.toggle("active", i === cur));
  }, { passive: true });
  toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

  // ---- เปิดเป็นไฟล์ (file://) YouTube จะไม่ยอมเล่น (Error 153) จึงแสดงภาพปกที่กดไปดูบน YouTube แทน ----
  const yt = $("#ytFrame");
  if (yt && location.protocol === "file:") {
    const a = document.createElement("a");
    a.className = "yt-cover"; a.target = "_blank"; a.rel = "noopener";
    a.href = `https://youtu.be/${yt.dataset.id}`;
    a.setAttribute("aria-label", yt.title);
    a.style.backgroundImage = `url(https://i.ytimg.com/vi/${yt.dataset.id}/hqdefault.jpg)`;
    a.innerHTML = '<i class="fa-brands fa-youtube"></i>';
    yt.replaceWith(a);
  }

  $$(".link-card.soon").forEach((a) => a.addEventListener("click", (e) => e.preventDefault()));

  // ---- ภาพ Workflow เลื่อนซ้าย–ขวา ----
  const flow = $("#flowPics"), dots = [...$$("[data-flow]")];
  if (flow && dots.length) {
    const step = () => flow.children[1].offsetLeft - flow.children[0].offsetLeft;
    const at = () => Math.round(flow.scrollLeft / step());
    const go = (i) => flow.scrollTo({ left: i * step(), behavior: "smooth" });
    const sync = () => {
      const i = at();
      dots.forEach((d, k) => { d.classList.toggle("on", k === i); d.setAttribute("aria-current", k === i); });
      $("#flowPrev").disabled = i <= 0;
      $("#flowNext").disabled = i >= dots.length - 1;
    };
    $("#flowPrev").addEventListener("click", () => go(at() - 1));
    $("#flowNext").addEventListener("click", () => go(at() + 1));
    dots.forEach((d, k) => d.addEventListener("click", () => go(k)));
    flow.addEventListener("scroll", sync, { passive: true });
    window.addEventListener("resize", sync);
    sync();
  }

  // ---- Modal ผลงานการแข่งขัน (แกลเลอรีรูป + รายละเอียด) ----
  const modal = $("#achModal"), main = $("#galMain"), thumbs = $("#galThumbs"), info = $("#achInfo");
  let photos = [], idx = 0;
  const mark = (s) => (String(s).includes("รอข้อมูล") ? `<span class="todo-mark">${esc(s)}</span>` : esc(s));

  function show(i) {
    idx = (i + photos.length) % photos.length;
    main.src = photos[idx];
    [...thumbs.children].forEach((t, k) => t.classList.toggle("on", k === idx));
    $("#galPrev").style.display = $("#galNext").style.display = photos.length > 1 ? "" : "none";
  }
  function openModal(list, html) {
    photos = list;
    thumbs.innerHTML = list.map((p) => `<img src="${p}" alt="">`).join("");
    [...thumbs.children].forEach((t, k) => t.addEventListener("click", () => show(k)));
    thumbs.style.display = list.length > 1 ? "" : "none";
    info.innerHTML = html;
    show(0);
    modal.classList.add("open");
    document.body.style.overflow = "hidden";
  }
  function closeModal() { modal.classList.remove("open"); document.body.style.overflow = ""; }

  $$(".ach").forEach((card) => card.addEventListener("click", () => {
    const a = window.ACH[Number(card.dataset.ach)];
    const pics = a.poster ? [...a.photos, a.poster] : a.photos;
    const org = a.organizer_url ? `<a href="${esc(a.organizer_url)}" target="_blank" rel="noopener">${esc(a.organizer)}</a>` : mark(a.organizer);
    openModal(pics.map((p) => window.IMG_BASE + p), `
      <span class="award-badge"><i class="fa-solid fa-medal"></i>${esc(a.award)}</span>
      <h3>${esc(a.title)}</h3>
      <p>${esc(a.desc)}</p>
      <div class="info-list">
        <div><i class="fa-solid fa-list"></i><span><b>ประเภทการแข่งขัน</b>${esc(a.category)}</span></div>
        <div><i class="fa-solid fa-layer-group"></i><span><b>ระดับ</b>${esc(a.level)}</span></div>
        <div><i class="fa-regular fa-calendar"></i><span><b>วันที่</b>${mark(a.date)}</span></div>
        <div><i class="fa-solid fa-location-dot"></i><span><b>สถานที่</b>${mark(a.venue)}</span></div>
        <div><i class="fa-solid fa-building"></i><span><b>ผู้จัด</b>${org}</span></div>
        ${a.prize ? `<div><i class="fa-solid fa-sack-dollar"></i><span><b>เงินรางวัล</b>${esc(a.prize)}</span></div>` : ""}
      </div>
      ${a.poster ? `<a class="btn poster-btn" href="${window.IMG_BASE + esc(a.poster)}" target="_blank" rel="noopener"><i class="fa-regular fa-image"></i> เปิดโปสเตอร์ขนาดเต็ม</a>` : ""}`);
  }));
  $$(".act.clickable").forEach((c) => c.addEventListener("click", () =>
    openModal([c.dataset.photo], `<h3>${esc(c.dataset.title)}</h3><p>${esc(c.dataset.sub)}</p>`)));

  $("#galPrev").addEventListener("click", () => show(idx - 1));
  $("#galNext").addEventListener("click", () => show(idx + 1));
  $("#achClose").addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => { if (e.target === modal) closeModal(); });
  document.addEventListener("keydown", (e) => {
    if (!modal.classList.contains("open")) return;
    if (e.key === "Escape") closeModal();
    if (e.key === "ArrowRight") show(idx + 1);
    if (e.key === "ArrowLeft") show(idx - 1);
  });
});
