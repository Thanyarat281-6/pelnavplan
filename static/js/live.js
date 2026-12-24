// ===== ข้อมูล Gantt แบบ real-time จาก Google Sheet =====
// ใส่ลิงก์ชีตใน web_project.py (PROJECT["sheet_url"]) เว็บจะอ่านชีตใหม่ทุก 30 วินาที โดยไม่ต้อง push
// ถ้าไม่ได้ใส่ลิงก์ หรืออ่านชีตไม่ได้ จะใช้ข้อมูลใน web_project.py แทน
window.PNPLive = (() => {
  const EVERY = 30000;
  const KEYS = {
    group: ["กลุ่ม", "ประเภท", "group"], title: ["งาน", "กิจกรรม", "title", "task"], owner: ["ผู้รับผิดชอบ", "owner"],
    status: ["สถานะ", "status"], start: ["เริ่ม", "start"], end: ["สิ้นสุด", "end"],
    progress: ["ความคืบหน้า", "progress", "%"], note: ["หมายเหตุ", "note"],
  };
  const STATUS = { "เสร็จแล้ว": "done", "เสร็จ": "done", done: "done", "กำลังทำ": "doing", doing: "doing", "เลยกำหนด": "doing",
    "ยังไม่เริ่ม": "todo", "ยังไม่ถึง": "todo", "แผน": "todo", "ต้องยืนยัน": "todo", todo: "todo" };
  const LABELS = ["เลยกำหนด", "ต้องยืนยัน"];   // สถานะที่แสดงคำตามชีต แทน กำลังทำ/ยังไม่เริ่ม
  const GROUPS = { "โปรเจค": "งานโปรเจค", "ประกวด วช.": "งานประกวด วช. (I-New Gen Award 2027)", "กำหนดส่ง": "กำหนดส่ง / วันสำคัญ" };
  const ALIAS = { "ทั้งสอง": "both", "ทั้งสองคน": "both", "ธัยยรัตน์": "t" };
  const label = (st) => (LABELS.includes(st) ? { label: st } : {});
  const ownerMap = (owners) => ({ ...ALIAS, ...Object.fromEntries(Object.entries(owners).flatMap(([k, v]) => [[k, k], [v, k]])) });

  // ลิงก์ชีตปกติ → ลิงก์ CSV หรือ XLSX (ลิงก์อื่นใช้ตามที่ใส่มา)
  function csvUrl(url, format = "csv") {
    const id = /\/spreadsheets\/d\/([\w-]{20,})/.exec(url);
    if (!id) return url;
    const gid = /[#&?]gid=(\d+)/.exec(url);
    return `https://docs.google.com/spreadsheets/d/${id[1]}/export?format=${format}${gid && format === "csv" ? "&gid=" + gid[1] : ""}`;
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

  // รับ 2026-12-31, 31/12/2026, 31/12/2569 หรือ 31 Dec 26
  const MON = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  function isoDate(s) {
    let m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s), y, mo, d;
    if (m) [, y, mo, d] = m;
    else if ((m = /^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})$/.exec(s))) [, d, mo, y] = m;
    else if ((m = /^(\d{1,2})[ -]([a-z]{3})[a-z]*[ -](\d{4}|\d{2})$/i.exec(s))) {
      d = m[1]; mo = MON.indexOf(m[2].toLowerCase()) + 1; y = m[3];
      if (y.length === 2) y = 2000 + Number(y);
    } else return null;
    if (y > 2400) y -= 543;
    const t = new Date(Date.UTC(y, mo - 1, d));
    return t.getUTCMonth() === mo - 1 && t.getUTCDate() === Number(d) ? t.toISOString().slice(0, 10) : null;
  }

  // ชีตแบบตาราง: หนึ่งแถวต่อหนึ่งงาน มีวันเริ่ม/สิ้นสุด   base = งานในเว็บ ใช้เติมผู้รับผิดชอบเมื่อชีตไม่มีคอลัมน์นี้
  function toTasks(text, owners, base = []) {
    const rows = parseCSV(text).map((r) => r.map((c) => c.trim()));
    const col = {};
    const h = rows.findIndex((r) => {
      const head = r.map((c) => c.toLowerCase());
      for (const k in KEYS) col[k] = head.findIndex((c) => KEYS[k].includes(c));
      return col.title >= 0 && col.status >= 0 && col.start >= 0;
    });
    if (h < 0) throw new Error("ไม่พบหัวคอลัมน์ กิจกรรม/งาน สถานะ และ เริ่ม");
    const byName = ownerMap(owners), known = Object.fromEntries(base.map((t) => [t.title, t.owner]));
    const tasks = [], bad = [];
    rows.forEach((r, i) => {
      if (i <= h) return;
      const v = (k) => (col[k] < 0 ? "" : r[col[k]] || "");
      if (!v("title") && !v("status") && !v("start")) return;
      const st = v("status").toLowerCase(), status = STATUS[st], start = isoDate(v("start")), end = v("end") ? isoDate(v("end")) : start;
      if (!v("title") || !status || !start || !end || end < start) { bad.push(i + 1); return; }
      const p = v("progress").replace("%", "");
      const pct = status === "done" ? 100 : status === "todo" ? 0 : p !== "" && !isNaN(p) ? Math.min(100, Math.max(0, Math.round(p))) : 50;
      tasks.push({ group: GROUPS[v("group")] || v("group") || "งานทั่วไป", title: v("title"),
        owner: byName[v("owner")] || known[v("title")] || "team", status, start, end, note: v("note"), pct, ...label(st) });
    });
    if (!tasks.length) throw new Error("ไม่มีงานที่อ่านได้ในชีต");
    return { tasks, bad };
  }

  // ---- อ่านไฟล์ .xlsx (zip) แผ่นแรก: ใช้กับชีตที่บอกช่วงเวลาด้วย "สีของช่อง" ซึ่ง CSV ไม่มีข้อมูลสี ----
  async function unzip(buf) {
    const dv = new DataView(buf), u8 = new Uint8Array(buf), dec = new TextDecoder();
    let e = buf.byteLength - 22;
    while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
    if (e < 0) throw new Error("เปิดชีตไม่ได้ (ต้องแชร์แบบ ทุกคนที่มีลิงก์ ดูได้)");
    const files = {};
    for (let n = dv.getUint16(e + 10, true), p = dv.getUint32(e + 16, true); n--; ) {
      const len = dv.getUint16(p + 28, true), at = dv.getUint32(p + 42, true);
      files[dec.decode(u8.subarray(p + 46, p + 46 + len))] = { method: dv.getUint16(p + 10, true), size: dv.getUint32(p + 20, true), at };
      p += 46 + len + dv.getUint16(p + 30, true) + dv.getUint16(p + 32, true);
    }
    return async (name) => {
      const f = files[name];
      if (!f) return null;
      const from = f.at + 30 + dv.getUint16(f.at + 26, true) + dv.getUint16(f.at + 28, true);
      let body = new Blob([u8.subarray(from, from + f.size)]).stream();
      if (f.method === 8) body = body.pipeThrough(new DecompressionStream("deflate-raw"));
      return new DOMParser().parseFromString(await new Response(body).text(), "application/xml");
    };
  }

  async function readGrid(buf) {
    const open = await unzip(buf), all = (d, t) => [...d.getElementsByTagName(t)];
    const rid = all(await open("xl/workbook.xml"), "sheet")[0].getAttribute("r:id");
    const rel = all(await open("xl/_rels/workbook.xml.rels"), "Relationship").find((r) => r.getAttribute("Id") === rid).getAttribute("Target");
    const [sheet, strings, styles] = await Promise.all([open(rel[0] === "/" ? rel.slice(1) : "xl/" + rel), open("xl/sharedStrings.xml"), open("xl/styles.xml")]);
    const text = strings ? all(strings, "si").map((x) => all(x, "t").map((t) => t.textContent).join("")) : [];
    const fills = all(all(styles, "fills")[0], "fill").map((x) => {
      const c = all(x, "fgColor")[0], p = all(x, "patternFill")[0];
      return !!c && p.getAttribute("patternType") === "solid" && !/(FFFFFF|F3F3F3)$/i.test(c.getAttribute("rgb") || "") && c.getAttribute("theme") !== "0";
    });
    const xf = all(all(styles, "cellXfs")[0], "xf").map((x) => fills[x.getAttribute("fillId")] || false);
    const grid = {};
    all(sheet, "c").forEach((c) => {
      const [, L, r] = /^([A-Z]+)(\d+)$/.exec(c.getAttribute("r"));
      const i = [...L].reduce((a, ch) => a * 26 + ch.charCodeAt(0) - 64, 0) - 1;
      const v = all(c, "v")[0], raw = v ? v.textContent : all(c, "t").map((t) => t.textContent).join("");
      (grid[r] = grid[r] || [])[i] = { v: (c.getAttribute("t") === "s" ? text[raw] : raw).trim(), on: xf[c.getAttribute("s") || 0] };
    });
    return grid;
  }

  // ชีตแบบแผนภาพ: แถวบนเป็น ปี/เดือน/สัปดาห์ที่ 1–4 และระบายสีช่องตามช่วงที่ทำงาน
  const THMON = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."];
  async function planTasks(buf, owners) {
    const grid = await readGrid(buf), nums = Object.keys(grid).map(Number);
    const val = (r, c) => (grid[r] && grid[r][c] ? grid[r][c].v : "");
    const h = nums.find((r) => grid[r].some((c) => c && c.v === "การดำเนินงาน"));
    const wk = nums.find((r) => r > h && grid[r].filter((c) => c && /^[1-4](\.0)?$/.test(c.v)).length > 8);
    if (!h || !wk) throw new Error("ไม่พบหัวตาราง การดำเนินงาน / สัปดาห์ ในชีต");
    const col = (name) => grid[h].findIndex((c) => c && c.v === name);
    const cT = col("การดำเนินงาน"), cS = col("สถานะ"), cO = col("ผู้รับผิดชอบ"), cN = col("ลำดับ");
    const slots = [];
    let y, m;
    for (let c = 0; c < grid[wk].length; c++) {
      const yy = /25\d\d/.exec(val(wk - 2, c)), mm = THMON.indexOf(val(wk - 1, c)), w = parseInt(val(wk, c), 10);
      if (yy) y = yy[0] - 543;
      if (mm >= 0) m = mm;
      if (!w || y === undefined || m === undefined) continue;
      const iso = (d) => new Date(Date.UTC(y, m, d)).toISOString().slice(0, 10);
      slots.push({ c, a: iso(7 * w - 6), b: w === 4 ? new Date(Date.UTC(y, m + 1, 0)).toISOString().slice(0, 10) : iso(7 * w) });
    }
    const byName = ownerMap(owners), tasks = [], bad = [];
    let group = "แผนทั้งโครงงาน", topic = "";
    nums.filter((r) => r > wk).forEach((r) => {
      const title = val(r, cT), st = val(r, cS).toLowerCase(), no = parseInt(val(r, cN), 10);
      const on = slots.filter((x) => grid[r][x.c] && grid[r][x.c].on);
      if (!title || (!st && !on.length)) return;
      if (on.length === slots.length && !no) { group = title; topic = ""; return; }   // แถบหัวข้อภาคเรียน
      if (no) topic = `${no}. ${title}`;
      if (no && !on.length) return;                                                    // หัวข้อใหญ่ที่มีงานย่อยข้างใต้
      const status = STATUS[st];
      if (!status || !on.length) { bad.push(r); return; }
      tasks.push({ group, title, owner: byName[val(r, cO)] || "team", status, start: on[0].a, end: on[on.length - 1].b,
        note: no ? "" : topic, pct: status === "done" ? 100 : status === "doing" ? 50 : 0, ...label(st) });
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
  // opts: plan = ชีตแบบแผนภาพ (อ่านสี), base = งานในเว็บ, active = คืน false เพื่อพักการอ่าน   คืนค่าฟังก์ชันสำหรับอ่านทันที
  function watch(url, owners, onData, onState = () => {}, opts = {}) {
    if (!url) return () => {};
    const active = opts.active || (() => true);
    let last = null, busy = false;
    const pull = async () => {
      if (busy || document.hidden || !active()) return;
      busy = true;
      try {
        let r;
        try { r = await fetch(csvUrl(url, opts.plan ? "xlsx" : "csv"), { cache: "no-store" }); } catch (e) { throw new Error("เชื่อมต่อชีตไม่ได้"); }
        if (!r.ok) throw new Error("เปิดชีตไม่ได้ (ต้องแชร์แบบ ทุกคนที่มีลิงก์ ดูได้)");
        let res;
        if (opts.plan) res = await planTasks(await r.arrayBuffer(), owners);
        else {
          const text = await r.text();
          if (/^\s*</.test(text)) throw new Error("เปิดชีตไม่ได้ (ต้องแชร์แบบ ทุกคนที่มีลิงก์ ดูได้)");
          res = toTasks(text, owners, opts.base);
        }
        const now = JSON.stringify(res.tasks);
        if (now !== last) { last = now; onData(res.tasks); }
        onState({ ok: true, bad: res.bad });
      } catch (e) { onState({ ok: false, error: e.message }); }
      busy = false;
    };
    pull();
    setInterval(pull, EVERY);
    document.addEventListener("visibilitychange", pull);
    return pull;
  }
  return { watch, summarize, today, toTasks, planTasks, csvUrl };
})();
