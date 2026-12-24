# ===============================================================
#  PelNavPlan Web – หน้าโชว์โปรเจค + Dashboard ความคืบหน้า
#  รัน:  pip install flask
#        python web_project.py   แล้วเปิด  http://localhost:5003/
#
#  โครงหน้าเว็บ (Layout)
#  ─ หน้าแรก "/"  ────────────────────────────────────────────────
#    1. Hero         ชื่อโปรเจค PelNavPlan + ชื่อไทย/อังกฤษ + หน่วยงาน
#    2. Team         สมาชิก 4 คน (นักศึกษา 2 + อาจารย์ที่ปรึกษา 2)
#    3. Abstract     บทคัดย่อ + คำสำคัญ
#    4. Progress     สรุปความคืบหน้าแบบย่อ + ปุ่มไปหน้า Dashboard
#    5. Workflow     6 ขั้นตอน กดแต่ละขั้นเพื่อเปิดหน้ารายละเอียด
#    6. Activities & Achievements  ผลงานแข่งขัน (รูป + รายละเอียด) + กิจกรรม
#    7. Video        คลิปนำเสนอผลงาน (YouTube)
#  ─ หน้า Dashboard "/dashboard"  ───────────────────────────────
#    แถบเมนูซ้าย │ KPI (% รวม, งานเสร็จ/กำลังทำ/ยังไม่เริ่ม, วันเริ่ม-สิ้นสุด)
#                │ Gantt chart (กดแท่งเพื่อดูรายละเอียดงาน)
#                │ ความคืบหน้ารายส่วน │ รายคน │ สถานะโมเดล
#                │ ตารางงานทั้งหมด (กรองตามคน/สถานะ)
# ===============================================================
from datetime import date
from flask import Flask, render_template, jsonify, abort

# โฟลเดอร์เทมเพลตของโปรเจคชื่อ "template" (ไม่มี s) จึงต้องบอก Flask
app = Flask(__name__, template_folder="template", static_folder="static")
app.json.ensure_ascii = False  # ให้ /api แสดงภาษาไทยอ่านได้


