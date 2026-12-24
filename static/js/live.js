// ===== ข้อมูล Gantt แบบ real-time จาก Google Sheet =====
// ใส่ลิงก์ชีตใน web_project.py (PROJECT["sheet_url"]) เว็บจะอ่านชีตใหม่ทุก 30 วินาที โดยไม่ต้อง push
// ถ้าไม่ได้ใส่ลิงก์ หรืออ่านชีตไม่ได้ จะใช้ข้อมูลใน web_project.py แทน
window.PNPLive = (() => {
  const EVERY = 30000;
  const KEYS = {
    group: ["กลุ่ม", "group"], title: ["งาน", "title", "task"], owner: ["ผู้รับผิดชอบ", "owner"],
    status: ["สถานะ", "status"], start: ["เริ่ม", "start"], end: ["สิ้นสุด", "end"],
    progress: ["ความคืบหน้า", "progress", "%"], note: ["หมายเหตุ", "note"],
  };
  const STATUS = { "เสร็จแล้ว": "done", "เสร็จ": "done", done: "done", "กำลังทำ": "doing", doing: "doing", "ยังไม่เริ่ม": "todo", todo: "todo" };

  // ลิงก์ชีตปกติ → ลิงก์ CSV (ลิงก์อื่นใช้ตามที่ใส่มา)
  function csvUrl(url) {
    const id = /\/spreadsheets\/d\/([\w-]{20,})/.exec(url);
    if (!id) return url;
    const gid = /[#&?]gid=(\d+)/.exec(url);
    return `https://docs.google.com/spreadsheets/d/${id[1]}/export?format=csv${gid ? "&gid=" + gid[1] : ""}`;
  }

  function parseCSV(text) {
    const rows = [[""]];
    let q = false;
    text = text.replace(/^\uFEFF/, "");
    for (let i = 0; i < text.length; i++) {
      const c = text[i], row = rows[rows.length - 1];
      if (q) {
        if (c === '"' && text[i + 1] === '"') { row[row.length - 1] += '"'; i++; }
        else if (c === '"') q = false;
        else row[row.length - 1] += c;
      } else if (c === '"') q = true;
      else if (c === ",") row.push("");
      else if (c === "\n") rows.push([""]);
      else if (c !== "\r") row[row.length - 1] += c;
    }
    return rows;
  }

  // รับ 2026-12-31 หรือ 31/12/2026 หรือ 31/12/2569
  function isoDate(s) {
    let m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s), y, mo, d;
    if (m) [, y, mo, d] = m;
    else if ((m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(s))) [, d, mo, y] = m;
    else return null;
    if (y > 2400) y -= 543;
    const t = new Date(Date.UTC(y, mo - 1, d));
    return t.getUTCMonth() === mo - 1 && t.getUTCDate() === Number(d) ? t.toISOString().slice(0, 10) : null;
  }

  function toTasks(text, owners) {
    const rows = parseCSV(text).map((r) => r.map((c) => c.trim()));
    const head = rows.shift().map((h) => h.toLowerCase());
    const col = {};
    for (const k in KEYS) col[k] = head.findIndex((h) => KEYS[k].includes(h));
    for (const k of ["title", "status", "start"]) if (col[k] < 0) throw new Error("ไม่พบคอลัมน์ " + KEYS[k][0]);
    const byName = Object.fromEntries(Object.entries(owners).flatMap(([k, v]) => [[k, k], [v, k]]));
    const tasks = [], bad = [];
    rows.forEach((r, i) => {
      const v = (k) => (col[k] < 0 ? "" : r[col[k]] || "");
      if (!r.some(Boolean)) return;
      const status = STATUS[v("status").toLowerCase()], start = isoDate(v("start")), end = v("end") ? isoDate(v("end")) : start;
      if (!v("title") || !status || !start || !end || end < start) { bad.push(i + 2); return; }
      const p = v("progress").replace("%", "");
      const pct = status === "done" ? 100 : status === "todo" ? 0 : p !== "" && !isNaN(p) ? Math.min(100, Math.max(0, Math.round(p))) : 50;
      tasks.push({ group: v("group") || "งานทั่วไป", title: v("title"), owner: byName[v("owner")] || "team", status, start, end, note: v("note"), pct });
    });
    if (!tasks.length) throw new Error("ไม่มีงานที่อ่านได้ในชีต");
    return { tasks, bad };
  }

  // วันนี้ตามเวลาไทย
  const today = () => new Date(Date.now() + 7 * 3600000).toISOString().slice(0, 10);

  // คำนวณแบบเดียวกับ project_summary() ใน web_project.py
  function summarize(tasks, now) {
    const pct = (l) => (l.length ? Math.round(l.reduce((a, t) => a + t.pct, 0) / l.length) : 0);
    const min = (l) => l.reduce((a, t) => (t.start < a ? t.start : a), l[0].start);
    const max = (l) => l.reduce((a, t) => (t.end > a ? t.end : a), l[0].end);
    const day = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 86400000);
    const start = min(tasks), end = max(tasks);
    return {
      overall: pct(tasks), start, end,
      count: Object.fromEntries(["done", "doing", "todo"].map((s) => [s, tasks.filter((t) => t.status === s).length])),
      groups: [...new Set(tasks.map((t) => t.group))].map((name) => {
        const l = tasks.filter((t) => t.group === name);
        return { name, pct: pct(l), start: min(l), end: max(l) };
      }),
      member: (id) => {
        const l = tasks.filter((t) => t.owner === id || t.owner === "both");
        return { pct: pct(l), done: l.filter((t) => t.status === "done").length, total: l.length };
      },
      daysLeft: Math.max(0, day(now, end)),
      timePct: Math.min(100, Math.max(0, Math.round((100 * day(start, now)) / Math.max(1, day(start, end))))),
    };
  }

  // อ่านชีตซ้ำเรื่อย ๆ และเรียก onData เฉพาะเมื่อข้อมูลเปลี่ยน
  function watch(url, owners, onData, onState = () => {}) {
    if (!url) return;
    let last = null, busy = false;
    const pull = async () => {
      if (busy || document.hidden) return;
      busy = true;
      try {
        const r = await fetch(csvUrl(url), { cache: "no-store" });
        const text = await r.text();
        if (!r.ok || /^\s*</.test(text)) throw new Error("เปิดชีตไม่ได้ (ต้องแชร์แบบ ทุกคนที่มีลิงก์ ดูได้)");
        const { tasks, bad } = toTasks(text, owners);
        if (text !== last) { last = text; onData(tasks); }
        onState({ ok: true, bad });
      } catch (e) { onState({ ok: false, error: e.message }); }
      busy = false;
    };
    pull();
    setInterval(pull, EVERY);
    document.addEventListener("visibilitychange", pull);
  }
  return { watch, summarize, today, toTasks, csvUrl };
})();
