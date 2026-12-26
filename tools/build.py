#!/usr/bin/env python3
"""يبني صفحات الموقع من ملفات src/ بإضافة الهيدر والفوتر الموحّدين.

الاستخدام:  python3 tools/build.py
كل ملف في src/ يبدأ بسطر:  <!--meta {"title": "...", "desc": "...", "nav": "basics", "lesson": "basics"} -->
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

LESSONS = [
    ("concepts", "concepts.html", "1. الإطار المفاهيمي وأسس القياس"),
    ("entities", "entities.html", "2. أشكال المنشآت"),
    ("basics", "basics.html", "3. المعادلة المحاسبية والقيد المزدوج"),
    ("cycle", "cycle.html", "4. الدورة المحاسبية"),
    ("cash", "cash.html", "5. النقدية والعُهد والسُّلف"),
    ("adjustments", "adjustments.html", "6. قيود التسوية"),
    ("statements", "statements.html", "7. القوائم المالية"),
    ("standards", "standards.html", "8. المعايير الدولية"),
]
NAV_AFTER = [
    ("case", "case-study.html", "الحالة العملية"),
    ("glossary", "glossary.html", "المصطلحات"),
]

TEMPLATE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#0b1f33">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%2314958a'/><text x='50' y='68' font-size='56' text-anchor='middle' fill='white' font-family='Arial' font-weight='700'>%E2%96%B3</text></svg>">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/css/style.css">
</head>
<body data-lesson="{lesson}">
<a href="#main" class="skip" style="position:absolute;inset-inline-start:-9999px">الانتقال إلى المحتوى</a>
<header class="site-header">
  <div class="container">
    <a class="brand" href="index.html"><span class="brand-mark">∆</span><span>أساسيات المحاسبة<small>مرجع المحاسب المبتدئ</small></span></a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-label="القائمة">☰ القائمة</button>
    <nav class="nav" aria-label="القائمة الرئيسية">
{nav}
    </nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="container">
    <div>© {year} أساسيات المحاسبة · محتوى تعليمي مجاني للمحاسبين حديثي التخرج.</div>
    <div>الأمثلة لأغراض تعليمية، ويُرجع في التطبيق إلى المعايير الدولية للتقرير المالي المعتمدة والسياسات المحاسبية للمنشأة.</div>
  </div>
</footer>
<script src="assets/js/totals.js"></script>
<script src="assets/js/main.js"></script>
</body>
</html>
"""


def build():
    count = 0
    totals = {}
    for src in sorted(SRC.glob("*.html")):
        text = src.read_text(encoding="utf-8")
        m = re.match(r"<!--meta\s+(\{.*?\})\s*-->\s*", text, re.S)
        if not m:
            raise SystemExit(f"{src.name}: missing meta header")
        meta = json.loads(m.group(1))
        body = text[m.end():]
        lesson = meta.get("lesson", "")
        if lesson:
            totals[lesson] = len(re.findall(r'class="exercise"[^>]*data-id="', body))
        cur = meta.get("nav")
        act = lambda key: ' class="active"' if key == cur else ""
        in_lessons = any(k == cur for k, _, _ in LESSONS)
        items = ['      <a href="index.html"%s>الرئيسية</a>' % act("index")]
        items.append('      <div class="dropdown%s"><button type="button" class="dd-btn" aria-expanded="false">الدروس ▾</button><div class="dd-menu">' % (" active" if in_lessons else ""))
        items += ['        <a href="%s"%s>%s</a>' % (h, act(k), l) for k, h, l in LESSONS]
        items.append("      </div></div>")
        items += ['      <a href="%s"%s>%s</a>' % (h, act(k), l) for k, h, l in NAV_AFTER]
        nav = "\n".join(items)
        html = TEMPLATE.format(
            title=meta["title"], desc=meta["desc"], lesson=lesson, nav=nav, body=body.strip(), year=2026
        )
        (ROOT / src.name).write_text(html, encoding="utf-8")
        count += 1
    # اكتب عدد التمارين لكل درس عشان الصفحة الرئيسية تعرض التقدم
    (ROOT / "assets/js/totals.js").write_text(
        "window.LESSON_TOTALS = " + json.dumps(totals) + ";\n", encoding="utf-8"
    )
    print(f"built {count} pages; exercises per lesson: {totals}")


if __name__ == "__main__":
    build()
