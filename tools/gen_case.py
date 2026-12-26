#!/usr/bin/env python3
"""يولّد صفحة الحالة العملية (src/case-study.html) من بيانات العمليات،
بما يضمن تطابق دفتر الأستاذ وميزان المراجعة والقوائم المالية مع القيود.

الاستخدام: python3 tools/gen_case.py && python3 tools/build.py
"""
import json
import pathlib
from collections import OrderedDict

ROOT = pathlib.Path(__file__).resolve().parent.parent

# الحسابات بالترتيب ونوع كل حساب
ACCOUNTS = OrderedDict([
    ("الصندوق", "A"), ("الذمم المدينة", "A"), ("المخزون", "A"), ("إيجار مدفوع مقدمًا", "A"),
    ("المعدات", "A"), ("مجمع إهلاك المعدات", "XA"),
    ("الذمم الدائنة", "L"), ("دفعات مقدمة من العملاء", "L"), ("رواتب مستحقة", "L"),
    ("تكاليف تمويل مستحقة", "L"), ("قرض بنكي", "L"),
    ("رأس المال", "E"), ("المسحوبات الشخصية", "D"),
    ("المبيعات", "R"),
    ("تكلفة المبيعات", "X"), ("مصروف الرواتب", "X"), ("مصروف الإيجار", "X"),
    ("مصروف الإهلاك", "X"), ("تكاليف التمويل", "X"),
])
DISTRACTORS = ["البنك", "مصروف المعدات", "إيرادات مقدمة", "أوراق الدفع"]
PICK = list(ACCOUNTS.keys()) + DISTRACTORS

# (التاريخ، الوصف، [(الحساب، مدين، دائن)]، الشرح)
TXNS = [
    ("1/1", "أودع السيد خالد، مالك المؤسسة، مبلغ 200,000 ر.س نقدًا في صندوق المؤسسة رأسَ مال لبدء النشاط.",
     [("الصندوق", 200000, 0), ("رأس المال", 0, 200000)],
     "زادت النقدية (أصل) فتُجعل مدينة، وزاد رأس المال (حقوق ملكية) فيُجعل دائنًا."),
    ("2/1", "حصلت المؤسسة على قرض بنكي بمبلغ 30,000 ر.س نقدًا، يُسدد بعد سنتين بتكلفة تمويل 6% سنويًا.",
     [("الصندوق", 30000, 0), ("قرض بنكي", 0, 30000)],
     "زادت النقدية (مدين) وزاد التزام القرض (دائن)، ويُصنف القرض غير متداول لأن سداده بعد أكثر من اثني عشر شهرًا."),
    ("3/1", "شراء معدات وأجهزة للمعرض بمبلغ 60,000 ر.س نقدًا، عمرها الإنتاجي خمس سنوات دون قيمة متبقية.",
     [("المعدات", 60000, 0), ("الصندوق", 0, 60000)],
     "المعدات أصل ثابت تمتد منفعته لعدة سنوات، فتُثبت أصلًا لا مصروفًا."),
    ("4/1", "شراء بضاعة بمبلغ 80,000 ر.س على الحساب من شركة الخليج (نظام الجرد المستمر).",
     [("المخزون", 80000, 0), ("الذمم الدائنة", 0, 80000)],
     "في نظام الجرد المستمر تُثبت المشتريات في حساب المخزون مباشرة."),
    ("5/1", "سداد إيجار المعرض مقدمًا عن ثلاثة أشهر (يناير وفبراير ومارس) بمبلغ 15,000 ر.س نقدًا.",
     [("إيجار مدفوع مقدمًا", 15000, 0), ("الصندوق", 0, 15000)],
     "يخص الإيجار ثلاثة أشهر، فيُثبت أصلًا (مصروفًا مقدمًا)، ويُحوّل الجزء الخاص بيناير إلى مصروف ضمن قيود التسوية."),
    ("10/1", "بيع بضاعة بمبلغ 90,000 ر.س: 50,000 نقدًا و40,000 على الحساب (القيد الأول: إثبات الإيراد).",
     [("الصندوق", 50000, 0), ("الذمم المدينة", 40000, 0), ("المبيعات", 0, 90000)],
     "قيد مركب: من مذكورين (الصندوق والذمم المدينة) إلى حـ/ المبيعات."),
    ("10/1", "استكمال عملية البيع السابقة: بلغت تكلفة البضاعة المباعة 54,000 ر.س (القيد الثاني: إثبات التكلفة).",
     [("تكلفة المبيعات", 54000, 0), ("المخزون", 0, 54000)],
     "في نظام الجرد المستمر تُثبت كل عملية بيع بقيدين: الإيراد بسعر البيع، والتكلفة بسعر التكلفة."),
    ("18/1", "سداد 50,000 ر.س نقدًا لشركة الخليج من رصيد حسابها.",
     [("الذمم الدائنة", 50000, 0), ("الصندوق", 0, 50000)],
     "نقص الالتزام (مدين) ونقصت النقدية (دائن)."),
    ("22/1", "تحصيل 25,000 ر.س نقدًا من العملاء.",
     [("الصندوق", 25000, 0), ("الذمم المدينة", 0, 25000)],
     "تحوّل أصل إلى أصل آخر دون إثبات إيراد جديد."),
    ("25/1", "تحصيل 6,000 ر.س نقدًا مقدمًا من عميل عن بضاعة تُسلَّم في فبراير.",
     [("الصندوق", 6000, 0), ("دفعات مقدمة من العملاء", 0, 6000)],
     "لم تنتقل السيطرة على البضاعة بعد، فيُثبت المبلغ التزامًا (التزام عقد) وليس إيرادًا."),
    ("28/1", "سحب السيد خالد 5,000 ر.س نقدًا لاستعماله الشخصي.",
     [("المسحوبات الشخصية", 5000, 0), ("الصندوق", 0, 5000)],
     "المسحوبات تُخفض حقوق الملكية، ولا تُعد مصروفًا ولا تظهر في قائمة الربح أو الخسارة."),
    ("31/1", "صرف رواتب يناير بمبلغ 12,000 ر.س نقدًا، علمًا بأن إجمالي رواتب الشهر 15,000 ر.س ويُصرف الباقي في فبراير.",
     [("مصروف الرواتب", 12000, 0), ("الصندوق", 0, 12000)],
     "يُثبت المبلغ المصروف فقط في هذا القيد، ويُثبت الباقي (3,000 ر.س) رواتب مستحقة ضمن قيود التسوية."),
]