# ===============================================================
#  ข้อมูลโครงงาน
#  อัปเดตงาน: แก้ status เป็น "done" / "doing" / "todo"
#             แก้ start / end (ปี ค.ศ. รูปแบบ YYYY-MM-DD)
#             progress (0–100) ใส่เฉพาะงานที่กำลังทำ ถ้าไม่ใส่จะนับ 50%
#  แล้วรีเฟรชหน้าเว็บ ตัวเลข % และ Gantt chart จะคำนวณใหม่เอง
# ===============================================================
PROJECT = {
    "name": "PelNavPlan",
    "title_th": "ปัญญาประดิษฐ์สำหรับนำทางและวางแผนการผ่าตัดกระดูกเชิงกรานอย่างแม่นยำ",
    "title_en": "AI for Precision Pelvic Surgical Navigation and Planning System",
    "org": "สาขาวิชาสถิติและวิทยาการข้อมูล คณะวิทยาศาสตร์ มหาวิทยาลัยขอนแก่น",
    "partner": "โรงพยาบาลขอนแก่น",
    "updated": "24 ธ.ค. 2569",
    # "today": "2026-12-18",   # ใส่ถ้าต้องการล็อกเส้น "วันนี้" ใน Gantt (ไม่ใส่ = ใช้วันที่จริงของเครื่อง)
    "phase": "โปรเจค 2 + ประกวด I-New Gen Award 2027 (วช.)",
    "members": [
        {"id": "w", "name": "นายวิศรุต แสนบึง", "short": "วิศรุต", "initial": "ว",
         "role": "Data Cleaning · Data Preparation · Web Developer"},
        {"id": "t", "name": "นางสาวธัญยรัตน์ สักการี", "short": "ธัญยรัตน์", "initial": "ธ",
         "role": "Data Cleaning · Data Preparation · Modeling"},
    ],
    "data": [
        {"label": "เคสสำหรับพัฒนา/เลือกวิธี", "value": 200, "icon": "fa-solid fa-database"},
        {"label": "เคสสำหรับทดสอบ (หมอมาร์กจุด)", "value": 70, "icon": "fa-solid fa-vial-circle-check"},
        {"label": "ประเภทภาพ", "value": "X-ray + Fluoro", "icon": "fa-solid fa-x-ray"},
    ],
    # owner: "w" = วิศรุต, "t" = ธัญยรัตน์, "both" = ทำด้วยกัน, "team" = ทีม/อาจารย์/หมอ
    # group = ประเภทงาน (ตามไฟล์ PelNavPlan_Gantt_Checklist.xlsx)
    # step  = ขั้นใน Workflow ที่งานนี้เกี่ยวข้อง (1–6) ใช้แสดงในหน้ารายละเอียด workflow
    # งานที่ start = end จะแสดงเป็นหมุด (◆) ใน Gantt chart
    "tasks": [
        {"group": "งานโปรเจค", "title": "หมอมาร์กจุดบนภาพ X-ray (CVAT)", "owner": "team", "status": "done",
         "start": "2026-11-12", "end": "2027-01-31", "step": 5, "note": "ตามแผน: ถึงเดือน ม.ค. (สิ้นสุด 31 ม.ค.)"},
        {"group": "งานโปรเจค", "title": "แก้เขียนบทที่ 1–3", "owner": "both", "status": "done",
         "start": "2026-11-09", "end": "2026-11-14", "note": "ตามแผน: 9–15 พ.ย."},
        {"group": "งานโปรเจค", "title": "เทรนข้อมูล วิธีที่ 1", "owner": "both", "status": "done",
         "start": "2026-11-01", "end": "2026-11-14", "step": 4, "note": "ใช้แค่ภาพดิบต้นฉบับ"},
        {"group": "งานโปรเจค", "title": "เทรนข้อมูล วิธีที่ 2", "owner": "both", "status": "doing",
         "start": "2026-11-01", "end": "2026-12-31", "step": 4, "note": "บันทึกผล IoU / corner error / point transfer error"},
        {"group": "งานโปรเจค", "title": "เทรนข้อมูล วิธีที่ 3", "owner": "both", "status": "doing",
         "start": "2026-11-13", "end": "2026-12-31", "step": 4, "note": "บันทึกผล IoU / corner error / point transfer error"},
        {"group": "งานโปรเจค", "title": "หน้าระบบ (UI / demo)", "owner": "w", "status": "done",
         "start": "2026-11-12", "end": "2026-11-22", "step": 4, "note": "ต้องมีภาพหน้าจอทันใช้ในคลิปและโปสเตอร์"},
        {"group": "งานโปรเจค", "title": "บทที่ 4 (ผลการทดลอง) และ บทที่ 5", "owner": "both", "status": "todo",
         "start": "2027-01-01", "end": "2027-02-20", "step": 6, "note": "ตารางผลเปรียบเทียบ 3 วิธี + สรุป อภิปราย ข้อเสนอแนะ"},
        {"group": "งานโปรเจค", "title": "เทรน/ประเมินผลใหม่ด้วยข้อมูลที่มาร์กครบ", "owner": "both", "status": "todo",
         "start": "2027-02-08", "end": "2027-02-14", "step": 6, "note": "หลังหมอมาร์กเสร็จ"},

        {"group": "งานประกวด วช. (I-New Gen Award 2027)", "title": "โปสเตอร์ A0 ตาม template วช.", "owner": "both", "status": "done",
         "start": "2026-11-16", "end": "2026-11-29", "note": "ส่งเป็น PNG (คู่มือระบุ JPG/PNG และ PDF/PNG)"},
        {"group": "งานประกวด วช. (I-New Gen Award 2027)", "title": "PowerPoint 2 หน้า 16:9 → PDF", "owner": "both", "status": "done",
         "start": "2026-11-23", "end": "2026-11-28", "note": "จุดเด่น การใช้ประโยชน์ ต่อยอดเชิงพาณิชย์"},
        {"group": "งานประกวด วช. (I-New Gen Award 2027)", "title": "คลิปวิดีโอแนวนอน ≤3 นาที (MP4 ≤100 MB)", "owner": "both", "status": "done",
         "start": "2026-11-23", "end": "2026-11-29", "note": "ไม่ใส่เพลง เผยแพร่ทาง Facebook"},
        {"group": "งานประกวด วช. (I-New Gen Award 2027)", "title": "เตรียมนิทรรศการ (พิมพ์โปสเตอร์ ซ้อม pitching เอกสารเบิก)", "owner": "both", "status": "todo",
         "start": "2027-01-18", "end": "2027-01-31", "note": "พิมพ์โปสเตอร์ A0 · ซ้อม pitching 3 นาที · เตรียมโน้ตบุ๊ก demo"},
        {"group": "งานประกวด วช. (I-New Gen Award 2027)", "title": "นิทรรศการ + Pitching Stage", "owner": "both", "status": "todo",
         "start": "2027-02-02", "end": "2027-02-05", "note": "09.00–17.30 น. pitching 3 นาที"},

        {"group": "กำหนดส่ง / วันสำคัญ", "title": "ส่งแบบตอบรับ + ไฟล์ทั้งหมด ถึง วช.", "owner": "both", "status": "done",
         "start": "2026-11-30", "end": "2026-11-30", "note": "ภายใน 16.30 น. ชื่อไฟล์ขึ้นต้นด้วยรหัสผลงาน"},
        {"group": "กำหนดส่ง / วันสำคัญ", "title": "ติดตั้งผลงาน ไบเทค บางนา", "owner": "both", "status": "todo",
         "start": "2027-02-01", "end": "2027-02-01", "note": "13.00 น. เป็นต้นไป"},
        {"group": "กำหนดส่ง / วันสำคัญ", "title": "พิธีมอบรางวัล", "owner": "both", "status": "todo",
         "start": "2027-02-06", "end": "2027-02-06", "note": "08.30 น. เป็นต้นไป"},
        {"group": "กำหนดส่ง / วันสำคัญ", "title": "รายงานฉบับสมบูรณ์", "owner": "both", "status": "todo",
         "start": "2027-02-27", "end": "2027-02-27", "step": 6, "note": "ส่งรายงานฉบับสมบูรณ์ 27 ก.พ."},
    ],
    "models": [
        {"code": "วิธีที่ 1", "status": "done", "note": "เทรนเสร็จแล้ว (ใช้ภาพดิบต้นฉบับ)"},
        {"code": "วิธีที่ 2", "status": "doing", "note": "กำลังเทรน ถึง 31 ธ.ค."},
        {"code": "วิธีที่ 3", "status": "doing", "note": "กำลังเทรน ถึง 31 ธ.ค."},
        {"code": "รอบใหม่", "status": "todo", "note": "เทรน/ประเมินผลใหม่เมื่อหมอมาร์กครบ"},
    ],
}

