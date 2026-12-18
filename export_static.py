# ===============================================================
#  สร้างเว็บแบบ "เปิดได้ทันที" (ไม่ต้องรัน Flask) ไว้ในโฟลเดอร์ static_site/
#  รัน:  python export_static.py   แล้วดับเบิลคลิก static_site/index.html
#  (ต้องติดตั้ง flask ก่อน: pip install flask)
# ===============================================================
import sys, os, re, shutil
src = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(src, "static_site")
if os.path.isdir(out):
    shutil.rmtree(out)
sys.path.insert(0, src); os.chdir(src)
import web_project as w
c = w.app.test_client()
pages = {"/": "index.html", "/dashboard": "dashboard.html"}
for n in range(1, len(w.SHOWCASE["workflow"]) + 1):
    pages[f"/workflow/{n}"] = f"workflow-{n}.html"
os.makedirs(out, exist_ok=True)
def fix(h):
    h = h.replace('"/static/', '"static/')
    h = re.sub(r'(href=")/workflow/(\d+)"', r'\1workflow-\2.html"', h)
    h = h.replace('href="/dashboard"', 'href="dashboard.html"')
    h = h.replace('href="/api"', 'href="data.json"')
    h = re.sub(r'href="/(#[^"]*)?"', lambda m: f'href="index.html{m.group(1) or ""}"', h)
    return h
for url, fn in pages.items():
    r = c.get(url); assert r.status_code == 200, url
    open(os.path.join(out, fn), "w", encoding="utf-8").write(fix(r.get_data(as_text=True)))
open(os.path.join(out, "data.json"), "w", encoding="utf-8").write(c.get("/api").get_data(as_text=True))
for d in ["css", "js", "img/web"]:
    shutil.copytree(os.path.join(src, "static", d), os.path.join(out, "static", d))
open(os.path.join(out, "README.txt"), "w", encoding="utf-8").write(
 "PelNavPlan - เว็บแบบเปิดได้ทันที\n\nดับเบิลคลิก index.html เพื่อเปิดหน้าโปรเจค หรือ dashboard.html เพื่อเปิด Dashboard\n"
 "ส่งทั้งโฟลเดอร์นี้ให้คนอื่นได้เลย (ต้องมีโฟลเดอร์ static อยู่ด้วย)\n\n"
 "ไฟล์ในโฟลเดอร์นี้สร้างจาก web_project.py ถ้าแก้ข้อมูลแล้ว ให้สร้างใหม่ด้วยคำสั่ง\n  python export_static.py\n")
print("สร้างเสร็จแล้วที่", out)