DOCS = [
    "سند قبض نقدي + قرار المالك بتخصيص رأس المال",
    "عقد القرض + إشعار البنك + سند قبض",
    "فاتورة شراء ضريبية + سند صرف",
    "فاتورة المورد + أمر الشراء + محضر استلام البضاعة",
    "عقد الإيجار + سند صرف",
    "فاتورة بيع إلكترونية + سند قبض",
    "إذن صرف بضاعة من المستودع",
    "سند صرف + كشف حساب المورد",
    "سند قبض",
    "أمر بيع + سند قبض",
    "سند صرف معتمد من المالك",
    "مسير الرواتب المعتمد + سند صرف",
]
ADJ_DOCS = ["عقد الإيجار + مذكرة تسوية", "جدول إهلاك الأصول الثابتة", "مسير رواتب يناير", "عقد القرض + جدول تكاليف التمويل", "محضر الجرد الفعلي للمخزون"]

NATURE = {"A": "أصل", "XA": "حساب مقابل للأصل", "L": "التزام", "E": "حقوق ملكية", "D": "حقوق ملكية (مسحوبات)", "R": "إيراد", "X": "مصروف"}


def direction(acc, is_debit):
    t = ACCOUNTS[acc]
    up_on_debit = t in ("A", "X", "D")
    return "زيادة" if is_debit == up_on_debit else "نقص"


def analysis_table(items):
    """items: [(رقم، تاريخ، مستند، lines)]"""
    rows = []
    for no, date, doc, lines in items:
        span = len(lines)
        for k, (acc, d, c) in enumerate(lines):
            first = f"<td rowspan='{span}' class='num'>{no}</td><td rowspan='{span}' class='num'>{date}</td><td rowspan='{span}'>{doc}</td>" if k == 0 else ""
            side = "مدين" if d else "دائن"
            rows.append(f"<tr>{first}<td>{acc}</td><td>{NATURE[ACCOUNTS[acc]]}</td><td>{direction(acc, bool(d))}</td><td><b>{side}</b></td><td class='num'>{fmt(d or c)}</td></tr>")
    return ("<div class='table-wrap'><table><thead><tr><th>#</th><th>التاريخ</th><th>المستند المؤيد</th><th>الحساب المتأثر</th><th>طبيعته</th><th>اتجاه التغير</th><th>الطرف</th><th class='num'>المبلغ</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table></div>")


