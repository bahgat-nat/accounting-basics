#!/usr/bin/env python3
"""يولّد صفحة الحالة العملية (src/case-study.html) من بيانات العمليات،
عشان الأستاذ وميزان المراجعة والقوائم يفضلوا متطابقين مع القيود دايمًا.

الاستخدام: python3 tools/gen_case.py && python3 tools/build.py
"""
import json
import pathlib
from collections import OrderedDict

ROOT = pathlib.Path(__file__).resolve().parent.parent

# الحسابات بالترتيب ونوع كل حساب
ACCOUNTS = OrderedDict([
    ("النقدية", "A"), ("العملاء", "A"), ("المخزون", "A"), ("إيجار مقدم", "A"),
    ("المعدات", "A"), ("مجمع إهلاك المعدات", "XA"),
    ("الموردين", "L"), ("دفعات مقدمة من العملاء", "L"), ("مرتبات مستحقة", "L"),
    ("فوائد مستحقة", "L"), ("قرض بنكي", "L"),
    ("رأس المال", "E"), ("مسحوبات شخصية", "D"),
    ("المبيعات", "R"),
    ("تكلفة المبيعات", "X"), ("مصروف المرتبات", "X"), ("مصروف الإيجار", "X"),
    ("مصروف الإهلاك", "X"), ("مصروف الفوائد", "X"),
])
DISTRACTORS = ["البنك", "مصروف الأثاث", "إيراد مقدم", "أوراق دفع"]
PICK = list(ACCOUNTS.keys()) + DISTRACTORS

# (التاريخ، الوصف، [(الحساب، مدين، دائن)], شرح)
TXNS = [
    ("1/1", "أ. محمود صاحب الشركة أودع 200,000 ج نقدًا كرأس مال لبدء النشاط.",
     [("النقدية", 200000, 0), ("رأس المال", 0, 200000)],
     "النقدية (أصل) زادت فهي مدينة، ورأس المال (حقوق ملكية) زاد فهو دائن."),
    ("2/1", "حصلت الشركة على قرض بنكي 30,000 ج نقدًا، يُسدد بعد سنتين بفائدة 12% سنويًا.",
     [("النقدية", 30000, 0), ("قرض بنكي", 0, 30000)],
     "النقدية زادت (مدين) والتزام القرض زاد (دائن). القرض طويل الأجل لأنه يُسدد بعد أكتر من سنة."),
    ("3/1", "شراء معدات وأجهزة للمحل بـ 60,000 ج نقدًا (عمرها الإنتاجي 5 سنين بدون خردة).",
     [("المعدات", 60000, 0), ("النقدية", 0, 60000)],
     "المعدات أصل ثابت هيتستخدم سنين، فبتتسجل أصل مش مصروف."),
    ("4/1", "شراء بضاعة بـ 80,000 ج على الحساب من شركة الدلتا (جرد مستمر).",
     [("المخزون", 80000, 0), ("الموردين", 0, 80000)],
     "في الجرد المستمر الشراء بيتسجل في المخزون مباشرة."),
    ("5/1", "دفع إيجار المحل مقدمًا عن 3 شهور (يناير وفبراير ومارس) بمبلغ 15,000 ج نقدًا.",
     [("إيجار مقدم", 15000, 0), ("النقدية", 0, 15000)],
     "الإيجار يخص 3 شهور، فبيتسجل أصل (مصروف مقدم) ونحوّل الجزء الخاص بيناير لمصروف في التسويات."),
    ("10/1", "بيع بضاعة بـ 90,000 ج: 50,000 نقدًا و 40,000 على الحساب. (القيد الأول: قيد الإيراد)",
     [("النقدية", 50000, 0), ("العملاء", 40000, 0), ("المبيعات", 0, 90000)],
     "قيد مركّب: من مذكورين النقدية والعملاء، إلى حـ/ المبيعات."),
    ("10/1", "تكملة نفس عملية البيع: تكلفة البضاعة المباعة كانت 54,000 ج. (القيد التاني: قيد التكلفة)",
     [("تكلفة المبيعات", 54000, 0), ("المخزون", 0, 54000)],
     "في الجرد المستمر كل بيعة ليها قيدين: الإيراد بسعر البيع، والتكلفة بسعر الشراء."),
    ("18/1", "سداد 50,000 ج نقدًا لشركة الدلتا من حسابها.",
     [("الموردين", 50000, 0), ("النقدية", 0, 50000)],
     "الالتزام قلّ (مدين) والنقدية قلّت (دائن)."),
    ("22/1", "تحصيل 25,000 ج نقدًا من العملاء.",
     [("النقدية", 25000, 0), ("العملاء", 0, 25000)],
     "تحويل أصل لأصل. مفيش إيراد جديد."),
    ("25/1", "استلام 6,000 ج نقدًا مقدمًا من عميل عن بضاعة هتتسلّم في فبراير.",
     [("النقدية", 6000, 0), ("دفعات مقدمة من العملاء", 0, 6000)],
     "البضاعة لسه متسلمتش، فالمبلغ التزام على الشركة مش إيراد."),
    ("28/1", "أ. محمود سحب 5,000 ج نقدًا لاستخدامه الشخصي.",
     [("مسحوبات شخصية", 5000, 0), ("النقدية", 0, 5000)],
     "المسحوبات بتقلل حقوق الملكية، بس مش مصروف ومش بتظهر في قائمة الدخل."),
    ("31/1", "صرف مرتبات يناير 12,000 ج نقدًا (إجمالي مرتبات الشهر 15,000 ج والباقي يُصرف في فبراير).",
     [("مصروف المرتبات", 12000, 0), ("النقدية", 0, 12000)],
     "سجّلنا اللي اتدفع بس. الـ 3,000 الباقيين هنسجلهم في التسويات كمرتبات مستحقة."),
]

