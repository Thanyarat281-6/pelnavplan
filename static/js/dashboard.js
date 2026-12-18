// ===== PelNavPlan dashboard – Gantt chart + interactions =====
document.addEventListener("DOMContentLoaded", () => {
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => document.querySelectorAll(s);
  const D = window.PNP;
  const DAY = 86400000;
  const toDate = (iso) => new Date(iso + "T00:00:00");
  const th = (iso, o = { day: "numeric", month: "short", year: "2-digit" }) => toDate(iso).toLocaleDateString("th-TH", o);
  const days = (a, b) => Math.round((toDate(b) - toDate(a)) / DAY) + 1;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ---- วันที่ภาษาไทย ----
  $$(".dd").forEach((el) => (el.textContent = th(el.dataset.d)));
  $$(".dr").forEach((el) => (el.textContent = `${th(el.dataset.start)} – ${th(el.dataset.end)}`));
  $$(".dur").forEach((el) => (el.textContent = `${days(el.dataset.s, el.dataset.e)} วัน`));

  // ---- Ring + bars ----
  const ring = $("#ringFg"), pct = Number(ring.dataset.pct);
  requestAnimationFrame(() => (ring.style.strokeDashoffset = 2 * Math.PI * 52 * (1 - pct / 100)));
  let n = 0;
  const timer = setInterval(() => { n = Math.min(pct, n + 1); $("#ringNum").textContent = n; if (n >= pct) clearInterval(timer); }, 1300 / Math.max(pct, 1));
  setTimeout(() => $$(".fill").forEach((f) => (f.style.width = f.dataset.pct + "%")), 150);

  // ---- Sidebar active ----
  const items = [...$$(".side a.item[href^='#']")];
  const secs = items.map((a) => $(a.getAttribute("href")));
  window.addEventListener("scroll", () => {
    let cur = 0;
    secs.forEach((s, i) => { if (s && s.getBoundingClientRect().top < 200) cur = i; });
    items.forEach((a, i) => a.classList.toggle("active", i === cur));
  }, { passive: true });

  // ================= Gantt chart =================
  // ช่วงเวลา: ถ้าโครงงานสั้นกว่า ~7 เดือน แสดงเป็น "รายสัปดาห์" (W1, W2, ...) ไม่งั้นแสดงรายเดือน
  const s0 = toDate(D.start), e0 = toDate(D.end);
  const weekly = (e0 - s0) / DAY <= 210;
  let cols = [];
  let min, max;
  if (weekly) {
    // สัปดาห์ จ.–อา. (สัปดาห์แรกเริ่มวันเริ่มโครงการ และรวมวันที่เหลือก่อนวันจันทร์ถัดไป)
    min = s0;
    max = new Date(e0.getTime() + DAY);
    let b = new Date(s0);
    b.setDate(b.getDate() + ((8 - b.getDay()) % 7 || 7));          // วันจันทร์ถัดไป
    if ((b - s0) / DAY < 3) b.setDate(b.getDate() + 7);            // ช่วงแรกสั้นเกินไป รวมเข้าสัปดาห์แรก
    const bounds = [new Date(min)];
    for (; b < max; b = new Date(b.getTime() + 7 * DAY)) bounds.push(new Date(b));
    bounds.push(new Date(max));
    for (let i = 0; i < bounds.length - 1; i++) cols.push({ a: bounds[i], b: bounds[i + 1], top: `W${i + 1}`,
      sub: bounds[i].toLocaleDateString("th-TH", { day: "numeric", month: "short" }) });
  } else {
    min = new Date(s0.getFullYear(), s0.getMonth(), 1);
    max = new Date(e0.getFullYear(), e0.getMonth() + 1, 1);
    for (let m = new Date(min); m < max; m = new Date(m.getFullYear(), m.getMonth() + 1, 1))
      cols.push({ a: m, b: new Date(m.getFullYear(), m.getMonth() + 1, 1), top: m.toLocaleDateString("th-TH", { month: "short" }),
        sub: m.toLocaleDateString("th-TH", { year: "2-digit" }).replace(/\D/g, "") });
  }
  const span = max - min;
  const pos = (d) => ((d - min) / span) * 100;

  const names = $("#gNames"), inner = $("#gInner");
  if (weekly) inner.style.minWidth = cols.length * 42 + "px";
  // หัวตาราง + เส้นแบ่งคอลัมน์
  const head = document.createElement("div");
  head.className = "g-head";
  head.style.position = "relative";
  const grid = document.createElement("div");
  grid.className = "g-months";
  const todayD = toDate(D.today);
  cols.forEach((c) => {
    const left = pos(c.a), w = pos(c.b) - left;
    const lab = document.createElement("div");
    lab.className = "m" + (todayD >= c.a && todayD < c.b ? " now" : "");
    lab.style.left = left + "%";
    lab.style.width = w + "%";
    lab.innerHTML = `${c.top}<b>${c.sub}</b>`;
    lab.title = `${c.top}: ${c.a.toLocaleDateString("th-TH")} – ${new Date(c.b - DAY).toLocaleDateString("th-TH")}`;
    head.appendChild(lab);
    const line = document.createElement("div");
    line.style.width = w + "%";
    if (todayD >= c.a && todayD < c.b) line.className = "now";
    grid.appendChild(line);
  });
  inner.appendChild(head);
  inner.appendChild(grid);

  const bars = [], rows = [];
  const addRow = (cls, nameHtml, barEl, i) => {
    const nr = document.createElement("div");
    nr.className = "g-row " + cls;
    nr.innerHTML = nameHtml;
    names.appendChild(nr);
    const tr = document.createElement("div");
    tr.className = "g-row " + cls;
    const track = document.createElement("div");
    track.className = "g-track";
    if (barEl) track.appendChild(barEl);
    tr.appendChild(track);
    inner.appendChild(tr);
    if (i !== undefined) {
      rows[i] = [nr, tr];
      nr.addEventListener("click", () => select(i));
    }
  };
  const color = { done: "#0ea5b7", doing: "#f59e0b", todo: "#b6c2cf" };

  D.groups.forEach((g, gi) => {
    const gt = D.tasks.map((t, i) => ({ ...t, i })).filter((t) => t.group === g);
    const gs = gt.reduce((a, t) => (t.start < a ? t.start : a), gt[0].start);
    const ge = gt.reduce((a, t) => (t.end > a ? t.end : a), gt[0].end);
    const gb = document.createElement("div");
    gb.className = "g-bar group";
    gb.style.left = pos(toDate(gs)) + "%";
    gb.style.width = pos(new Date(toDate(ge).getTime() + DAY)) - pos(toDate(gs)) + "%";
    gb.innerHTML = `<div class="p" style="width:${D.groupPct[gi]}%"></div>`;
    gb.title = `${g}: ${th(gs)} – ${th(ge)} · ${D.groupPct[gi]}%`;
    addRow("grp", `<span class="t">${esc(g)}</span><small style="color:var(--muted);font-family:Sarabun;font-weight:400">${D.groupPct[gi]}%</small>`, gb);

    gt.forEach((t) => {
      const b = document.createElement("div");
      const l = pos(toDate(t.start));
      const w = pos(new Date(toDate(t.end).getTime() + DAY)) - l;
      if (t.start === t.end) {
        // งานวันเดียว (กำหนดส่ง/วันสำคัญ) = หมุดรูปเพชร
        b.className = "g-bar ms " + t.status;
        b.style.left = `min(calc(${l + w / 2}% - 9px), calc(100% - 22px))`;
      } else {
        b.className = "g-bar " + t.status;
        b.style.left = l + "%";
        b.style.width = w + "%";
        b.innerHTML = `<div class="p" style="width:${t.pct}%"></div><span class="lbl">${t.status === "done" ? "✓" : t.pct + "%"}</span>`;
      }
      b.addEventListener("click", () => select(t.i));
      b.addEventListener("mousemove", (e) => tip(e, t));
      b.addEventListener("mouseleave", () => $("#gTip").classList.remove("on"));
      bars[t.i] = b;
      addRow("task", `<i class="dot${t.start === t.end ? " dia" : ""}" style="background:${color[t.status]}"></i><span class="t" title="${esc(t.title)}">${esc(t.title)}</span>`, b, t.i);
    });
  });

  // เส้นวันนี้
  const today = todayD;
  if (today >= min && today <= max) {
    const tl = document.createElement("div");
    tl.className = "g-today";
    tl.style.left = pos(today) + "%";
    tl.innerHTML = `<span>วันนี้ ${th(D.today)}</span>`;
    inner.appendChild(tl);
  }

  // tooltip
  function tip(e, t) {
    const el = $("#gTip");
    el.innerHTML = `<b>${esc(t.title)}</b><br>${th(t.start)} – ${th(t.end)} (${days(t.start, t.end)} วัน)<br>${D.statusTh[t.status]} · ${t.pct}%`;
    el.style.left = Math.min(e.clientX + 14, window.innerWidth - 300) + "px";
    el.style.top = e.clientY + 14 + "px";
    el.classList.add("on");
  }

  // รายละเอียดงานที่เลือก
  function select(i) {
    const t = D.tasks[i];
    bars.forEach((b, k) => b && b.classList.toggle("sel", k === i));
    rows.forEach((r, k) => r && r.forEach((x) => x.classList.toggle("sel", k === i)));
    const left = Math.round((toDate(t.end) - today) / DAY);
    const remain = t.status === "done" ? "เสร็จแล้ว" : left >= 0 ? `เหลือ ${left} วัน` : `เลยกำหนด ${-left} วัน`;
    $("#gDetail").innerHTML = `
      <div><small>${esc(t.group)}</small><b>${esc(t.title)}</b><div class="note">${esc(t.note || "")}</div></div>
      <div><small>ผู้รับผิดชอบ</small><b>${esc(D.owners[t.owner])}</b></div>
      <div><small>${t.start === t.end ? "วันที่" : "เริ่ม – สิ้นสุด"}</small><b>${t.start === t.end ? th(t.start) : th(t.start) + " – " + th(t.end)}</b></div>
      <div><small>ระยะเวลา</small><b>${days(t.start, t.end)} วัน</b><div class="note">${remain}</div></div>
      <div><small>สถานะ</small><span class="pill ${t.status}">${D.statusTh[t.status]}</span>
        <div class="bar" style="margin-top:8px"><div class="fill" style="width:${t.pct}%"></div></div></div>`;
  }
  // เริ่มต้นเลือกงานแรกที่ "กำลังทำ"
  select(Math.max(0, D.tasks.findIndex((t) => t.status === "doing")));

  // คลิกแถวในตาราง → เลื่อนไป Gantt และเลือกงานนั้น
  $$("tbody tr").forEach((tr) => tr.addEventListener("click", () => {
    select(Number(tr.dataset.i));
    $("#gantt").scrollIntoView({ behavior: "smooth" });
  }));

  // ================= ตัวกรองตาราง =================
  let fOwner = "all", fStatus = "all";
  const apply = () => $$("tbody tr").forEach((tr) => {
    const o = tr.dataset.owner;
    const okO = fOwner === "all" || o === fOwner || ((fOwner === "w" || fOwner === "t") && o === "both");
    const okS = fStatus === "all" || tr.dataset.status === fStatus;
    tr.classList.toggle("hide", !(okO && okS));
  });
  $$("#filters .chip").forEach((c) => c.addEventListener("click", () => {
    const key = c.dataset.owner ? "owner" : "status";
    $$(`#filters .chip[data-${key}]`).forEach((x) => x.classList.toggle("active", x === c));
    if (key === "owner") fOwner = c.dataset.owner; else fStatus = c.dataset.status;
    apply();
  }));
});