ADJ = [
    ("إيجار يناير", "انقضى شهر من الأشهر الثلاثة التي سُدد إيجارها مقدمًا.",
     [("مصروف الإيجار", 5000, 0), ("إيجار مدفوع مقدمًا", 0, 5000)],
     "15,000 ÷ 3 = 5,000 ر.س إيجار يناير، ويبقى رصيد الإيجار المدفوع مقدمًا 10,000 ر.س."),
    ("إهلاك المعدات", "احسب إهلاك شهر يناير بطريقة القسط الثابت.",
     [("مصروف الإهلاك", 1000, 0), ("مجمع إهلاك المعدات", 0, 1000)],
     "60,000 ÷ 5 سنوات = 12,000 ر.س سنويًا، أي 1,000 ر.س شهريًا."),
    ("رواتب مستحقة", "باقي رواتب يناير الذي يُصرف في فبراير.",
     [("مصروف الرواتب", 3000, 0), ("رواتب مستحقة", 0, 3000)],
     "رواتب يناير 15,000 ر.س، صُرف منها 12,000، فيستحق 3,000 ر.س."),
    ("تكلفة تمويل القرض", "تكلفة تمويل شهر يناير على القرض (6% سنويًا) لم تُسدد بعد.",
     [("تكاليف التمويل", 150, 0), ("تكاليف تمويل مستحقة", 0, 150)],
     "30,000 × 6% ÷ 12 = 150 ر.س."),
    ("عجز المخزون", "أظهر الجرد الفعلي في نهاية الشهر مخزونًا بقيمة 25,000 ر.س، بينما الرصيد الدفتري 26,000 ر.س.",
     [("تكلفة المبيعات", 1000, 0), ("المخزون", 0, 1000)],
     "يُحمَّل العجز (1,000 ر.س) على تكلفة المبيعات، ويُخفض المخزون إلى رصيده الفعلي."),
]


def fmt(n):
    if n < 0:
        return "(" + f"{-n:,.0f}" + ")"
    return f"{n:,.0f}"


def balances(entries):
    bal = OrderedDict((a, [[], []]) for a in ACCOUNTS)  # debits, credits lists of (label, amount)
    for label, lines in entries:
        for acc, d, c in lines:
            if d:
                bal[acc][0].append((label, d))
            if c:
                bal[acc][1].append((label, c))
    return bal


def net(bal, acc):
    return sum(a for _, a in bal[acc][0]) - sum(a for _, a in bal[acc][1])


def tb_table(bal):
    rows, td, tc = [], 0, 0
    for acc in ACCOUNTS:
        n = net(bal, acc)
        if n == 0 and not bal[acc][0] and not bal[acc][1]:
            continue
        d, c = (n, 0) if n > 0 else (0, -n)
        td += d
        tc += c
        rows.append(f"<tr><td>{acc}</td><td class='num'>{fmt(d) if d else ''}</td><td class='num'>{fmt(c) if c else ''}</td></tr>")
    assert td == tc, (td, tc)
    rows.append(f"<tr class='total'><td>الإجمالي</td><td class='num'>{fmt(td)}</td><td class='num'>{fmt(tc)}</td></tr>")
    return ("<div class='table-wrap'><table><thead><tr><th>الحساب</th><th class='num'>مدين</th><th class='num'>دائن</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table></div>"), td


def t_accounts(bal):
    out = ["<div class='taccounts'>"]
    for acc in ACCOUNTS:
        ds, cs = bal[acc]
        if not ds and not cs:
            continue
        n = net(bal, acc)
        side = "رصيد مدين" if n > 0 else ("رصيد دائن" if n < 0 else "رصيد صفر")
        col = lambda items, pre: "".join(f"<div class='row'><span></span><span class='num'>{fmt(a)}</span></div>" for l, a in items)
        out.append(
            f"<div class='taccount'><h5>حـ/ {acc}</h5><div class='t'><div><div class='side'>مدين</div>{col(ds, '')}</div>"
            f"<div><div class='side'>دائن</div>{col(cs, '')}</div></div>"
            f"<div><div class='row bal'><span>{side}</span><span class='num'>{fmt(abs(n))}</span></div></div></div>")
    out.append("</div>")
    return "".join(out)


def journal_ex(ex_id, title, q, lines, explain):
    entry = []
    for acc, d, c in lines:
        e = {"account": acc}
        if d:
            e["debit"] = d
        if c:
            e["credit"] = c
        entry.append(e)
    cfg = {"q": q, "accounts": PICK, "entry": entry, "rows": max(2, len(lines)), "explain": explain}
    return (f'<div class="exercise" data-id="{ex_id}" data-type="journal" data-title="{title}">\n'
            f'  <script type="application/json">{json.dumps(cfg, ensure_ascii=False)}</script>\n</div>')


def numeric_ex(ex_id, title, q, fields, explain):
    cfg = {"q": q, "fields": [{"label": l, "answer": a} for l, a in fields], "explain": explain}
    return (f'<div class="exercise" data-id="{ex_id}" data-type="numeric" data-title="{title}">\n'
            f'  <script type="application/json">{json.dumps(cfg, ensure_ascii=False)}</script>\n</div>')


