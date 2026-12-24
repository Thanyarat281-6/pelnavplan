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
#    4. Workflow     ภาพขั้นตอนการทำงาน เลื่อนซ้าย–ขวา (ไม่มีภาพ = ซ่อน)
#    5. Progress     สรุปความคืบหน้าแบบย่อ + ปุ่มไปหน้า Dashboard
#    6. Video        คลิปนำเสนอผลงาน (YouTube)
#    7. Activities & Achievements  ผลงานแข่งขัน (รูป + รายละเอียด) + กิจกรรม
#  ─ หน้า Dashboard "/dashboard"  ───────────────────────────────
#    แถบเมนูซ้าย │ KPI (% รวม, งานเสร็จ/กำลังทำ/ยังไม่เริ่ม, วันเริ่ม-สิ้นสุด)
#                │ Gantt chart (กดแท่งเพื่อดูรายละเอียดงาน)
#                │ ความคืบหน้ารายส่วน │ รายคน │ สถานะโมเดล
#                │ ตารางงานทั้งหมด (กรองตามคน/สถานะ)
# ===============================================================
from datetime import date
from flask import Flask, render_template, jsonify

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
    "title_th": "ปัญญาประดิษฐ์สำหรับวางแผนและนำทางการผ่าตัดกระดูกเชิงกรานอย่างแม่นยำ",
    "title_en": "AI for Precision Pelvic Bone Surgical Planning and Navigation",
    # โลโก้ต่อท้ายชื่อหน่วยงาน: (ไฟล์ใน static/img/web/, คำอธิบาย)
    "org_logos": [("logo_kku.png", "ตรามหาวิทยาลัยขอนแก่น"), ("logo_stat.png", "ตราสาขาวิชาสถิติและวิทยาการข้อมูล มหาวิทยาลัยขอนแก่น")],
    "partner_logos": [("logo_kkh.png", "ตราโรงพยาบาลขอนแก่น")],
    "org": "สาขาวิชาสถิติและวิทยาการข้อมูล คณะวิทยาศาสตร์ มหาวิทยาลัยขอนแก่น",
    "partner": "โรงพยาบาลขอนแก่น",
    "updated": "24 ธ.ค. 2569",
    # Gantt แบบ real-time: เว็บอ่าน Google Sheet เองทุก 30 วินาที (ชีตต้องแชร์แบบ "ทุกคนที่มีลิงก์ ดูได้")
    # sheet_url      = แผนรายสัปดาห์ (คอลัมน์ กิจกรรม ประเภท เริ่ม สิ้นสุด สถานะ)  ว่างหรืออ่านไม่ได้ = ใช้รายการ tasks ด้านล่าง
    # plan_sheet_url = แผนทั้งโครงงาน (แผ่นแรก ระบายสีช่องสัปดาห์)  ว่าง = ซ่อนปุ่มสลับแผน
    "sheet_url": "https://docs.google.com/spreadsheets/d/1nYHW1eQfoVMRrEQcoasAGvKhFBSClAZ5/edit#gid=2140269933",
    "plan_sheet_url": "https://docs.google.com/spreadsheets/d/1R_p_oaroK7avRbtIOidFjQ0mQaX_MZyxVeP1F4aVDEQ/edit",
    # "today": "2026-12-18",   # ใส่ถ้าต้องการล็อกเส้น "วันนี้" ใน Gantt (ไม่ใส่ = ใช้วันที่จริงของเครื่อง)
    "phase": "โปรเจค 2 + ประกวด I-New Gen Award 2027 (วช.)",
    "members": [
        {"id": "w", "name": "นายวิศรุต แสนบึง", "short": "วิศรุต", "initial": "ว",
         "role": "Data Cleaning · Data Preparation · Web Developer"},
        {"id": "t", "name": "นางสาวธัญยรัตน์ สักการี", "short": "ธัญยรัตน์", "initial": "ธ",
         "role": "Data Cleaning · Data Preparation · Modeling"},
    ],
    "data": [
        {"label": "ผู้ป่วยใน Dataset", "value": "264 ราย", "icon": "fa-solid fa-hospital-user"},
        {"label": "คู่ภาพ X-ray กับ Fluoroscopy", "value": "6,144 คู่", "icon": "fa-solid fa-images"},
        {"label": "ประเภทภาพ", "value": "X-ray + Fluoro", "icon": "fa-solid fa-x-ray"},
    ],
    # owner: "w" = วิศรุต, "t" = ธัญยรัตน์, "both" = ทำด้วยกัน, "team" = ทีม/อาจารย์/หมอ
    # group = ประเภทงาน (ตามไฟล์ PelNavPlan_Gantt_Checklist.xlsx)
    # งานที่ start = end จะแสดงเป็นหมุด (◆) ใน Gantt chart
    "tasks": [
        {"group": "งานโปรเจค", "title": "หมอมาร์กจุดบนภาพ X-ray (CVAT)", "owner": "team", "status": "done",
         "start": "2026-11-12", "end": "2027-01-31", "note": "ตามแผน: ถึงเดือน ม.ค. (สิ้นสุด 31 ม.ค.)"},
        {"group": "งานโปรเจค", "title": "แก้เขียนบทที่ 1–3", "owner": "both", "status": "done",
         "start": "2026-11-09", "end": "2026-11-14", "note": "ตามแผน: 9–15 พ.ย."},
        {"group": "งานโปรเจค", "title": "เทรนข้อมูล วิธีที่ 1", "owner": "both", "status": "done",
         "start": "2026-11-01", "end": "2026-11-14", "note": "ใช้แค่ภาพดิบต้นฉบับ"},
        {"group": "งานโปรเจค", "title": "เทรนข้อมูล วิธีที่ 2", "owner": "both", "status": "doing",
         "start": "2026-11-01", "end": "2026-12-31", "note": "บันทึกผล IoU / corner error / point transfer error"},
        {"group": "งานโปรเจค", "title": "เทรนข้อมูล วิธีที่ 3", "owner": "both", "status": "doing",
         "start": "2026-11-13", "end": "2026-12-31", "note": "บันทึกผล IoU / corner error / point transfer error"},
        {"group": "งานโปรเจค", "title": "หน้าระบบ (UI / demo)", "owner": "w", "status": "done",
         "start": "2026-11-12", "end": "2026-11-22", "note": "ต้องมีภาพหน้าจอทันใช้ในคลิปและโปสเตอร์"},
        {"group": "งานโปรเจค", "title": "บทที่ 4 (ผลการทดลอง) และ บทที่ 5", "owner": "both", "status": "todo",
         "start": "2027-01-01", "end": "2027-02-20", "note": "ตารางผลเปรียบเทียบ 3 วิธี + สรุป อภิปราย ข้อเสนอแนะ"},
        {"group": "งานโปรเจค", "title": "เทรน/ประเมินผลใหม่ด้วยข้อมูลที่มาร์กครบ", "owner": "both", "status": "todo",
         "start": "2027-02-08", "end": "2027-02-14", "note": "หลังหมอมาร์กเสร็จ"},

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
         "start": "2027-02-27", "end": "2027-02-27", "note": "ส่งรายงานฉบับสมบูรณ์ 27 ก.พ."},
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
    "abstract": (
        "ระหว่างการผ่าตัดกระดูกเชิงกราน ศัลยแพทย์อาศัยภาพฟลูออโรสโคปี (fluoroscopy) จากเครื่อง C-arm ซึ่งแสดงได้เพียงบริเวณแคบ "
        "และไม่ได้เชื่อมโยงกับภาพเอกซเรย์ (X-ray) ก่อนผ่าตัดที่ใช้วางแผน ระบบนำทางสามมิติแก้ปัญหานี้ได้แต่มีราคาสูง "
        "โครงงานนี้จึงพัฒนา PelNavPlan ระบบต้นแบบที่ลงทะเบียนภาพสองมิติ (2D/2D image registration) "
        "ระหว่างภาพเอกซเรย์ก่อนผ่าตัดกับภาพถ่ายหน้าจอฟลูออโรสโคปีของผู้ป่วยรายเดียวกัน "
        "แล้วใช้การแปลงที่ได้ย้ายพิกัดจุดใดก็ได้ที่ศัลยแพทย์กำหนดบนภาพเอกซเรย์ "
        "ข้อมูลมาจากผู้ป่วย 264 ราย แบ่งตามผู้ป่วยเป็นชุดพัฒนา 195 ราย (แต่ละคู่มีกรอบที่แพทย์ระบุบริเวณที่ตรงกันบนภาพเอกซเรย์) "
        "และชุดทดสอบ 69 ราย (แต่ละคู่มีจุดอ้างอิงคู่ 4 จุด) งานนี้เปรียบเทียบสามวิธี ได้แก่ "
        "การเทียบแม่แบบ (template matching) ด้วยสหสัมพันธ์ของเกรเดียนต์ (gradient correlation) "
        "การจับคู่จุดเด่น (feature matching) ด้วย MatchAnything-ELoFTR ร่วมกับ RANSAC "
        "และการเรียนรู้เชิงลึก (deep learning) ที่ใช้ RAD-DINO แบบไม่ปรับน้ำหนักร่วมกับส่วนหัว transformer ทำนายกรอบ ตามด้วยขั้นเลือกทิศทางของภาพ "
        "ค่าตั้งของทุกวิธีเลือกด้วยการตรวจสอบไขว้ (cross-validation) แบบ 5 fold บนชุดพัฒนา และล็อกวิธีไว้ก่อนเปิดชุดทดสอบเพียงครั้งเดียว "
        "ตัวชี้วัดหลักคือความคลาดเคลื่อนของจุดเป้าหมายแบบปรับมาตรฐาน (normalized target registration error, nTRE) "
        "รายงานเป็นค่ามัธยฐานต่อผู้ป่วยพร้อมอัตราความสำเร็จที่ nTRE ต่ำกว่าร้อยละ 5 ผลบนชุดทดสอบ "
        "ทั้งนี้ PelNavPlan เป็นงานวิจัยต้นแบบที่ออกแบบเป็นระบบสนับสนุนการตัดสินใจทางคลินิก (clinical decision support system) "
        "ไม่ใช่เครื่องมือทางคลินิก และไม่ได้แทนการตัดสินใจของศัลยแพทย์"
    ),
    "keywords": ["Image Registration", "Pelvic Surgery", "X-ray", "Fluoroscopy",
                 "Deep Learning", "TRE", "Keypoint"],
    # TODO: ใส่ลิงก์จริง (ปล่อย "#" ไว้ = ยังไม่มี)
    "links": [
        {"icon": "fa-brands fa-github", "title": "Source Code", "desc": "โค้ดของโปรเจคบน GitHub", "url": "https://github.com/Thanyarat281-6/pelnavplan"},
    ],
    # doc: รหัสไฟล์ Google Drive (แชร์แบบ "ทุกคนที่มีลิงก์")
    "documents": [
        {"icon": "fa-solid fa-shield-heart", "title": "Ethics Approval", "sub": "ได้รับรองจริยธรรมการวิจัยในมนุษย์",
         "doc": "1BXw1M-prl5sXaMGKOrCXR5PNSsQMAP8d"},
        {"icon": "fa-solid fa-person-chalkboard", "title": "Proposal Defense", "sub": "สอบเค้าโครงโครงงาน (โปรเจค 1)",
         "doc": "1T1wTjp43NnPQK-3CEy9P0sBiStLq1gYu"},
    ],
    # รายการในแถวไอคอน About Project ที่ยังไม่มีหน้าให้เปิด (image: รูปใน static/img/web/)
    "no_link": [
        {"image": "icon_pelnavplan.png", "title": "Web Deployment", "sub": "ติดตั้งเว็บมาร์กจุดบนเครื่องแล็บ เข้าผ่าน VPN มข.", "tag": "กำลังพัฒนา"},
    ],
    # คลิปนำเสนอผลงาน: youtube = รหัสวิดีโอ (ส่วนหลัง youtu.be/)
    "video": {"youtube": "MwRgXxjiHhk", "title": "คลิปนำเสนอผลงาน PelNavPlan"},
    # photo: ไฟล์อยู่ที่ static/img/web/   link: ลิงก์ GitHub/เว็บไซต์ (None = ยังไม่มี)
    # photo_pos: ตำแหน่งครอปรูปในวงกลม (ใส่เฉพาะรูปที่ใบหน้าไม่อยู่ช่วงบน)
    "team": [
        {"role": "Student", "name_en": "Mr. Witsarut Sanbueng", "name": "นายวิศรุต แสนบึง", "photo": "m_witsarut.jpg",
         "link": "https://github.com/1witsarut?tab=repositories", "link_icon": "fa-brands fa-github", "link_text": "GitHub",
         "duty": "Data Cleaning · Data Preparation · Keypoint Web"},
        {"role": "Student", "name_en": "Miss Thanyarat Sakkaree", "name": "นางสาวธัญยรัตน์ สักการี", "photo": "m_thanyarat.jpg", "photo_pos": "center 52%",
         "link": "https://github.com/Thanyarat281-6", "link_icon": "fa-brands fa-github", "link_text": "GitHub",
         "duty": "Data Cleaning · Data Preparation · Modeling"},
        {"role": "Project Advisor", "name_en": "Assoc. Prof. Thanapong Intharah, Ph.D.", "name": "รศ.ดร.ธนพงศ์ อินทระ", "photo": "m_thanapong_face.jpg",
         "link": "https://vi-lab-th.github.io/", "link_icon": "fa-solid fa-globe", "link_text": "VI Lab",
         "duty": "อาจารย์ที่ปรึกษา · สาขาวิชาสถิติและวิทยาการข้อมูล มข."},
        {"role": "Co-Advisor", "name_en": "Adj. Asst. Prof. Wanjak Pongsamakthai, MD", "name": "ผศ.พิเศษ นพ.วันจักร พงษ์สมัครไทย", "photo": "m_wanjak_face.jpg",
         "link": None,
         "duty": "แพทย์ที่ปรึกษาร่วม · โรงพยาบาลขอนแก่น"},
    ],
    # ภาพขั้นตอนการทำงาน (ระบบ / โมเดล / ข้อมูล) วางไฟล์ใน static/img/web/ แล้วเพิ่มตรงนี้ ว่าง = ซ่อนทั้งหัวข้อ เช่น
    #   {"title": "ขั้นตอนการทำงานของระบบ", "image": "workflow_system.jpg"},
    # (ต้นฉบับ Workflow_* ใหญ่เกินไป จึงใช้ไฟล์ workflow_* ที่ย่อขนาดสำหรับเว็บ)
    "workflow": [
        {"title": "Workflow PelNavPlan", "image": "workflow_system.jpg"},
        {"title": "Workflow Web App", "image": "workflow_web.jpg"},
        {"title": "Workflow Marker System", "image": "workflow_marker.jpg"},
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
    # รูปกิจกรรมทีม แสดงใต้การ์ดสมาชิก
    "activities": [
        {"title": "รวมตัวทีมครั้งแรก", "sub": "ประชุมทีมกับอาจารย์ที่ปรึกษาและแพทย์", "photo": "first_meeting.jpg"},
    ],
}


@app.route("/")  # หน้าโชว์โปรเจค
def home():
    return render_template("index.html", p=PROJECT, sc=SHOWCASE,
                           s=project_summary(PROJECT))


@app.route("/dashboard")  # บอร์ดความคืบหน้าแบบละเอียด
def dashboard():
    tasks = [{**t, "pct": task_pct(t)} for t in PROJECT["tasks"]]
    return render_template("dashboard.html", p=PROJECT, tasks=tasks, s=project_summary(PROJECT))


@app.route("/api")  # ข้อมูลทั้งหมดเป็น JSON
def api():
    return jsonify({**PROJECT, "showcase": SHOWCASE, "summary": project_summary(PROJECT)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True, port=5003)