WEIGHT = {"done": 1, "doing": 0.5, "todo": 0}


def task_pct(t):
    """% ของงานหนึ่งชิ้น (งานที่กำลังทำใช้ค่า progress ถ้ามี)"""
    if t["status"] == "doing" and "progress" in t:
        return t["progress"]
    return round(100 * WEIGHT[t["status"]])


def project_summary(p):
    """คำนวณ % ความคืบหน้ารวม รายกลุ่ม รายคน และช่วงเวลาโครงงาน"""
    def pct(tasks):
        return round(sum(task_pct(t) for t in tasks) / len(tasks)) if tasks else 0

    tasks = p["tasks"]
    groups = []
    for g in dict.fromkeys(t["group"] for t in tasks):   # รักษาลำดับกลุ่ม
        gt = [t for t in tasks if t["group"] == g]
        groups.append({"name": g, "pct": pct(gt), "tasks": gt,
                       "start": min(t["start"] for t in gt), "end": max(t["end"] for t in gt)})

    members = []
    for m in p["members"]:
        mine = [t for t in tasks if t["owner"] in (m["id"], "both")]
        members.append({**m, "pct": pct(mine),
                        "done": sum(t["status"] == "done" for t in mine), "total": len(mine)})

    start, end = min(t["start"] for t in tasks), max(t["end"] for t in tasks)
    today = date.fromisoformat(p.get("today") or date.today().isoformat())
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    count = {s: sum(t["status"] == s for t in tasks) for s in ("done", "doing", "todo")}
    return {
        "overall": pct(tasks), "count": count, "groups": groups, "members": members,
        "start": start, "end": end, "today": today.isoformat(),
        "days_total": (d1 - d0).days, "days_left": max(0, (d1 - today).days),
        "time_pct": min(100, max(0, round(100 * (today - d0).days / max(1, (d1 - d0).days)))),
    }