def main():
    n = 0
    parts = []
    # ===== الخطوة 1: القيود =====
    j_entries = []
    txn_rows = []
    for i, (date, desc, lines, expl) in enumerate(TXNS, 1):
        txn_rows.append(f"<tr><td class='num'>{i}</td><td class='num'>{date}</td><td>{desc}</td><td>{DOCS[i - 1]}</td></tr>")
        j_entries.append((date, lines))
    txn_table = ("<div class='table-wrap'><table><thead><tr><th>#</th><th>التاريخ</th><th>العملية</th><th>المستند المؤيد</th></tr></thead><tbody>"
                 + "".join(txn_rows) + "</tbody></table></div>")
    n += 1
    an_items = [(4, "المخزون"), (4, "الذمم الدائنة"), (6, "الصندوق"), (6, "الذمم المدينة"), (6, "المبيعات"), (8, "الذمم الدائنة"), (8, "الصندوق"), (11, "المسحوبات الشخصية")]
    an_choices = ["زيادة – مدين", "زيادة – دائن", "نقص – مدين", "نقص – دائن"]
    an_cfg_items = []
    for tno, acc in an_items:
        line = [l for l in TXNS[tno - 1][2] if l[0] == acc][0]
        is_d = bool(line[1])
        key = direction(acc, is_d) + " – " + ("مدين" if is_d else "دائن")
        an_cfg_items.append({"label": f"العملية {tno}: حـ/ {acc}", "answer": an_choices.index(key)})
    an_cfg = {"q": "قبل إعداد القيود، حلّل أثر العمليات التالية: حدد اتجاه التغير في كل حساب والطرف الذي يُسجل فيه.", "itemHeader": "العملية والحساب", "choiceHeader": "الأثر والطرف", "choices": an_choices, "items": an_cfg_items, "explain": "يُحدد اتجاه التغير أولًا (زيادة أو نقص)، ثم يُحدد الطرف وفق طبيعة الحساب: الأصول والمصروفات والمسحوبات تزيد في المدين، والالتزامات وحقوق الملكية والإيرادات تزيد في الدائن."}
    analysis_ex = (f'<div class="exercise" data-id="case-{n}" data-type="match" data-title="تحليل العمليات">\n'
                   f'  <script type="application/json">{json.dumps(an_cfg, ensure_ascii=False)}</script>\n</div>')
    an_table = analysis_table([(i, t[0], DOCS[i - 1], t[2]) for i, t in enumerate(TXNS, 1)])
    journal_exs = []
    for i, (date, desc, lines, expl) in enumerate(TXNS, 1):
        n += 1
        journal_exs.append(journal_ex(f"case-{n}", f"العملية {i} · {date}", desc, lines, expl))

    bal1 = balances(j_entries)
    cash1 = net(bal1, "الصندوق")
    n += 1
    ledger_ex = numeric_ex(f"case-{n}", "احسب رصيد الصندوق",
                           "بعد ترحيل جميع القيود إلى حساب الصندوق، احسب رصيده في 31/1 قبل التسويات.",
                           [("رصيد الصندوق", cash1)],
                           "رصيد الصندوق = مجموع المتحصلات (الجانب المدين) − مجموع المدفوعات (الجانب الدائن). ويمكن مراجعة حساب الصندوق في دفتر الأستاذ أدناه.")
    tb1, tb1_total = tb_table(bal1)

    # ===== التسويات =====
    adj_exs = []
    for k, (title, desc, lines, expl) in enumerate(ADJ, 1):
        n += 1
        adj_exs.append(journal_ex(f"case-{n}", f"تسوية {k}: {title}", desc + f" <span class='en' style='font-family:inherit'>(المستند: {ADJ_DOCS[k - 1]})</span>", lines, expl))
    bal2 = balances(j_entries + [("31/1 تسوية", a[2]) for k, a in enumerate(ADJ, 1)])
    tb2, tb2_total = tb_table(bal2)

    g = lambda acc: net(bal2, acc)
    sales = -g("المبيعات")
    cogs = g("تكلفة المبيعات")
    gp = sales - cogs
    sal, rent, dep, intr = g("مصروف الرواتب"), g("مصروف الإيجار"), g("مصروف الإهلاك"), g("تكاليف التمويل")
    opex = sal + rent + dep
    op = gp - opex
    ni = op - intr
    capital_in = -g("رأس المال")
    drawings = g("المسحوبات الشخصية")
    eq_end = capital_in + ni - drawings
    equip, accdep = g("المعدات"), -g("مجمع إهلاك المعدات")
    nca = equip - accdep
    ca_items = [("المخزون", g("المخزون")), ("الذمم المدينة", g("الذمم المدينة")), ("إيجار مدفوع مقدمًا", g("إيجار مدفوع مقدمًا")), ("النقدية", g("الصندوق"))]
    ca = sum(v for _, v in ca_items)
    ta = nca + ca
    loan = -g("قرض بنكي")
    cl_items = [("الذمم الدائنة", -g("الذمم الدائنة")), ("رواتب مستحقة", -g("رواتب مستحقة")), ("تكاليف تمويل مستحقة", -g("تكاليف تمويل مستحقة")),
                ("دفعات مقدمة من العملاء", -g("دفعات مقدمة من العملاء"))]
    cl = sum(v for _, v in cl_items)
    assert ta == eq_end + loan + cl, (ta, eq_end, loan, cl)

    # التدفقات النقدية (غير مباشرة)
    wc = [("الزيادة في الذمم المدينة", -g("الذمم المدينة")), ("الزيادة في المخزون", -g("المخزون")), ("الزيادة في الإيجار المدفوع مقدمًا", -g("إيجار مدفوع مقدمًا")),
          ("الزيادة في الذمم الدائنة", -g("الذمم الدائنة")), ("الزيادة في الرواتب المستحقة", -g("رواتب مستحقة")),
          ("الزيادة في تكاليف التمويل المستحقة", -g("تكاليف تمويل مستحقة")), ("الزيادة في الدفعات المقدمة من العملاء", -g("دفعات مقدمة من العملاء"))]
    cfo = ni + dep + sum(v for _, v in wc)
    cfi = -equip
    cff = capital_in + loan - drawings
    assert cfo + cfi + cff == g("الصندوق"), (cfo, cfi, cff)

    n += 1
    st_ex1 = numeric_ex(f"case-{n}", "قائمة الربح أو الخسارة", "استنادًا إلى ميزان المراجعة بعد التسويات، احسب:",
                        [("مجمل الربح", gp), ("صافي ربح يناير", ni)],
                        f"مجمل الربح = المبيعات {fmt(sales)} − تكلفة المبيعات {fmt(cogs)} = {fmt(gp)}. صافي الربح = {fmt(gp)} − الرواتب {fmt(sal)} − الإيجار {fmt(rent)} − الإهلاك {fmt(dep)} − تكاليف التمويل {fmt(intr)} = {fmt(ni)} ر.س.")
    n += 1
    st_ex2 = numeric_ex(f"case-{n}", "حقوق الملكية والمركز المالي", "احسب:",
                        [("رأس المال في 31/1", eq_end), ("إجمالي الأصول", ta)],
                        f"رأس المال = {fmt(capital_in)} + صافي الربح {fmt(ni)} − المسحوبات {fmt(drawings)} = {fmt(eq_end)}. إجمالي الأصول = المعدات بالصافي {fmt(nca)} + الأصول المتداولة {fmt(ca)} = {fmt(ta)} ر.س.")
    n += 1
    st_ex3 = numeric_ex(f"case-{n}", "التدفقات النقدية", "احسب صافي النقد من الأنشطة التشغيلية لشهر يناير بالطريقة غير المباشرة:",
                        [("صافي النقد من الأنشطة التشغيلية", cfo)],
                        f"صافي الربح {fmt(ni)} + الإهلاك {fmt(dep)} ± التغيرات في رأس المال العامل = {fmt(cfo)} ر.س. وللتحقق بالطريقة المباشرة: المتحصلات من العملاء 81,000 − المدفوعات للموردين 50,000 − الإيجار 15,000 − الرواتب 12,000 = 4,000 ر.س.")

    income = ("<div class='table-wrap'><table><thead><tr><th>قائمة الربح أو الخسارة عن شهر يناير</th><th class='num'>ر.س</th><th class='num'>ر.س</th></tr></thead><tbody>"
              + f"<tr><td>المبيعات</td><td class='num'></td><td class='num'>{fmt(sales)}</td></tr>"
              + f"<tr><td>يُطرح: تكلفة المبيعات</td><td class='num'></td><td class='num'>({fmt(cogs)})</td></tr>"
              + f"<tr class='subtotal'><td>مجمل الربح</td><td class='num'></td><td class='num'>{fmt(gp)}</td></tr>"
              + f"<tr><td class='indent'>مصروف الرواتب</td><td class='num'>({fmt(sal)})</td><td class='num'></td></tr>"
              + f"<tr><td class='indent'>مصروف الإيجار</td><td class='num'>({fmt(rent)})</td><td class='num'></td></tr>"
              + f"<tr><td class='indent'>مصروف الإهلاك</td><td class='num'>({fmt(dep)})</td><td class='num'>({fmt(opex)})</td></tr>"
              + f"<tr class='subtotal'><td>الربح التشغيلي</td><td class='num'></td><td class='num'>{fmt(op)}</td></tr>"
              + f"<tr><td>يُطرح: تكاليف التمويل</td><td class='num'></td><td class='num'>({fmt(intr)})</td></tr>"
              + f"<tr class='total'><td>صافي ربح الفترة</td><td class='num'></td><td class='num'>{fmt(ni)}</td></tr>"
              + "</tbody></table></div>")
    equity = ("<div class='table-wrap'><table><thead><tr><th>قائمة التغيرات في حقوق الملكية عن شهر يناير</th><th class='num'>ر.س</th></tr></thead><tbody>"
              + "<tr><td>رأس المال أول المدة</td><td class='num'>0</td></tr>"
              + f"<tr><td>يُضاف: رأس المال المستثمر</td><td class='num'>{fmt(capital_in)}</td></tr>"
              + f"<tr><td>يُضاف: صافي الربح</td><td class='num'>{fmt(ni)}</td></tr>"
              + f"<tr><td>يُطرح: المسحوبات الشخصية</td><td class='num'>({fmt(drawings)})</td></tr>"
              + f"<tr class='total'><td>رأس المال في 31/1</td><td class='num'>{fmt(eq_end)}</td></tr>"
              + "</tbody></table></div>")
    position = ("<div class='table-wrap'><table><thead><tr><th>قائمة المركز المالي كما في 31/1</th><th class='num'>ر.س</th><th class='num'>ر.س</th></tr></thead><tbody>"
                + "<tr class='subtotal'><td colspan='3'>الأصول غير المتداولة</td></tr>"
                + f"<tr><td class='indent'>المعدات بالتكلفة</td><td class='num'>{fmt(equip)}</td><td class='num'></td></tr>"
                + f"<tr><td class='indent'>يُطرح: مجمع الإهلاك</td><td class='num'>({fmt(accdep)})</td><td class='num'>{fmt(nca)}</td></tr>"
                + "<tr class='subtotal'><td colspan='3'>الأصول المتداولة</td></tr>"
                + "".join(f"<tr><td class='indent'>{l}</td><td class='num'>{fmt(v)}</td><td class='num'>{fmt(ca) if k == len(ca_items) - 1 else ''}</td></tr>" for k, (l, v) in enumerate(ca_items))
                + f"<tr class='total'><td>إجمالي الأصول</td><td class='num'></td><td class='num'>{fmt(ta)}</td></tr>"
                + "<tr class='subtotal'><td colspan='3'>حقوق الملكية</td></tr>"
                + f"<tr><td class='indent'>رأس المال</td><td class='num'></td><td class='num'>{fmt(eq_end)}</td></tr>"
                + "<tr class='subtotal'><td colspan='3'>الالتزامات غير المتداولة</td></tr>"
                + f"<tr><td class='indent'>قرض بنكي طويل الأجل</td><td class='num'></td><td class='num'>{fmt(loan)}</td></tr>"
                + "<tr class='subtotal'><td colspan='3'>الالتزامات المتداولة</td></tr>"
                + "".join(f"<tr><td class='indent'>{l}</td><td class='num'>{fmt(v)}</td><td class='num'>{fmt(cl) if k == len(cl_items) - 1 else ''}</td></tr>" for k, (l, v) in enumerate(cl_items))
                + f"<tr class='total'><td>إجمالي حقوق الملكية والالتزامات</td><td class='num'></td><td class='num'>{fmt(eq_end + loan + cl)}</td></tr>"
                + "</tbody></table></div>")
    cash = ("<div class='table-wrap'><table><thead><tr><th>قائمة التدفقات النقدية عن شهر يناير</th><th class='num'>ر.س</th></tr></thead><tbody>"
            + "<tr class='subtotal'><td colspan='2'>الأنشطة التشغيلية</td></tr>"
            + f"<tr><td class='indent'>صافي ربح الفترة</td><td class='num'>{fmt(ni)}</td></tr>"
            + f"<tr><td class='indent'>يُضاف: الإهلاك</td><td class='num'>{fmt(dep)}</td></tr>"
            + "".join(f"<tr><td class='indent'>{l}</td><td class='num'>{fmt(v)}</td></tr>" for l, v in wc)
            + f"<tr class='subtotal'><td>صافي النقد من الأنشطة التشغيلية</td><td class='num'>{fmt(cfo)}</td></tr>"
            + "<tr class='subtotal'><td colspan='2'>الأنشطة الاستثمارية</td></tr>"
            + f"<tr><td class='indent'>شراء معدات</td><td class='num'>{fmt(cfi)}</td></tr>"
            + f"<tr class='subtotal'><td>صافي النقد المستخدم في الأنشطة الاستثمارية</td><td class='num'>{fmt(cfi)}</td></tr>"
            + "<tr class='subtotal'><td colspan='2'>الأنشطة التمويلية</td></tr>"
            + f"<tr><td class='indent'>رأس المال المستثمر</td><td class='num'>{fmt(capital_in)}</td></tr>"
            + f"<tr><td class='indent'>قرض بنكي</td><td class='num'>{fmt(loan)}</td></tr>"
            + f"<tr><td class='indent'>المسحوبات الشخصية</td><td class='num'>({fmt(drawings)})</td></tr>"
            + f"<tr class='subtotal'><td>صافي النقد من الأنشطة التمويلية</td><td class='num'>{fmt(cff)}</td></tr>"
            + f"<tr><td>صافي الزيادة في النقدية</td><td class='num'>{fmt(cfo + cfi + cff)}</td></tr>"
            + "<tr><td>النقدية في بداية الفترة</td><td class='num'>0</td></tr>"
            + f"<tr class='total'><td>النقدية في نهاية الفترة (مطابقة لقائمة المركز المالي)</td><td class='num'>{fmt(g('الصندوق'))}</td></tr>"
            + "</tbody></table></div>")

    nl = "\n"
    html = f'''<!--meta {{"title": "الحالة العملية الشاملة: مؤسسة النور التجارية | أساسيات المحاسبة", "desc": "حالة عملية شاملة لشهر يناير في منشأة تجارية: قيود اليومية، والترحيل، وميزان المراجعة، وقيود التسوية، والقوائم المالية الأربع، وقيود الإقفال، مع تمارين تفاعلية.", "nav": "case", "lesson": "case"}} -->
<section class="page-hero">
  <div class="container">
    <div class="crumbs"><a href="index.html">الرئيسية</a> / الحالة العملية</div>
    <h1>الحالة العملية الشاملة: مؤسسة النور التجارية</h1>
    <p>تطبيق متكامل لمراحل الدورة المحاسبية على عمليات شهر يناير لمنشأة تجارية حديثة التأسيس، بدءًا من المستندات المؤيدة وتحليل العمليات، مرورًا بالقيود والترحيل والتسويات، وانتهاءً بالقوائم المالية الأربع وقيود الإقفال. ويُستحسن حل كل تمرين قبل الاطلاع على الحل.</p>
  </div>
</section>

<div class="container lesson-layout">
  <aside class="toc" data-progress="page">
    <b>مراحل الحالة</b>
    <ol>
      <li><a href="#story">بيانات المنشأة والعمليات</a></li>
      <li><a href="#step0">المستندات وتحليل العمليات</a></li>
      <li><a href="#step1">التسجيل في دفتر اليومية</a></li>
      <li><a href="#step2">الترحيل إلى دفتر الأستاذ</a></li>
      <li><a href="#step3">ميزان المراجعة</a></li>
      <li><a href="#step4">قيود التسوية</a></li>
      <li><a href="#step5">ميزان المراجعة بعد التسويات</a></li>
      <li><a href="#step6">القوائم المالية</a></li>
      <li><a href="#closing">قيود الإقفال</a></li>
    </ol>
    <div class="progress"><i></i></div><span class="progress-label"></span>
  </aside>

  <article class="content">
    <h2 id="story">بيانات المنشأة والعمليات</h2>
    <p><b>مؤسسة النور التجارية</b> مؤسسة فردية يملكها السيد خالد، وتعمل في تجارة الأدوات المنزلية بالجملة. بدأت نشاطها في 1 يناير، وتتبع نظام الجرد المستمر وأساس الاستحقاق. ولأغراض التبسيط: تتم جميع العمليات نقدًا عبر الصندوق، وتُستبعد ضريبة القيمة المضافة والزكاة من الحالة.</p>
    <p>وفيما يلي عمليات شهر يناير والمستندات المؤيدة لكل منها:</p>
    {txn_table}
    
    <h2 id="step0">المرحلة الأولى: المستندات المؤيدة وتحليل العمليات</h2>
    <p>لا يبدأ العمل المحاسبي بالقيد، وإنما بالعملية المالية ذاتها: تحدث العملية، ويُعد مستندها المؤيد أو يُستلم ويُراجع ويُعتمد، ثم تُحلَّل العملية بتحديد الحسابات المتأثرة وطبيعة كل منها واتجاه التغير فيه والطرف المدين والدائن. ويمكن الرجوع إلى <a href="cycle.html#analysis">خطوات تحليل العملية</a> و<a href="basics.html#double">قواعد المدين والدائن</a>.</p>
{analysis_ex}
    <details>
      <summary class="btn btn-outline btn-small">عرض جدول تحليل جميع العمليات</summary>
      {an_table}
    </details>

    <h2 id="step1">المرحلة الثانية: التسجيل في دفتر اليومية</h2>
    <p>بناءً على التحليل السابق، سجّل قيد كل عملية، علمًا بأن قائمة الحسابات تتضمن حسابات إضافية لا تخص الحالة.</p>
{nl.join(journal_exs)}

    <h2 id="step2">المرحلة الثالثة: الترحيل إلى دفتر الأستاذ</h2>
    <p>بعد ترحيل جميع القيود، احسب رصيد الصندوق قبل الاطلاع على حسابات الأستاذ.</p>
{ledger_ex}
    <details>
      <summary class="btn btn-outline btn-small">عرض حسابات الأستاذ</summary>
      {t_accounts(bal1)}
    </details>

    <h2 id="step3">المرحلة الرابعة: ميزان المراجعة قبل التسويات</h2>
    <p>أرصدة الحسابات كما في 31/1، ويتساوى مجموع الأرصدة المدينة والدائنة عند {fmt(tb1_total)} ر.س.</p>
    {tb1}

    <h2 id="step4">المرحلة الخامسة: قيود التسوية في 31/1</h2>
    <p>قبل إعداد القوائم المالية يلزم التحقق من وجود مصروفات مستحقة لم تُسجل، ومن الجزء المستنفد من الأصول، ومن مطابقة الأرصدة الدفترية للجرد الفعلي. وتتضمن الحالة خمس تسويات:</p>
{nl.join(adj_exs)}

    <h2 id="step5">المرحلة السادسة: ميزان المراجعة بعد التسويات</h2>
    <p>بعد ترحيل قيود التسوية بلغ مجموع كل من الجانبين {fmt(tb2_total)} ر.س، وهو الميزان الذي تُعد منه القوائم المالية.</p>
    {tb2}

    <h2 id="step6">المرحلة السابعة: إعداد القوائم المالية</h2>
    <p>احسب الأرقام الرئيسة أولًا:</p>
{st_ex1}
{st_ex2}
{st_ex3}
    <details>
      <summary class="btn btn-outline btn-small">عرض القوائم المالية الأربع</summary>
      <h3>1. قائمة الربح أو الخسارة</h3>
      {income}
      <h3>2. قائمة التغيرات في حقوق الملكية</h3>
      {equity}
      <h3>3. قائمة المركز المالي</h3>
      {position}
      <p>الأصول {fmt(ta)} = حقوق الملكية {fmt(eq_end)} + الالتزامات {fmt(loan + cl)} ✓</p>
      <h3>4. قائمة التدفقات النقدية</h3>
      {cash}
      <div class="callout warn"><span class="title">ملاحظة تحليلية</span><p>حققت المؤسسة صافي ربح قدره {fmt(ni)} ر.س في يناير، بينما لم يتجاوز صافي النقد من الأنشطة التشغيلية {fmt(cfo)} ر.س، لأن جزءًا كبيرًا من الموارد احتُجز في المخزون والذمم المدينة والإيجار المدفوع مقدمًا. ويوضح ذلك أهمية قائمة التدفقات النقدية في تقييم السيولة.</p></div>
    </details>

    <h2 id="closing">قيود الإقفال</h2>
    <p>تُقفل الحسابات المؤقتة في نهاية السنة المالية لتبدأ السنة التالية بأرصدة صفرية. وبافتراض أن يناير يمثل نهاية الفترة المالية، تكون قيود الإقفال كما يلي:</p>
    <div class="table-wrap"><table>
      <thead><tr><th>البيان</th><th class="num">مدين</th><th class="num">دائن</th></tr></thead>
      <tbody>
        <tr><td>من حـ/ المبيعات</td><td class="num">{fmt(sales)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى حـ/ ملخص الدخل</td><td class="num"></td><td class="num">{fmt(sales)}</td></tr>
        <tr><td>من حـ/ ملخص الدخل</td><td class="num">{fmt(cogs + opex + intr)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى مذكورين: تكلفة المبيعات {fmt(cogs)}، والرواتب {fmt(sal)}، والإيجار {fmt(rent)}، والإهلاك {fmt(dep)}، وتكاليف التمويل {fmt(intr)}</td><td class="num"></td><td class="num">{fmt(cogs + opex + intr)}</td></tr>
        <tr><td>من حـ/ ملخص الدخل</td><td class="num">{fmt(ni)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى حـ/ رأس المال (صافي الربح)</td><td class="num"></td><td class="num">{fmt(ni)}</td></tr>
        <tr><td>من حـ/ رأس المال</td><td class="num">{fmt(drawings)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى حـ/ المسحوبات الشخصية</td><td class="num"></td><td class="num">{fmt(drawings)}</td></tr>
      </tbody>
    </table></div>
    <div class="callout key"><span class="title">الخلاصة</span><p>باستكمال هذه الحالة تكون قد طبقت الدورة المحاسبية كاملة، وهي الإجراءات ذاتها التي تُنفذ في الإقفال الدوري في بيئة العمل، مع اختلاف حجم العمليات واستخدام الأنظمة المحاسبية الإلكترونية.</p></div>

    <nav class="pager">
      <a href="standards.html"><small>الدرس السابق</small>المعايير الدولية للتقرير المالي</a>
      <a class="next" href="glossary.html"><small>مرجع سريع</small>مسرد المصطلحات ←</a>
    </nav>
  </article>
</div>
'''
    (ROOT / "src" / "case-study.html").write_text(html, encoding="utf-8")
    print(f"case-study: {n} exercises; NI={ni} TA={ta} CFO={cfo} TB1={tb1_total} TB2={tb2_total}")


if __name__ == "__main__":
    main()
