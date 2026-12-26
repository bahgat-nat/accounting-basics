/* أساسيات المحاسبة — محرك التمارين التفاعلية وتتبع التقدم */
(function () {
  "use strict";

  var STORE_KEY = "ab-progress-v1";
  // عدد التمارين في كل درس (يُستخدم في الصفحة الرئيسية)
  var LESSON_TOTALS = window.LESSON_TOTALS || {};

  function loadProgress() {
    try { return JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch (e) { return {}; }
  }
  function saveProgress(p) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(p)); } catch (e) { /* تجاهل */ }
  }
  var progress = loadProgress();

  function fmt(n) {
    return Number(n).toLocaleString("en-US", { maximumFractionDigits: 2 });
  }
  function parseNum(v) {
    if (v == null) return NaN;
    v = String(v)
      .replace(/[٠-٩]/g, function (d) { return "٠١٢٣٤٥٦٧٨٩".indexOf(d); })
      .replace(/[,٬\s]/g, "")
      .replace("٫", ".");
    if (v === "") return NaN;
    return Number(v);
  }
  function el(tag, attrs, html) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === "class") e.className = attrs[k]; else e.setAttribute(k, attrs[k]);
    });
    if (html != null) e.innerHTML = html;
    return e;
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; });
  }

  /* ---------- القائمة على الموبايل ---------- */
  var menuBtn = document.querySelector(".menu-btn");
  var nav = document.querySelector(".nav");
  document.querySelectorAll(".dd-btn").forEach(function (b) {
    b.addEventListener("click", function () {
      var open = b.parentNode.classList.toggle("open");
      b.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });
  document.addEventListener("click", function (e) {
    document.querySelectorAll(".dropdown.open").forEach(function (d) { if (!d.contains(e.target)) d.classList.remove("open"); });
  });
  if (menuBtn && nav) {
    menuBtn.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  /* ---------- بناء التمارين ---------- */
  var exercises = Array.prototype.slice.call(document.querySelectorAll(".exercise[data-id]"));
  var counter = 0;

  function buildAll() { exercises.forEach(function (box) {
    counter++;
    var dataEl = box.querySelector('script[type="application/json"]');
    if (!dataEl) return;
    var cfg;
    try { cfg = JSON.parse(dataEl.textContent); } catch (e) { console.error("JSON error in", box.dataset.id, e); return; }
    var id = box.dataset.id;
    var type = box.dataset.type;

    var head = el("div", { class: "ex-head" }, "✍️ " + (box.dataset.title || ("تمرين " + counter)) + '<span class="done-badge">تم الحل ✓</span>');
    var body = el("div", { class: "ex-body" });
    body.appendChild(el("div", { class: "ex-q" }, cfg.q));
    box.appendChild(head);
    box.appendChild(body);

    var feedback = el("div", { class: "feedback", role: "status", "aria-live": "polite" });
    var actions = el("div", { class: "ex-actions" });
    var checkBtn = el("button", { class: "btn btn-primary btn-small", type: "button" }, "تحقق من الإجابة");
    var showBtn = el("button", { class: "btn btn-outline btn-small", type: "button" }, "عرض الحل");
    var resetBtn = el("button", { class: "btn btn-outline btn-small", type: "button" }, "إعادة المحاولة");
    actions.appendChild(checkBtn);
    actions.appendChild(showBtn);
    actions.appendChild(resetBtn);

    function markSolved() {
      box.classList.add("solved");
      if (!progress[id]) { progress[id] = true; saveProgress(progress); updateProgressBars(); }
    }
    if (progress[id]) box.classList.add("solved");

    function say(kind, html) {
      feedback.className = "feedback show " + kind;
      feedback.innerHTML = html;
    }
    var explain = cfg.explain ? "<div style='margin-top:6px'>" + cfg.explain + "</div>" : "";

    var api = builders[type] ? builders[type](cfg, body) : null;
    if (!api) return;
    body.appendChild(actions);
    body.appendChild(feedback);

    checkBtn.addEventListener("click", function () {
      var r = api.check();
      if (r === null) { say("info", "يُرجى استكمال الإجابة أولًا."); return; }
      if (r === true) {
        if (revealed) { say("info", "<b>هذا هو الحل الصحيح.</b> اضغط \"إعادة المحاولة\" وحل التمرين بنفسك ليُحتسب ضمن تقدمك." + explain); return; }
        say("ok", "<b>إجابة صحيحة.</b>" + explain); markSolved();
      }
      else { say("bad", "<b>الإجابة غير صحيحة.</b> " + (typeof r === "string" ? r : "راجع الأجزاء المظللة باللون الأحمر وأعد المحاولة.")); }
    });
    var revealed = false;
    showBtn.addEventListener("click", function () {
      revealed = true;
      api.reveal();
      say("info", "<b>الحل:</b>" + (api.solutionHtml ? api.solutionHtml() : "") + explain);
    });
    resetBtn.addEventListener("click", function () {
      revealed = false;
      api.reset();
      feedback.className = "feedback";
      feedback.innerHTML = "";
    });
  }); }

  var builders = {
    /* اختيار من متعدد */
    mcq: function (cfg, body) {
      var name = "q" + Math.random().toString(36).slice(2);
      var wrap = el("div", { class: "options" });
      var labels = cfg.options.map(function (opt, i) {
        var l = el("label", { class: "option" });
        var inp = el("input", { type: "radio", name: name, value: String(i) });
        l.appendChild(inp);
        l.appendChild(el("span", null, opt));
        wrap.appendChild(l);
        return l;
      });
      body.appendChild(wrap);
      function clear() { labels.forEach(function (l) { l.classList.remove("correct", "wrong"); }); }
      return {
        check: function () {
          var sel = wrap.querySelector("input:checked");
          if (!sel) return null;
          clear();
          var i = Number(sel.value);
          labels[i].classList.add(i === cfg.answer ? "correct" : "wrong");
          return i === cfg.answer ? true : (cfg.hint || "راجع المفهوم وأعد المحاولة.");
        },
        reveal: function () {
          clear();
          labels[cfg.answer].classList.add("correct");
          labels[cfg.answer].querySelector("input").checked = true;
        },
        solutionHtml: function () { return " " + cfg.options[cfg.answer]; },
        reset: function () { clear(); wrap.querySelectorAll("input").forEach(function (i) { i.checked = false; }); }
      };
    },

    /* إجابة رقمية (سؤال أو أكثر) */
    numeric: function (cfg, body) {
      var fields = cfg.fields || [{ label: cfg.label || "الإجابة", answer: cfg.answer }];
      var inputs = fields.map(function (f) {
        var row = el("div", { class: "numeric-row", style: "margin-bottom:10px" });
        row.appendChild(el("label", { style: "min-width:180px" }, f.label));
        var inp = el("input", { class: "ex-input num-in", inputmode: "decimal", placeholder: "0", "aria-label": f.label.replace(/<[^>]+>/g, "") });
        row.appendChild(inp);
        row.appendChild(el("span", { class: "en" }, cfg.unit || "ر.س"));
        body.appendChild(row);
        return inp;
      });
      return {
        check: function () {
          var all = true, empty = false;
          inputs.forEach(function (inp, i) {
            var v = parseNum(inp.value);
            inp.classList.remove("is-ok", "is-bad");
            if (isNaN(v)) { empty = true; return; }
            var ok = Math.abs(v - fields[i].answer) <= (cfg.tolerance || 0.5);
            inp.classList.add(ok ? "is-ok" : "is-bad");
            if (!ok) all = false;
          });
          if (empty) return null;
          return all ? true : (cfg.hint || null) || false;
        },
        reveal: function () {
          inputs.forEach(function (inp, i) { inp.value = fmt(fields[i].answer); inp.classList.remove("is-bad"); inp.classList.add("is-ok"); });
        },
        solutionHtml: function () {
          return fields.map(function (f) { return " " + f.label + " = <span class='num'>" + fmt(f.answer) + "</span>"; }).join("،");
        },
        reset: function () { inputs.forEach(function (inp) { inp.value = ""; inp.classList.remove("is-ok", "is-bad"); }); }
      };
    },

    /* تصنيف / توصيل */
    match: function (cfg, body) {
      var tw = el("div", { class: "table-wrap" });
      var table = el("table", { class: "match-table" });
      table.innerHTML = "<thead><tr><th>" + (cfg.itemHeader || "البند") + "</th><th>" + (cfg.choiceHeader || "التصنيف") + "</th></tr></thead>";
      var tb = el("tbody");
      var selects = cfg.items.map(function (it) {
        var tr = el("tr");
        tr.appendChild(el("td", null, it.label));
        var td = el("td");
        var s = el("select", { class: "ex-select", "aria-label": it.label.replace(/<[^>]+>/g, "") });
        s.appendChild(el("option", { value: "" }, "— اختر —"));
        cfg.choices.forEach(function (c, i) { s.appendChild(el("option", { value: String(i) }, c)); });
        td.appendChild(s);
        tr.appendChild(td);
        tb.appendChild(tr);
        return s;
      });
      table.appendChild(tb);
      tw.appendChild(table);
      body.appendChild(tw);
      return {
        check: function () {
          var all = true, empty = false, wrong = 0;
          selects.forEach(function (s, i) {
            s.classList.remove("is-ok", "is-bad");
            if (s.value === "") { empty = true; return; }
            var ok = Number(s.value) === cfg.items[i].answer;
            s.classList.add(ok ? "is-ok" : "is-bad");
            if (!ok) { all = false; wrong++; }
          });
          if (empty) return null;
          return all ? true : ("عدد الاختيارات غير الصحيحة: " + wrong + "، وهي مظللة باللون الأحمر.");
        },
        reveal: function () {
          selects.forEach(function (s, i) { s.value = String(cfg.items[i].answer); s.classList.remove("is-bad"); s.classList.add("is-ok"); });
        },
        solutionHtml: function () { return " الإجابات الصحيحة ظاهرة في الجدول."; },
        reset: function () { selects.forEach(function (s) { s.value = ""; s.classList.remove("is-ok", "is-bad"); }); }
      };
    },

    /* بناء قيد يومية */
    journal: function (cfg, body) {
      var accounts = cfg.accounts.slice();
      var tw = el("div", { class: "table-wrap" });
      var table = el("table", { class: "je-table" });
      table.innerHTML = "<thead><tr><th>الحساب</th><th class='num'>مدين <span class='en'>Dr</span></th><th class='num'>دائن <span class='en'>Cr</span></th><th></th></tr></thead>";
      var tb = el("tbody");
      var tfoot = el("tfoot");
      var totalsRow = el("tr", { class: "je-totals" });
      totalsRow.innerHTML = "<td>الإجمالي</td><td class='num' data-t='d'>0</td><td class='num' data-t='c'>0</td><td></td>";
      tfoot.appendChild(totalsRow);
      table.appendChild(tb);
      table.appendChild(tfoot);
      tw.appendChild(table);
      body.appendChild(tw);
      var addBtn = el("button", { class: "btn btn-outline btn-small", type: "button" }, "+ إضافة سطر");
      body.appendChild(addBtn);
      body.appendChild(el("div", { class: "je-hint" }, "اختر الحساب وأدخل المبلغ في خانة المدين أو الدائن فقط، مع مراعاة توازن القيد."));

      function addRow(acc, d, c) {
        var tr = el("tr");
        var s = el("select", { class: "ex-select", "aria-label": "الحساب" });
        s.appendChild(el("option", { value: "" }, "— اختر الحساب —"));
        accounts.forEach(function (a) { s.appendChild(el("option", { value: a }, a)); });
        if (acc) s.value = acc;
        var dIn = el("input", { class: "ex-input num-in", inputmode: "decimal", placeholder: "", "aria-label": "مدين" });
        var cIn = el("input", { class: "ex-input num-in", inputmode: "decimal", placeholder: "", "aria-label": "دائن" });
        if (d) dIn.value = fmt(d);
        if (c) cIn.value = fmt(c);
        var rm = el("button", { class: "rm", type: "button", title: "حذف السطر", "aria-label": "حذف السطر" }, "✕");
        rm.addEventListener("click", function () { tr.remove(); totals(); });
        [dIn, cIn].forEach(function (i) { i.addEventListener("input", totals); });
        var td1 = el("td"); td1.appendChild(s);
        var td2 = el("td"); td2.appendChild(dIn);
        var td3 = el("td"); td3.appendChild(cIn);
        var td4 = el("td"); td4.appendChild(rm);
        tr.appendChild(td1); tr.appendChild(td2); tr.appendChild(td3); tr.appendChild(td4);
        tb.appendChild(tr);
      }
      function rows() {
        return Array.prototype.map.call(tb.querySelectorAll("tr"), function (tr) {
          var s = tr.querySelector("select"), ins = tr.querySelectorAll("input");
          return { tr: tr, s: s, d: ins[0], c: ins[1], acc: s.value, dv: parseNum(ins[0].value), cv: parseNum(ins[1].value) };
        });
      }
      function totals() {
        var d = 0, c = 0;
        rows().forEach(function (r) { if (!isNaN(r.dv)) d += r.dv; if (!isNaN(r.cv)) c += r.cv; });
        totalsRow.querySelector("[data-t=d]").textContent = fmt(d);
        totalsRow.querySelector("[data-t=c]").textContent = fmt(c);
      }
      function init() {
        tb.innerHTML = "";
        var n = cfg.rows || Math.max(2, cfg.entry.length);
        for (var i = 0; i < n; i++) addRow();
        totals();
      }
      addBtn.addEventListener("click", function () { addRow(); });
      init();

      // القيد الصحيح: { account: صافي (مدين موجب، دائن سالب) }
      var expected = {};
      cfg.entry.forEach(function (e) { expected[e.account] = (expected[e.account] || 0) + (e.debit || 0) - (e.credit || 0); });

      return {
        check: function () {
          var rs = rows().filter(function (r) { return r.acc || !isNaN(r.dv) || !isNaN(r.cv); });
          if (!rs.length) return null;
          var got = {}, d = 0, c = 0, problem = null;
          rs.forEach(function (r) {
            [r.s, r.d, r.c].forEach(function (x) { x.classList.remove("is-ok", "is-bad"); });
            if (!r.acc) { problem = "يوجد سطر به مبلغ دون تحديد الحساب."; r.s.classList.add("is-bad"); return; }
            var dv = isNaN(r.dv) ? 0 : r.dv, cv = isNaN(r.cv) ? 0 : r.cv;
            if (dv && cv) { problem = "يكون السطر الواحد مدينًا أو دائنًا، ولا يجمع بين الطرفين."; }
            if (!dv && !cv) { problem = "يوجد حساب دون مبلغ."; }
            d += dv; c += cv;
            got[r.acc] = (got[r.acc] || 0) + dv - cv;
          });
          if (problem) return problem;
          // تعليم كل سطر
          rs.forEach(function (r) {
            var ok = expected.hasOwnProperty(r.acc) && Math.abs(got[r.acc] - expected[r.acc]) < 0.5;
            r.s.classList.add(ok ? "is-ok" : "is-bad");
          });
          if (Math.abs(d - c) > 0.5) return "القيد غير متوازن: إجمالي المدين <span class='num'>" + fmt(d) + "</span> والدائن <span class='num'>" + fmt(c) + "</span>. يجب أن يتساوى الطرفان في كل قيد.";
          var keys = Object.keys(expected).concat(Object.keys(got));
          for (var i = 0; i < keys.length; i++) {
            var k = keys[i];
            if (Math.abs((got[k] || 0) - (expected[k] || 0)) > 0.5) {
              return "القيد متوازن، لكن يوجد خطأ في أحد الحسابات أو المبالغ أو في تحديد الطرف المدين والدائن. راجع السطور المظللة باللون الأحمر.";
            }
          }
          return true;
        },
        reveal: function () {
          tb.innerHTML = "";
          cfg.entry.forEach(function (e) { addRow(e.account, e.debit, e.credit); });
          totals();
          rows().forEach(function (r) { r.s.classList.add("is-ok"); });
        },
        solutionHtml: function () {
          var h = "<div class='table-wrap' style='margin:8px 0 0'><table><thead><tr><th>البيان</th><th class='num'>مدين</th><th class='num'>دائن</th></tr></thead><tbody>";
          cfg.entry.forEach(function (e) {
            h += "<tr" + (e.credit ? " class='cr-line'" : "") + "><td>" + (e.debit ? "من حـ/ " : "إلى حـ/ ") + escapeHtml(e.account) + "</td><td class='num'>" + (e.debit ? fmt(e.debit) : "") + "</td><td class='num'>" + (e.credit ? fmt(e.credit) : "") + "</td></tr>";
          });
          return h + "</tbody></table></div>";
        },
        reset: init
      };
    }
  };

  buildAll();

  /* ---------- أشرطة التقدم ---------- */
  function countFor(prefix) {
    return Object.keys(progress).filter(function (k) { return k.indexOf(prefix + "-") === 0; }).length;
  }
  function updateProgressBars() {
    document.querySelectorAll("[data-progress]").forEach(function (node) {
      var key = node.getAttribute("data-progress");
      var total = key === "page" ? exercises.length : (LESSON_TOTALS[key] || 0);
      var prefix = key === "page" ? (document.body.dataset.lesson || "") : key;
      var done = Math.min(countFor(prefix), total);
      var pct = total ? Math.round(done / total * 100) : 0;
      var bar = node.querySelector(".progress > i");
      var label = node.querySelector(".progress-label");
      if (bar) bar.style.width = pct + "%";
      if (label) label.textContent = "أنجزت " + done + " من " + total + " تمرينًا";
    });
    var all = document.querySelector("[data-progress-all]");
    if (all) {
      var t = 0, d = 0;
      Object.keys(LESSON_TOTALS).forEach(function (k) { t += LESSON_TOTALS[k]; d += Math.min(countFor(k), LESSON_TOTALS[k]); });
      all.textContent = d + " / " + t;
    }
  }
  updateProgressBars();

  /* ---------- تمييز القسم الحالي في الفهرس ---------- */
  var tocLinks = document.querySelectorAll(".toc a[href^='#']");
  if (tocLinks.length && "IntersectionObserver" in window) {
    var map = {};
    tocLinks.forEach(function (a) { map[a.getAttribute("href").slice(1)] = a; });
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting && map[en.target.id]) {
          tocLinks.forEach(function (a) { a.classList.remove("current"); });
          map[en.target.id].classList.add("current");
        }
      });
    }, { rootMargin: "-80px 0px -70% 0px" });
    Object.keys(map).forEach(function (id) { var t = document.getElementById(id); if (t) obs.observe(t); });
  }

  /* ---------- البحث في المسرد ---------- */
  var search = document.querySelector("#glossary-search");
  if (search) {
    var rowsG = document.querySelectorAll("#glossary tbody tr");
    search.addEventListener("input", function () {
      var q = search.value.trim().toLowerCase();
      rowsG.forEach(function (r) { r.style.display = !q || r.textContent.toLowerCase().indexOf(q) !== -1 ? "" : "none"; });
    });
  }
})();