# ---------------------------------------------------------------
#  ข้อมูลสำหรับหน้าโชว์โปรเจค
#  TODO = ข้อมูลที่ต้องเติม/แก้ให้ตรงของจริง
# ---------------------------------------------------------------
SHOWCASE = {
    # TODO: แทนด้วยบทคัดย่อจริงจากเล่ม (Form 9) ได้เลย
    "abstract": (
        "การผ่าตัดกระดูกเชิงกรานต้องอาศัยภาพ Fluoroscopy ระหว่างผ่าตัดเพื่อช่วยนำทาง "
        "แต่การเทียบตำแหน่งกับภาพ X-ray ที่ใช้วางแผนก่อนผ่าตัดทำได้ยาก "
        "โครงงานนี้จึงพัฒนา PelNavPlan ปัญญาประดิษฐ์สำหรับนำทางและวางแผนการผ่าตัดกระดูกเชิงกรานอย่างแม่นยำ "
        "ด้วยการจับคู่ภาพ (Image Registration) ระหว่างภาพ X-ray และภาพ Fluoroscopy "
        "โดยใช้ข้อมูลผู้ป่วยจากโรงพยาบาลขอนแก่นซึ่งผ่านการรับรองจริยธรรมการวิจัยในมนุษย์ "
        "ข้อมูลทุกภาพผ่านการปิดชื่อและ HN ของผู้ป่วยก่อนนำมาใช้ แบ่งเป็น 200 รายสำหรับพัฒนาและเลือกวิธี "
        "และ 70 รายสำหรับทดสอบ ทีมได้เปรียบเทียบวิธี Registration หลายวิธี ทั้งกลุ่มวิธี I และวิธีการเรียนรู้เชิงลึก (D) "
        "และประเมินความแม่นยำด้วยค่า Target Registration Error (TRE) "
        "จากจุดอ้างอิงบนกระดูกเชิงกรานและ acetabulum ที่แพทย์ตรวจยืนยันผ่านเว็บมาร์กจุดที่ทีมพัฒนาขึ้น"
    ),
    "keywords": ["Image Registration", "Pelvic Surgery", "X-ray", "Fluoroscopy",
                 "Deep Learning", "TRE", "Keypoint"],
    # TODO: ใส่ลิงก์จริง (ปล่อย "#" ไว้ = ยังไม่มี)
    "links": [
        {"icon": "fa-solid fa-crosshairs", "title": "Keypoint Marking Web", "desc": "เว็บให้แพทย์มาร์กจุดวัด TRE", "url": "#"},
        {"icon": "fa-brands fa-github", "title": "Source Code", "desc": "โค้ดของโปรเจคบน GitHub", "url": "#"},
        {"icon": "fa-solid fa-chart-line", "title": "Progress Dashboard", "desc": "ดูความคืบหน้าและ Gantt chart", "url": "/dashboard"},
    ],
    # คลิปนำเสนอผลงาน: youtube = รหัสวิดีโอ (ส่วนหลัง youtu.be/)
    "video": {"youtube": "MwRgXxjiHhk", "title": "คลิปนำเสนอผลงาน PelNavPlan"},
    # เอกสารที่แสดงบนหน้าเว็บ: drive = รหัสไฟล์ Google Drive (ต้องแชร์แบบ "ทุกคนที่มีลิงก์")
    "documents": [
        {"icon": "fa-solid fa-shield-heart", "title": "Ethics Approval", "desc": "เอกสารรับรองจริยธรรมการวิจัย KEXP69068",
         "drive": "1BXw1M-prl5sXaMGKOrCXR5PNSsQMAP8d"},
        {"icon": "fa-solid fa-file-lines", "title": "Project 1 Report", "desc": "รายงานโปรเจค 1 (เค้าโครงฉบับแก้ไข 2569)",
         "drive": "1T1wTjp43NnPQK-3CEy9P0sBiStLq1gYu"},
    ],
    # photo: ไฟล์อยู่ที่ static/img/web/   link: ลิงก์ GitHub/เว็บไซต์ (None = ยังไม่มี)
    # photo_pos: ตำแหน่งครอปรูปในวงกลม (ใส่เฉพาะรูปที่ใบหน้าไม่อยู่ช่วงบน)
    "team": [
        {"role": "Student", "name_en": "Mr. Witsarut Sanbueng", "name": "นายวิศรุต แสนบึง", "photo": "m_witsarut.jpg",
         "link": "https://github.com/1witsarut?tab=repositories", "link_icon": "fa-brands fa-github", "link_text": "GitHub",
         "duty": "Data Cleaning · Data Preparation · Keypoint Web"},
        {"role": "Student", "name_en": "Miss Thanyarat Sakkaree", "name": "นางสาวธัญยรัตน์ สักการี", "photo": "m_thanyarat.jpg", "photo_pos": "center 52%",
         "link": "https://github.com/Thanyarat281-6", "link_icon": "fa-brands fa-github", "link_text": "GitHub",
         "duty": "Data Cleaning · Data Preparation · Modeling"},
        {"role": "Project Advisor", "name_en": "Thanapong Intharah, Ph.D.", "name": "รศ.ดร.ธนพงศ์ อินทระ", "photo": "m_thanapong_face.jpg",
         "link": "https://vi-lab-th.github.io/", "link_icon": "fa-solid fa-globe", "link_text": "VI Lab",
         "duty": "อาจารย์ที่ปรึกษา · สาขาวิชาสถิติและวิทยาการข้อมูล มข."},
        {"role": "Co-Advisor", "name_en": "Adj. Asst. Prof. Wanjak Pongsamakthai, MD", "name": "ผศ.พิเศษ นพ.วันจักร พงษ์สมัครไทย", "photo": "m_wanjak_face.jpg",
         "link": None,
         "duty": "แพทย์ที่ปรึกษาร่วม · โรงพยาบาลขอนแก่น"},
    ],
    # workflow 6 ขั้นเดิม + รายละเอียดสำหรับหน้า detail (งานที่เกี่ยวข้องดึงจาก PROJECT["tasks"] ที่มี step ตรงกัน)
    "workflow": [
        {"icon": "fa-solid fa-hospital", "title": "Data Collection", "title_th": "เก็บรวบรวมข้อมูล",
         "desc": "รวบรวมภาพ X-ray และ Fluoroscopy ของผู้ป่วยจากโรงพยาบาลขอนแก่น หลังได้รับรองจริยธรรม", "status": "done",
         "steps": ["ยื่นขอรับรองจริยธรรมการวิจัยในมนุษย์", "ประสานงานกับโรงพยาบาลขอนแก่นเพื่อขอข้อมูลภาพ",
                   "รวบรวมภาพ X-ray ก่อนผ่าตัดและภาพ Fluoroscopy ระหว่างผ่าตัดของผู้ป่วยแต่ละราย"],
         "tools": ["PACS โรงพยาบาล", "DICOM / JPG"], "output": "ชุดภาพ X-ray + Fluoroscopy รายผู้ป่วย"},
        {"icon": "fa-solid fa-user-shield", "title": "Anonymization", "title_th": "ปกปิดข้อมูลผู้ป่วย",
         "desc": "ปิดชื่อและ HN ผู้ป่วยบนภาพทุกเคส ก่อนนำไปใช้ขั้นต่อไป", "status": "done",
         "steps": ["ตรวจหาตำแหน่งชื่อและ HN ที่ติดมากับภาพ", "ปิดทับข้อมูลระบุตัวตนในทุกภาพ",
                   "สุ่มตรวจซ้ำว่าไม่มีข้อมูลหลุด"],
         "tools": ["Python", "OpenCV", "Pillow"], "output": "ภาพที่ไม่มีข้อมูลระบุตัวตนผู้ป่วย"},
        {"icon": "fa-solid fa-draw-polygon", "title": "Annotation & Prep", "title_th": "ทำ Annotation และเตรียมข้อมูล",
         "desc": "Export COCO 1.0 จาก CVAT จัดโฟลเดอร์รายเคส (xray / fluoroscopy) แบ่ง 200 / 70 เคส", "status": "done",
         "steps": ["ทำ annotation บน CVAT", "Export เป็นรูปแบบ COCO 1.0",
                   "จัดโฟลเดอร์รายเคสแยก xray / fluoroscopy", "แบ่งข้อมูล 200 เคสพัฒนา และ 70 เคสทดสอบ"],
         "tools": ["CVAT", "COCO 1.0", "Python"], "output": "Dataset พร้อมใช้ 270 เคส"},
        {"icon": "fa-solid fa-layer-group", "title": "Registration Models", "title_th": "ทดลองโมเดล Registration",
         "desc": "เทรนและเปรียบเทียบ 3 วิธี (วิธีที่ 1 เสร็จแล้ว วิธีที่ 2–3 กำลังทำ) พร้อมหน้าระบบสาธิต", "status": "doing",
         "steps": ["อ่าน instances_default.json และจับคู่ภาพกับ annotation", "แบ่ง train/val/test ตามผู้ป่วย",
                   "เทรน/รันวิธีที่ 1, 2 และ 3", "บันทึกผล IoU / corner error / point transfer error ทั้ง 3 วิธี",
                   "หน้าระบบ: อัปโหลด X-ray + fluoroscopy แล้วคลิกจุดบน X-ray เพื่อแสดงจุดบน fluoroscopy"],
         "tools": ["Python", "PyTorch", "Image Registration"], "output": "ภาพที่จับคู่แล้วจากแต่ละวิธี"},
        {"icon": "fa-solid fa-crosshairs", "title": "Keypoint Marking", "title_th": "มาร์กจุดอ้างอิง",
         "desc": "แพทย์มาร์กจุดบนภาพ X-ray ผ่าน CVAT ให้ครบ 269 ราย (ตามแผนถึง 31 ม.ค. 2570)", "status": "doing",
         "steps": ["พัฒนาเว็บสำหรับมาร์กจุดคู่บน X-ray และ Fluoroscopy", "ติดตั้งบนเครื่องแล็บ เข้าผ่าน VPN มข.",
                   "ทีมมาร์กจุดเบื้องต้นครบทุกเคส", "แพทย์มาร์กจุดบน X-ray ผ่าน CVAT และติดตามจำนวนเคสทุกสัปดาห์",
                   "มาร์กครบ 269 ราย"],
         "tools": ["CVAT", "Flask", "VPN มข."], "output": "จุดอ้างอิงที่แพทย์ยืนยันสำหรับวัด TRE"},
        {"icon": "fa-solid fa-bullseye", "title": "Evaluation (TRE)", "title_th": "ประเมินผลความแม่นยำ",
         "desc": "วัดความแม่นยำแบบ keypoint detection / TRE บนชุดทดสอบ 70 เคส และเปรียบเทียบเชิงสถิติ", "status": "todo",
         "steps": ["เทรน/ประเมินผลใหม่ด้วยข้อมูลที่มาร์กครบ", "คำนวณ TRE ของแต่ละวิธีบนชุดทดสอบ",
                   "เขียนบทที่ 4 (ผลการทดลอง) และบทที่ 5", "ส่งรายงานฉบับสมบูรณ์ 27 ก.พ. 2570"],
         "tools": ["Python", "SciPy / statsmodels"], "output": "ตารางเปรียบเทียบความแม่นยำและข้อสรุป"},
    ],
    # ผลงานการแข่งขัน: รายละเอียดอ่านจากป้ายรางวัลในรูป
    # poster: ไฟล์โปสเตอร์ย่อขนาดสำหรับเว็บ (ต้นฉบับ Info_*.png ใหญ่เกินไป ไม่ขึ้น GitHub)
    # prize: None = ยังไม่มีเงินรางวัล   organizer_url: ลิงก์ผู้จัด (ไม่ใส่ก็ได้)
    "achievements": [
        {"title": "Thailand New Gen Inventors Award 2027",
         "award": "ผ่านเข้าสู่รอบตัดสิน", "prize": None, "level": "รอบตัดสิน",
         "category": "Thailand New Gen Inventors Award 2027 (I-New Gen Award 2027) กลุ่มเรื่องสุขภาพและการแพทย์",
         "date": "2–6 กุมภาพันธ์ 2570", "venue": "ศูนย์นิทรรศการและการประชุมไบเทค บางนา กรุงเทพฯ",
         "organizer": "สำนักงานการวิจัยแห่งชาติ (วช.)",
         "desc": "ผ่านรอบคัดเลือกแล้ว โดยมีมติให้นำผลงาน PelNavPlan เข้าร่วมประกวดในรอบตัดสิน ระหว่างวันที่ 2–6 กุมภาพันธ์ 2570",
         "photos": [], "poster": "poster_inewgen.jpg", "tier": "teal", "cover_pos": "center 9%"},
        {"title": "KU MedAI Innovation Challenge 2026",
         "award": "รางวัลรองชนะเลิศอันดับ 2", "prize": "3,000 บาท", "level": "ระดับปริญญาตรี",
         "category": "การแข่งขันนำเสนอผลงาน", "date": "7 มีนาคม 2569",
         "venue": "คณะวิทยาศาสตร์ มหาวิทยาลัยเกษตรศาสตร์",
         "organizer": "มหาวิทยาลัยเกษตรศาสตร์",
         "desc": "นำเสนอผลงาน PelNavPlan ในเวทีนวัตกรรม AI ทางการแพทย์ระดับปริญญาตรี และได้รับรางวัลรองชนะเลิศอันดับ 2",
         "photos": ["ku_award.jpg", "ku_group.jpg"], "tier": "silver"},
        {"title": "STI Inventions Contest 2026",
         "award": "รางวัลชมเชย", "prize": "5,000 บาท", "level": "ระดับภูมิภาค ภาคตะวันออกเฉียงเหนือ",
         "category": "การประกวดสิ่งประดิษฐ์คิดค้นทางวิทยาศาสตร์ เทคโนโลยีและนวัตกรรม ระดับอาชีวศึกษาและอุดมศึกษา ประจำปี 2569",
         "date": "18 สิงหาคม 2569", "venue": "Central Khonkaen Campus",
         "organizer": "สำนักงานปลัดกระทรวงการอุดมศึกษา วิทยาศาสตร์ วิจัยและนวัตกรรม (สป.อว.) โดย กองส่งเสริมและประสานเพื่อประโยชน์ทางวิทยาศาสตร์ วิจัยและนวัตกรรม (กปว.)",
         "organizer_url": "https://www.ops.go.th/",
         "desc": "นำเสนอต้นแบบ PelNavPlan ต่อคณะกรรมการ พร้อมจัดบูธสาธิตระบบ ได้รับรางวัลชมเชยระดับภาคตะวันออกเฉียงเหนือ",
         "photos": ["sti_award.jpg", "sti_booth.jpg", "sti_pitch.jpg", "sti_team.jpg"], "poster": "poster_sti.jpg", "tier": "bronze"},
        {"title": "The 28th National Software Contest (NSC 2026)",
         "award": "ผ่านการคัดเลือกรอบภาคตะวันออกเฉียงเหนือ",   # TODO: ยืนยันผลรางวัล/ประเภททุน
         "prize": "2,000 บาท", "level": "รอบภาคตะวันออกเฉียงเหนือ",
         "category": "การแข่งขันพัฒนาโปรแกรมคอมพิวเตอร์แห่งประเทศไทย ครั้งที่ 28",
         "date": "5 สิงหาคม 2569", "venue": "อุทยานวิทยาศาสตร์ภูมิภาค ภาคตะวันออกเฉียงเหนือ 1",
         "organizer": "สำนักงานพัฒนาวิทยาศาสตร์และเทคโนโลยีแห่งชาติ (สวทช.)",
         "desc": "ร่วมแข่งขันรอบภาคตะวันออกเฉียงเหนือ พร้อมสาธิตระบบ PelNavPlan บนบูธ",
         "photos": ["nsc_award.jpg", "nsc_booth.jpg"], "poster": "poster_nsc.jpg", "tier": "teal", "cover_pos": "center 70%"},
    ],
    "activities": [
        {"icon": "fa-solid fa-people-group", "title": "รวมตัวทีมครั้งแรก", "sub": "ประชุมทีมกับอาจารย์ที่ปรึกษาและแพทย์", "photo": "first_meeting.jpg"},
        {"icon": "fa-solid fa-shield-heart", "title": "Ethics Approval", "sub": "ได้รับรองจริยธรรมการวิจัยในมนุษย์"},
        {"icon": "fa-solid fa-person-chalkboard", "title": "Proposal Defense", "sub": "สอบเค้าโครงโครงงาน (โปรเจค 1)"},
        {"icon": "fa-solid fa-server", "title": "Web Deployment", "sub": "ติดตั้งเว็บมาร์กจุดบนเครื่องแล็บ เข้าผ่าน VPN มข."},
        {"icon": "fa-solid fa-location-dot", "title": "Keypoints Complete", "sub": "ทีมมาร์กจุดเบื้องต้นครบทุกเคส"},
        {"icon": "fa-solid fa-microchip", "title": "First Models", "sub": "เทรนวิธีที่ 1 สำเร็จ"},
    ],
}