ADJ = [
    ("إيجار يناير", "عدّى شهر من الـ 3 شهور اللي اتدفع إيجارهم مقدمًا.",
     [("مصروف الإيجار", 5000, 0), ("إيجار مقدم", 0, 5000)],
     "15,000 ÷ 3 = 5,000 ج إيجار يناير. يفضل في إيجار مقدم 10,000 ج."),
    ("إهلاك المعدات", "احسب إهلاك شهر يناير بطريقة القسط الثابت.",
     [("مصروف الإهلاك", 1000, 0), ("مجمع إهلاك المعدات", 0, 1000)],
     "60,000 ÷ 5 سنين = 12,000 في السنة = 1,000 ج في الشهر."),
    ("مرتبات مستحقة", "باقي مرتبات يناير اللي هتتصرف في فبراير.",
     [("مصروف المرتبات", 3000, 0), ("مرتبات مستحقة", 0, 3000)],
     "مرتبات يناير 15,000 اتدفع منهم 12,000، يبقى 3,000 مستحقة."),
    ("فوائد القرض", "فوائد شهر يناير على القرض (12% سنويًا) لسه متدفعتش.",
     [("مصروف الفوائد", 300, 0), ("فوائد مستحقة", 0, 300)],
     "30,000 × 12% ÷ 12 = 300 ج."),
    ("عجز المخزون", "الجرد الفعلي آخر الشهر طلّع المخزون 25,000 ج، والرصيد الدفتري 26,000 ج.",
     [("تكلفة المبيعات", 1000, 0), ("المخزون", 0, 1000)],
     "العجز 1,000 ج بيتحمّل على تكلفة المبيعات ويقلل المخزون للرصيد الفعلي."),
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
        col = lambda items: "".join(f"<div class='row'><span>{l}</span><span class='num'>{fmt(a)}</span></div>" for l, a in items)
        out.append(
            f"<div class='taccount'><h5>حـ/ {acc}</h5><div class='t'><div><div class='side'>مدين</div>{col(ds)}</div>"
            f"<div><div class='side'>دائن</div>{col(cs)}</div></div>"
            f"<div style='padding:0 10px 8px'><div class='row bal'><span>{side}</span><span class='num'>{fmt(abs(n))}</span></div></div></div>")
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
        txn_rows.append(f"<tr><td class='num'>{i}</td><td class='num'>{date}</td><td>{desc}</td></tr>")
        j_entries.append((f"قيد {i}", lines))
    txn_table = ("<div class='table-wrap'><table><thead><tr><th>#</th><th>التاريخ</th><th>العملية</th></tr></thead><tbody>"
                 + "".join(txn_rows) + "</tbody></table></div>")
    journal_exs = []
    for i, (date, desc, lines, expl) in enumerate(TXNS, 1):
        n += 1
        journal_exs.append(journal_ex(f"case-{n}", f"العملية {i} · {date}", desc, lines, expl))

    bal1 = balances(j_entries)
    cash1 = net(bal1, "النقدية")
    n += 1
    ledger_ex = numeric_ex(f"case-{n}", "احسب رصيد النقدية",
                           "بعد ترحيل كل القيود لحساب النقدية، كام رصيده في 31/1 قبل التسويات؟",
                           [("رصيد النقدية", cash1)],
                           "اجمع كل المتحصلات (المدين) واطرح منها كل المدفوعات (الدائن). شوف حساب النقدية في الأستاذ تحت.")
    tb1, tb1_total = tb_table(bal1)

    # ===== التسويات =====
    adj_exs = []
    for k, (title, desc, lines, expl) in enumerate(ADJ, 1):
        n += 1
        adj_exs.append(journal_ex(f"case-{n}", f"تسوية {k}: {title}", desc, lines, expl))
    bal2 = balances(j_entries + [(f"تسوية {k}", a[2]) for k, a in enumerate(ADJ, 1)])
    tb2, tb2_total = tb_table(bal2)

    g = lambda acc: net(bal2, acc)
    sales = -g("المبيعات")
    cogs = g("تكلفة المبيعات")
    gp = sales - cogs
    sal, rent, dep, intr = g("مصروف المرتبات"), g("مصروف الإيجار"), g("مصروف الإهلاك"), g("مصروف الفوائد")
    opex = sal + rent + dep
    op = gp - opex
    ni = op - intr
    capital_in = -g("رأس المال")
    drawings = g("مسحوبات شخصية")
    eq_end = capital_in + ni - drawings
    equip, accdep = g("المعدات"), -g("مجمع إهلاك المعدات")
    nca = equip - accdep
    ca_items = [("المخزون", g("المخزون")), ("العملاء", g("العملاء")), ("إيجار مقدم", g("إيجار مقدم")), ("النقدية", g("النقدية"))]
    ca = sum(v for _, v in ca_items)
    ta = nca + ca
    loan = -g("قرض بنكي")
    cl_items = [("الموردين", -g("الموردين")), ("مرتبات مستحقة", -g("مرتبات مستحقة")), ("فوائد مستحقة", -g("فوائد مستحقة")),
                ("دفعات مقدمة من العملاء", -g("دفعات مقدمة من العملاء"))]
    cl = sum(v for _, v in cl_items)
    assert ta == eq_end + loan + cl, (ta, eq_end, loan, cl)

    # التدفقات النقدية (غير مباشرة)
    wc = [("الزيادة في العملاء", -g("العملاء")), ("الزيادة في المخزون", -g("المخزون")), ("الزيادة في الإيجار المقدم", -g("إيجار مقدم")),
          ("الزيادة في الموردين", -g("الموردين")), ("الزيادة في المرتبات المستحقة", -g("مرتبات مستحقة")),
          ("الزيادة في الفوائد المستحقة", -g("فوائد مستحقة")), ("الزيادة في الدفعات المقدمة من العملاء", -g("دفعات مقدمة من العملاء"))]
    cfo = ni + dep + sum(v for _, v in wc)
    cfi = -equip
    cff = capital_in + loan - drawings
    assert cfo + cfi + cff == g("النقدية"), (cfo, cfi, cff)

    n += 1
    st_ex1 = numeric_ex(f"case-{n}", "قائمة الدخل", "من ميزان المراجعة بعد التسويات، احسب:",
                        [("مجمل الربح", gp), ("صافي ربح يناير", ni)],
                        f"مجمل الربح = المبيعات {fmt(sales)} − تكلفة المبيعات {fmt(cogs)} = {fmt(gp)}. صافي الربح = {fmt(gp)} − المرتبات {fmt(sal)} − الإيجار {fmt(rent)} − الإهلاك {fmt(dep)} − الفوائد {fmt(intr)} = {fmt(ni)} ج.")
    n += 1
    st_ex2 = numeric_ex(f"case-{n}", "حقوق الملكية والمركز المالي", "احسب:",
                        [("رأس المال في 31/1", eq_end), ("إجمالي الأصول", ta)],
                        f"رأس المال = {fmt(capital_in)} + صافي الربح {fmt(ni)} − المسحوبات {fmt(drawings)} = {fmt(eq_end)}. إجمالي الأصول = المعدات بالصافي {fmt(nca)} + الأصول المتداولة {fmt(ca)} = {fmt(ta)} ج.")
    n += 1
    st_ex3 = numeric_ex(f"case-{n}", "التدفقات النقدية", "احسب صافي التدفق النقدي من أنشطة التشغيل لشهر يناير (الطريقة غير المباشرة):",
                        [("صافي التدفق من التشغيل", cfo)],
                        f"صافي الربح {fmt(ni)} + الإهلاك {fmt(dep)} ± التغير في رأس المال العامل = {fmt(cfo)} ج. تحقق بالطريقة المباشرة: المتحصل من العملاء 81,000 − المدفوع للموردين 50,000 − الإيجار 15,000 − المرتبات 12,000 = 4,000.")

    income = ("<div class='table-wrap'><table><thead><tr><th>قائمة الدخل عن شهر يناير</th><th class='num'>جنيه</th><th class='num'>جنيه</th></tr></thead><tbody>"
              + f"<tr><td>المبيعات</td><td class='num'></td><td class='num'>{fmt(sales)}</td></tr>"
              + f"<tr><td>يُخصم: تكلفة المبيعات</td><td class='num'></td><td class='num'>({fmt(cogs)})</td></tr>"
              + f"<tr class='subtotal'><td>مجمل الربح</td><td class='num'></td><td class='num'>{fmt(gp)}</td></tr>"
              + f"<tr><td class='indent'>مصروف المرتبات</td><td class='num'>({fmt(sal)})</td><td class='num'></td></tr>"
              + f"<tr><td class='indent'>مصروف الإيجار</td><td class='num'>({fmt(rent)})</td><td class='num'></td></tr>"
              + f"<tr><td class='indent'>مصروف الإهلاك</td><td class='num'>({fmt(dep)})</td><td class='num'>({fmt(opex)})</td></tr>"
              + f"<tr class='subtotal'><td>ربح التشغيل</td><td class='num'></td><td class='num'>{fmt(op)}</td></tr>"
              + f"<tr><td>يُخصم: مصروف الفوائد</td><td class='num'></td><td class='num'>({fmt(intr)})</td></tr>"
              + f"<tr class='total'><td>صافي الربح</td><td class='num'></td><td class='num'>{fmt(ni)}</td></tr>"
              + "</tbody></table></div>")
    equity = ("<div class='table-wrap'><table><thead><tr><th>قائمة التغير في حقوق الملكية عن شهر يناير</th><th class='num'>جنيه</th></tr></thead><tbody>"
              + "<tr><td>رأس المال أول المدة</td><td class='num'>0</td></tr>"
              + f"<tr><td>يُضاف: رأس المال المستثمر</td><td class='num'>{fmt(capital_in)}</td></tr>"
              + f"<tr><td>يُضاف: صافي الربح</td><td class='num'>{fmt(ni)}</td></tr>"
              + f"<tr><td>يُخصم: المسحوبات الشخصية</td><td class='num'>({fmt(drawings)})</td></tr>"
              + f"<tr class='total'><td>رأس المال في 31/1</td><td class='num'>{fmt(eq_end)}</td></tr>"
              + "</tbody></table></div>")
    position = ("<div class='table-wrap'><table><thead><tr><th>قائمة المركز المالي في 31/1</th><th class='num'>جنيه</th><th class='num'>جنيه</th></tr></thead><tbody>"
                + "<tr class='subtotal'><td colspan='3'>الأصول غير المتداولة</td></tr>"
                + f"<tr><td class='indent'>المعدات بالتكلفة</td><td class='num'>{fmt(equip)}</td><td class='num'></td></tr>"
                + f"<tr><td class='indent'>يُخصم: مجمع الإهلاك</td><td class='num'>({fmt(accdep)})</td><td class='num'>{fmt(nca)}</td></tr>"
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
    cash = ("<div class='table-wrap'><table><thead><tr><th>قائمة التدفقات النقدية عن شهر يناير</th><th class='num'>جنيه</th></tr></thead><tbody>"
            + "<tr class='subtotal'><td colspan='2'>أنشطة التشغيل</td></tr>"
            + f"<tr><td class='indent'>صافي الربح</td><td class='num'>{fmt(ni)}</td></tr>"
            + f"<tr><td class='indent'>يُضاف: الإهلاك</td><td class='num'>{fmt(dep)}</td></tr>"
            + "".join(f"<tr><td class='indent'>{l}</td><td class='num'>{fmt(v)}</td></tr>" for l, v in wc)
            + f"<tr class='subtotal'><td>صافي النقدية من أنشطة التشغيل</td><td class='num'>{fmt(cfo)}</td></tr>"
            + "<tr class='subtotal'><td colspan='2'>أنشطة الاستثمار</td></tr>"
            + f"<tr><td class='indent'>شراء معدات</td><td class='num'>{fmt(cfi)}</td></tr>"
            + f"<tr class='subtotal'><td>صافي النقدية من أنشطة الاستثمار</td><td class='num'>{fmt(cfi)}</td></tr>"
            + "<tr class='subtotal'><td colspan='2'>أنشطة التمويل</td></tr>"
            + f"<tr><td class='indent'>رأس المال المستثمر</td><td class='num'>{fmt(capital_in)}</td></tr>"
            + f"<tr><td class='indent'>قرض بنكي</td><td class='num'>{fmt(loan)}</td></tr>"
            + f"<tr><td class='indent'>المسحوبات الشخصية</td><td class='num'>({fmt(drawings)})</td></tr>"
            + f"<tr class='subtotal'><td>صافي النقدية من أنشطة التمويل</td><td class='num'>{fmt(cff)}</td></tr>"
            + f"<tr><td>صافي التغير في النقدية</td><td class='num'>{fmt(cfo + cfi + cff)}</td></tr>"
            + "<tr><td>النقدية أول المدة</td><td class='num'>0</td></tr>"
            + f"<tr class='total'><td>النقدية آخر المدة (= المركز المالي)</td><td class='num'>{fmt(g('النقدية'))}</td></tr>"
            + "</tbody></table></div>")

    nl = "\n"
    html = f'''<!--meta {{"title": "الحالة العملية الكاملة: شركة النور للتجارة | أساسيات المحاسبة", "desc": "حالة عملية كاملة لشهر يناير في شركة تجارية: القيود، الأستاذ، ميزان المراجعة، التسويات، والقوائم المالية الأربعة، مع تمارين تفاعلية.", "nav": "case", "lesson": "case"}} -->
<section class="page-hero">
  <div class="container">
    <div class="crumbs"><a href="index.html">الرئيسية</a> / الحالة العملية</div>
    <h1>الحالة العملية الكاملة: شركة النور للتجارة</h1>
    <p>شهر يناير كامل في شركة تجارية جديدة. هتعمل بنفسك كل خطوة في الدورة المحاسبية، من أول قيد لحد القوائم المالية الأربعة. حاول تحل كل تمرين قبل ما تبص على الحل.</p>
  </div>
</section>

<div class="container lesson-layout">
  <aside class="toc" data-progress="page">
    <b>خطوات الحالة</b>
    <ol>
      <li><a href="#story">الشركة والعمليات</a></li>
      <li><a href="#step1">القيود في اليومية</a></li>
      <li><a href="#step2">الترحيل للأستاذ</a></li>
      <li><a href="#step3">ميزان المراجعة</a></li>
      <li><a href="#step4">قيود التسوية</a></li>
      <li><a href="#step5">الميزان بعد التسويات</a></li>
      <li><a href="#step6">القوائم المالية</a></li>
      <li><a href="#closing">قيود الإقفال</a></li>
    </ol>
    <div class="progress"><i></i></div><span class="progress-label"></span>
  </aside>

  <article class="content">
    <h2 id="story">الشركة والعمليات</h2>
    <p><b>شركة النور للتجارة</b> منشأة فردية بيملكها أ. محمود، بتبيع أدوات منزلية بالجملة. بدأت نشاطها يوم 1 يناير، وبتستخدم <b>الجرد المستمر</b> وأساس الاستحقاق. عشان التبسيط، كل التعاملات نقدية من الخزينة ومفيش ضريبة قيمة مضافة.</p>
    <p>دي عمليات شهر يناير:</p>
    {txn_table}
    <div class="callout tip"><span class="title">إزاي تحل</span><p>لكل عملية، اسأل نفسك: إيه الحسابات اللي اتأثرت؟ كل حساب زاد ولا قلّ؟ وحسب نوعه، يبقى مدين ولا دائن؟ ارجع لـ <a href="basics.html#double">قواعد المدين والدائن</a> لو احتجت.</p></div>

    <h2 id="step1">الخطوة 1: القيود في دفتر اليومية</h2>
    <p>سجّل قيد كل عملية. قائمة الحسابات فيها حسابات زيادة عشان تختبر نفسك.</p>
{nl.join(journal_exs)}

    <h2 id="step2">الخطوة 2: الترحيل لدفتر الأستاذ</h2>
    <p>بعد ما رحّلنا كل القيود، حاول تحسب رصيد النقدية بنفسك قبل ما تبص على الحسابات تحت.</p>
{ledger_ex}
    <details>
      <summary class="btn btn-outline btn-small">اعرض حسابات الأستاذ (حسابات T)</summary>
      {t_accounts(bal1)}
    </details>

    <h2 id="step3">الخطوة 3: ميزان المراجعة قبل التسويات</h2>
    <p>أرصدة كل الحسابات في 31/1. لاحظ إن المدين يساوي الدائن: {fmt(tb1_total)} ج.</p>
    {tb1}

    <h2 id="step4">الخطوة 4: قيود التسوية في 31/1</h2>
    <p>قبل القوائم، لازم نراجع: هل في مصروفات حصلت ومتسجلتش؟ هل في أصول اتستهلك جزء منها؟ عندنا 5 تسويات:</p>
{nl.join(adj_exs)}

    <h2 id="step5">الخطوة 5: ميزان المراجعة بعد التسويات</h2>
    <p>بعد ترحيل قيود التسوية، الإجمالي بقى {fmt(tb2_total)} ج في الجانبين. ده الميزان اللي هنطلّع منه القوائم.</p>
    {tb2}

    <h2 id="step6">الخطوة 6: القوائم المالية</h2>
    <p>حاول تحسب الأرقام الأساسية بنفسك الأول:</p>
{st_ex1}
{st_ex2}
{st_ex3}
    <details>
      <summary class="btn btn-outline btn-small">اعرض القوائم المالية الأربعة كاملة</summary>
      <h3>1. قائمة الدخل</h3>
      {income}
      <h3>2. قائمة التغير في حقوق الملكية</h3>
      {equity}
      <h3>3. قائمة المركز المالي</h3>
      {position}
      <p>الأصول {fmt(ta)} = حقوق الملكية {fmt(eq_end)} + الالتزامات {fmt(loan + cl)} ✓</p>
      <h3>4. قائمة التدفقات النقدية</h3>
      {cash}
      <div class="callout warn"><span class="title">لاحظ</span><p>الشركة كسبت {fmt(ni)} ج في يناير، لكن النقدية من التشغيل كانت {fmt(cfo)} ج بس، لأن جزء كبير من الفلوس اتحبس في المخزون والعملاء والإيجار المقدم. ده بالظبط ليه قائمة التدفقات النقدية مهمة.</p></div>
    </details>

    <h2 id="closing">قيود الإقفال</h2>
    <p>في آخر السنة المالية (مش كل شهر)، بنقفل الحسابات المؤقتة عشان تبدأ السنة الجديدة من الصفر. لو يناير كان آخر الفترة، القيود هتكون:</p>
    <div class="table-wrap"><table>
      <thead><tr><th>البيان</th><th class="num">مدين</th><th class="num">دائن</th></tr></thead>
      <tbody>
        <tr><td>من حـ/ المبيعات</td><td class="num">{fmt(sales)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى حـ/ ملخص الدخل (الأرباح والخسائر)</td><td class="num"></td><td class="num">{fmt(sales)}</td></tr>
        <tr><td>من حـ/ ملخص الدخل</td><td class="num">{fmt(cogs + opex + intr)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى مذكورين: تكلفة المبيعات {fmt(cogs)}، المرتبات {fmt(sal)}، الإيجار {fmt(rent)}، الإهلاك {fmt(dep)}، الفوائد {fmt(intr)}</td><td class="num"></td><td class="num">{fmt(cogs + opex + intr)}</td></tr>
        <tr><td>من حـ/ ملخص الدخل</td><td class="num">{fmt(ni)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى حـ/ رأس المال (صافي الربح)</td><td class="num"></td><td class="num">{fmt(ni)}</td></tr>
        <tr><td>من حـ/ رأس المال</td><td class="num">{fmt(drawings)}</td><td class="num"></td></tr>
        <tr class="cr-line"><td>إلى حـ/ مسحوبات شخصية</td><td class="num"></td><td class="num">{fmt(drawings)}</td></tr>
      </tbody>
    </table></div>
    <div class="callout key"><span class="title">مبروك 🎉</span><p>لو وصلت لهنا وحليت التمارين، يبقى عملت دورة محاسبية كاملة بنفسك. ده بالظبط اللي هتعمله في إقفال كل شهر في الشغل، بس بأحجام أكبر وبمساعدة برنامج محاسبي.</p></div>

    <nav class="pager">
      <a href="statements.html"><small>الدرس السابق</small>القوائم المالية</a>
      <a class="next" href="glossary.html"><small>مرجع سريع</small>مسرد المصطلحات ←</a>
    </nav>
  </article>
</div>
'''
    (ROOT / "src" / "case-study.html").write_text(html, encoding="utf-8")
    print(f"case-study: {n} exercises; NI={ni} TA={ta} CFO={cfo} TB1={tb1_total} TB2={tb2_total}")


if __name__ == "__main__":
    main()