def workflow_with_tasks():
    """แนบงานที่เกี่ยวข้อง (พร้อมวันที่) ให้แต่ละขั้นของ workflow"""
    out = []
    for n, w in enumerate(SHOWCASE["workflow"], 1):
        w = {**w, "n": n}
        tasks = [t for t in PROJECT["tasks"] if t.get("step") == w["n"]]
        out.append({**w, "tasks": tasks,
                    "start": min((t["start"] for t in tasks), default=None),
                    "end": max((t["end"] for t in tasks), default=None)})
    return out


@app.route("/")  # หน้าโชว์โปรเจค
def home():
    return render_template("index.html", p=PROJECT, sc=SHOWCASE,
                           wf=workflow_with_tasks(), s=project_summary(PROJECT))


@app.route("/workflow/<int:n>")  # หน้ารายละเอียดของแต่ละขั้น (1–6)
def workflow_step(n):
    wf = workflow_with_tasks()
    if not 1 <= n <= len(wf):
        abort(404)
    return render_template("workflow.html", p=PROJECT, wf=wf, w=wf[n - 1], n=n)


@app.route("/dashboard")  # บอร์ดความคืบหน้าแบบละเอียด
def dashboard():
    tasks = [{**t, "pct": task_pct(t)} for t in PROJECT["tasks"]]
    return render_template("dashboard.html", p=PROJECT, tasks=tasks, s=project_summary(PROJECT))


@app.route("/api")  # ข้อมูลทั้งหมดเป็น JSON
def api():
    return jsonify({**PROJECT, "showcase": SHOWCASE, "summary": project_summary(PROJECT)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, port=5003)
