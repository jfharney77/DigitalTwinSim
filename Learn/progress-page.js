// The two pages over progress.js: a reader's own progress record
// (progress.html) and a teacher's class table (teacher.html).
//
// Load order: course.js, progress.js, this file, then
// ../CustomerSetup/shared/setup.js, which fills the reading-level control.
// This file renders synchronously, as learn.js does. Everything it decides
// about a record comes from window.LearnProgress; this file reads the clock,
// storage and files, and draws.
//
// No request leaves the page: files are read with FileReader and written with
// a Blob download. The teacher page also reads ../components.json, a file of
// this same site, to turn a development twin's "localhost:<port>" into its
// directory name; without it the port is shown as it is.

(function () {
  "use strict";

  try {
    var theme = window.localStorage.getItem("twin-theme");
    if (theme === "light" || theme === "dark") document.documentElement.setAttribute("data-theme", theme);
  } catch (e) { /* storage unavailable; following the device is fine */ }

  var COURSE = window.COURSE;
  var P = window.LearnProgress;
  var S = window.LearnItemStats; // teacher page only
  var mount = document.getElementById("learn");
  if (!COURSE || !P || !mount) return;

  var TITLES_KEY = "learn-progress-titles-v1"; // titles of modules an import brought that this course lacks
  var COURSE_HASH = P.courseHash(COURSE);

  // ---- storage (every access guarded) -------------------------------------
  function readJson(key) {
    try {
      var raw = window.localStorage.getItem(key);
      var data = raw ? JSON.parse(raw) : {};
      return data && typeof data === "object" ? data : {};
    } catch (e) { return {}; }
  }
  function writeJson(key, value) {
    try { window.localStorage.setItem(key, JSON.stringify(value)); return true; } catch (e) { return false; }
  }

  // ---- DOM helpers (the same shapes learn.js uses) --------------------------
  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        if (attrs[k] === null || attrs[k] === undefined) return;
        if (k === "text") node.textContent = attrs[k];
        else if (k === "class") node.className = attrs[k];
        else node.setAttribute(k, attrs[k]);
      });
    }
    (children || []).forEach(function (c) {
      if (c === null || c === undefined) return;
      node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return node;
  }
  function reg(tag, value, cls) {
    var wrap = document.createDocumentFragment();
    wrap.appendChild(el(tag, { "class": (cls ? cls + " " : "") + "lvl-standard", text: value.standard }));
    wrap.appendChild(el(tag, { "class": (cls ? cls + " " : "") + "lvl-novice", text: value.novice }));
    return wrap;
  }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function day(iso) { return String(iso || "").slice(0, 10); }
  function row(cells, head) {
    return el("tr", null, cells.map(function (c) {
      var attrs = head ? { scope: "col" } : null;
      return typeof c === "string" ? el(head ? "th" : "td", head ? { scope: "col", text: c } : { text: c }) :
        el(head ? "th" : "td", attrs, [c]);
    }));
  }

  var STATUS = { done: "Done", started: "In progress", "new": "Not started" };

  // The same sentence on both pages, in both registers: what the file is not.
  function recordNote() {
    return el("div", { "class": "note record-note" }, [
      reg("p", {
        standard: "This is a record, not a credential. It is what one browser remembered, written to a file. Nothing in it was checked by a server, and lab passes and scores are what the reader entered. The fingerprint in the file shows that it was changed after export; it does not prove who made it, and someone who edits the file can recompute it.",
        novice: "This is a record, not a certificate. It is a note of what this browser remembered, saved as a file. Nobody checked it. Lab passes and scores are what the reader typed in. The file carries a fingerprint that shows if the file was changed later, but the fingerprint cannot prove who made the file, and a person who changes the file can also change the fingerprint."
      })
    ]);
  }

  function courseLine(course, hash) {
    var v = course && course.version !== null && course.version !== undefined ? "version " + course.version + ", " : "";
    return v + "fingerprint " + P.shortHash(hash);
  }

  function labText(lab) {
    if (!lab) return "";
    var parts = [lab.passed ? "Passed" : lab.attempted ? "Opened" : "Not opened"];
    if (lab.score !== null) parts.push("score " + lab.score);
    if (lab.at) parts.push(lab.at);
    return parts.join(", ");
  }

  function summaryTable(sum) {
    var table = el("table", { "class": "record-table" });
    table.appendChild(el("caption", { text: "Modules of this course" }));
    table.appendChild(el("thead", null, [row(["Module", "Status", "Answer committed", "Finished", "Checks marked", "Failure stops", "Lab"], true)]));
    var body = el("tbody");
    sum.rows.forEach(function (r) {
      var seen = r.failures.filter(function (f) { return f.revealed; }).length;
      body.appendChild(el("tr", { "data-module": r.id, "data-status": r.status }, [
        el("th", { scope: "row", text: r.title }),
        el("td", { text: STATUS[r.status] }),
        el("td", { text: r.predictedAt }),
        el("td", { text: r.doneAt }),
        el("td", { text: r.checksTotal ? r.checksMarked + " / " + r.checksTotal : "" }),
        el("td", { text: r.failures.length ? seen + " / " + r.failures.length : "" }),
        el("td", { text: labText(r.lab) })
      ]));
    });
    table.appendChild(body);
    return el("div", { "class": "table-scroll", tabindex: "0", role: "region", "aria-label": "Modules of this course" }, [table]);
  }

  function unknownList(unknown) {
    var box = el("section", { "class": "unknown" });
    box.appendChild(el("h3", { text: "Not in this version of the course" }));
    box.appendChild(reg("p", {
      standard: "These modules are in the progress held here but not in the course as it is now. They were earned on another version. They are kept, and they go into the next file you download.",
      novice: "The progress here includes these modules, but the course no longer has them, or does not have them yet. They come from a different version of the course. They are kept and will be in the next file you save."
    }, "how"));
    box.appendChild(el("ul", { "class": "unknown-list" }, unknown.map(function (u) {
      var bits = [u.title ? u.title + " (" + u.id + ")" : u.id, STATUS[u.status]];
      if (u.predictedAt) bits.push("answer committed " + u.predictedAt);
      if (u.doneAt) bits.push("finished " + u.doneAt);
      u.labs.forEach(function (l) {
        bits.push("lab " + l.id + (l.passed ? " passed" : " not passed") + (l.score !== null ? ", score " + l.score : ""));
      });
      return el("li", { "data-unknown": u.id, text: bits.join(". ") + "." });
    })));
    return box;
  }

  function readFiles(input, each, done) {
    var files = Array.prototype.slice.call(input.files || []);
    var left = files.length;
    if (!left) { done(); return; }
    files.forEach(function (file) {
      var reader = new FileReader();
      reader.onload = function () { each(file.name, String(reader.result)); if (--left === 0) done(); };
      reader.onerror = function () { each(file.name, ""); if (--left === 0) done(); };
      reader.readAsText(file);
    });
  }

  // ---- the reader's own record ----------------------------------------------
  function renderRecord() {
    var progress = P.normalise(readJson(P.STORAGE_KEY)).progress;
    var titles = readJson(TITLES_KEY);

    mount.appendChild(el("div", { "class": "level-control no-print" }));
    mount.appendChild(el("p", { "class": "crumb no-print" }, [el("a", { href: "index.html", text: COURSE.title })]));
    mount.appendChild(el("h1", { text: "Your progress record" }));
    mount.appendChild(reg("p", {
      standard: "The course keeps your progress in this browser only. This page writes it to a small file you can keep, move to another browser or hand to a teacher, reads such a file back in, and prints a summary.",
      novice: "The course remembers what you have done, but only in this browser. Here you can save that memory as a small file, load a saved file back in, and print a summary of it."
    }, "lede"));
    mount.appendChild(recordNote());

    var summary = el("section", { "class": "record-summary" });
    mount.appendChild(summary);

    var nameId = "learner-name";
    var name = el("input", { type: "text", id: nameId, maxlength: "80", autocomplete: "off", "class": "learner-name" });
    name.value = progress.learner || "";
    var live = el("p", { "class": "hint", role: "status", "aria-live": "polite" });

    function drawSummary() {
      clear(summary);
      var sum = P.summarise(COURSE, progress, titles);
      summary.appendChild(el("h2", { text: "Summary" }));
      summary.appendChild(el("dl", { "class": "facts" }, [
        el("dt", { text: "Name" }), el("dd", { "class": "fact-name", text: progress.learner || "Not given" }),
        el("dt", { text: "Date" }), el("dd", { text: new Date().toISOString().slice(0, 10) }),
        el("dt", { text: "Course" }), el("dd", { "class": "fact-course", text: COURSE.title + ", " + courseLine(COURSE, COURSE_HASH) }),
        el("dt", { text: "Modules finished" }), el("dd", { "class": "fact-finished", text: sum.counts.finished + " (the course has " + sum.counts.modules + ")" }),
        el("dt", { text: "Modules in progress" }), el("dd", { text: String(sum.counts.started) }),
        el("dt", { text: "Labs marked passed" }), el("dd", { "class": "fact-labs", text: sum.counts.labsPassed + " (the course has " + sum.counts.labs + ")" }),
        el("dt", { text: "Failure stops revealed" }), el("dd", { text: sum.counts.failuresRevealed + " (the course has " + sum.counts.failures + ")" }),
        el("dt", { text: "Tour questions answered" }), el("dd", { "class": "fact-tour-answers", text: String(P.normaliseTourAnswers(readJson(P.TOUR_ANSWERS_KEY)).list.length) })
      ]));
      summary.appendChild(el("p", { "class": "how print-only", text: "A record of what one browser remembered, not a credential. Lab passes and scores are as the reader entered them." }));
      summary.appendChild(summaryTable(sum));
      if (sum.unknown.length) summary.appendChild(unknownList(sum.unknown));
    }

    function saveName() {
      var v = name.value.trim().slice(0, 80);
      // Read the stored state fresh, so a module page open in another tab is
      // not overwritten with what this page loaded earlier.
      var stored = readJson(P.STORAGE_KEY);
      if (v) stored.learner = v; else delete stored.learner;
      writeJson(P.STORAGE_KEY, stored);
      progress = P.normalise(stored).progress;
      drawSummary();
    }
    name.addEventListener("change", saveName);

    // Keep and print.
    var controls = el("section", { "class": "no-print" });
    mount.appendChild(controls);
    controls.appendChild(el("h2", { text: "Keep it" }));
    controls.appendChild(el("p", { "class": "field" }, [
      el("label", { "for": nameId, text: "Name to put on the record (optional)" }), name
    ]));
    controls.appendChild(reg("p", {
      standard: "The name is stored in this browser and written into the file and the printed summary. It is sent nowhere.",
      novice: "The name stays in this browser. It is written in the file you save and on the page you print. It is not sent anywhere."
    }, "how"));
    var download = el("button", { type: "button", "class": "primary", text: "Download progress file" });
    var print = el("button", { type: "button", text: "Print this summary" });
    controls.appendChild(el("div", { "class": "buttons" }, [download, print]));
    controls.appendChild(live);

    download.addEventListener("click", function () {
      saveName();
      var record = P.exportRecord(COURSE, readJson(P.STORAGE_KEY), {
        now: new Date().toISOString(), titles: titles, tourAnswers: readJson(P.TOUR_ANSWERS_KEY)
      });
      var blob = new Blob([P.serialise(record)], { type: "application/json" });
      var url = URL.createObjectURL(blob);
      var a = el("a", { href: url, download: P.fileName(record) });
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      live.textContent = "Saved " + P.fileName(record) + ". It was earned on course " + courseLine(record.course, record.course.hash) + ".";
    });
    print.addEventListener("click", function () { saveName(); window.print(); });

    // Load a file.
    var load = el("section", { "class": "no-print" });
    mount.appendChild(load);
    load.appendChild(el("h2", { text: "Load a progress file" }));
    load.appendChild(reg("p", {
      standard: "Loading adds the file's progress to what this browser holds. Nothing you did here is undone: an answer committed here stays, and a module, check or lab counts as done if either side says so. On a browser with no progress, the result is exactly what the file held.",
      novice: "Loading a file adds what is in the file to what this browser already remembers. It never removes anything you did here. On a browser that remembers nothing yet, you get exactly what was in the file."
    }, "how"));
    load.appendChild(reg("p", {
      standard: "The file also carries your first answer to each question the twins' tours asked. When you run the twins on your own computer, each one keeps its answers apart; its tour's \"Save my answers\" button writes them to a file you can load here, so the next progress file carries them.",
      novice: "The file also keeps the first answer you gave to each question in the twins' guided tours. If the twins run on your own computer, each twin keeps its answers by itself. Use \"Save my answers\" in a twin's tour, then load that file here, and your next progress file will include them."
    }, "how"));
    var fileId = "progress-file";
    var file = el("input", { type: "file", id: fileId, accept: ".json,application/json" });
    load.appendChild(el("p", { "class": "field" }, [el("label", { "for": fileId, text: "Progress file" }), file]));
    var result = el("div", { "class": "import-result", role: "status", "aria-live": "polite" });
    load.appendChild(result);

    function apply(report) {
      var next = P.applyImport(readJson(P.STORAGE_KEY), titles, report, readJson(P.TOUR_ANSWERS_KEY));
      var ok = writeJson(P.TOUR_ANSWERS_KEY, next.tourAnswers);
      if (report.kind === "tour-answers") {
        drawSummary();
        result.appendChild(el("p", {
          "class": "import-done",
          text: ok ? "Loaded. This browser now holds " + Object.keys(next.tourAnswers).length + " tour answers, and the next progress file carries them." :
            "The browser would not store the answers."
        }));
        return;
      }
      ok = writeJson(P.STORAGE_KEY, next.progress) && ok;
      writeJson(TITLES_KEY, next.titles);
      progress = next.progress;
      titles = next.titles;
      name.value = progress.learner || "";
      drawSummary();
      result.appendChild(el("p", {
        "class": "import-done",
        text: ok ? "Loaded. The summary above now includes this file." :
          "The browser would not store the progress, so it is shown above but will not be kept."
      }));
    }

    function showReport(fileName, report) {
      clear(result);
      result.appendChild(el("h3", { text: fileName }));
      if (!report.ok) {
        report.errors.forEach(function (e) { result.appendChild(el("p", { "class": "import-error", text: e + " Nothing was loaded." })); });
        return;
      }
      if (report.kind === "tour-answers") {
        result.appendChild(el("p", { text: "A twin's saved tour answers, from " + (day(report.exportedAt) || "an unknown date") +
          ": " + report.tourAnswers.length + " answers" + (report.tourAnswersDropped ? ", and " + report.tourAnswersDropped + " entries that could not be read were left out" : "") +
          ". Where this browser already holds an answer to the same question, the earlier one is kept." }));
        apply(report);
        return;
      }
      var who = report.learner ? report.learner + ", exported " : "Exported ";
      result.appendChild(el("p", { text: who + (day(report.exportedAt) || "on an unknown date") + ". It holds progress on " +
        (report.known.length + report.unknown.length) + " modules." }));
      result.appendChild(el("p", {
        "class": "import-course",
        text: report.sameCourse
          ? "It was earned on this version of the course (" + courseLine(report.course, report.course.hash) + ")."
          : "It was earned on a different version of the course (" + courseLine(report.course, report.course.hash) +
            "). This course is " + courseLine(COURSE, COURSE_HASH) + ". Questions may have changed since."
      }));
      if (report.unknown.length) {
        result.appendChild(el("p", { text: "Modules in the file that this course does not have. They are kept and listed under the summary:" }));
        result.appendChild(el("ul", { "class": "import-unknown" }, report.unknown.map(function (u) {
          return el("li", { text: u.title ? u.title + " (" + u.id + ")" : u.id });
        })));
      }
      if (report.dropped.length) {
        result.appendChild(el("p", { text: "Fields the course does not use were left out: " + report.dropped.length + "." }));
      }
      if (report.tourAnswers.length || report.tourAnswersDropped) {
        result.appendChild(el("p", { text: "It carries " + report.tourAnswers.length + " tour answers" +
          (report.tourAnswersDropped ? " (" + report.tourAnswersDropped + " more could not be read and were left out)" : "") + "." }));
      }
      if (report.intact) { apply(report); return; }
      result.appendChild(el("p", {
        "class": "import-error import-tampered",
        text: "This file was changed after it was exported: its fingerprint does not match its contents. It has not been loaded."
      }));
      var anyway = el("button", { type: "button", text: "Load it anyway" });
      anyway.addEventListener("click", function () { anyway.disabled = true; apply(report); });
      result.appendChild(el("div", { "class": "buttons" }, [anyway]));
    }

    file.addEventListener("change", function () {
      readFiles(file, function (fileName, text) { showReport(fileName, P.readRecord(text, COURSE)); }, function () {
        file.value = "";
      });
    });

    mount.appendChild(el("p", { "class": "next-nav no-print" }, [
      el("a", { "class": "next", href: "index.html", text: "Back to the course home" }),
      el("a", { href: "teacher.html", text: "Class table for a teacher" })
    ]));

    drawSummary();
  }

  // ---- the teacher's table ----------------------------------------------------
  function renderTeacher() {
    var loaded = [];   // { fileName, report, sum }
    var rejected = []; // { fileName, reason }

    mount.appendChild(el("div", { "class": "level-control no-print" }));
    mount.appendChild(el("p", { "class": "crumb no-print" }, [el("a", { href: "index.html", text: COURSE.title })]));
    mount.appendChild(el("h1", { text: "Class table" }));
    mount.appendChild(reg("p", {
      standard: "Load the progress files your class sent you and read them as one table. The files are read in this browser; nothing is uploaded and nothing is stored, so the table is gone when you close the page.",
      novice: "Choose the progress files your class gave you, and this page shows them in one table. The files are only read by this browser. They are not sent anywhere and not saved, so the table disappears when you close the page."
    }, "lede"));
    mount.appendChild(recordNote());

    var pick = el("section", { "class": "no-print" });
    mount.appendChild(pick);
    pick.appendChild(el("h2", { text: "Load progress files" }));
    var fileId = "class-files";
    var file = el("input", { type: "file", id: fileId, accept: ".json,application/json", multiple: "multiple" });
    pick.appendChild(el("p", { "class": "field" }, [el("label", { "for": fileId, text: "Progress files (choose several, or add more later)" }), file]));
    var clearBtn = el("button", { type: "button", text: "Clear the table" });
    var print = el("button", { type: "button", text: "Print the table" });
    pick.appendChild(el("div", { "class": "buttons" }, [clearBtn, print]));
    var live = el("p", { "class": "hint", role: "status", "aria-live": "polite" });
    pick.appendChild(live);

    var out = el("section", { "class": "class-out" });
    mount.appendChild(out);

    // ---- Questions: item analysis of the tours' questions (DCI-059) ----------
    var portMap = {}, portOf = {};
    if (S && window.fetch) {
      try {
        window.fetch("../components.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (data) {
          if (!data) return;
          portMap = S.portMapFrom(data);
          Object.keys(portMap).forEach(function (k) { portOf[portMap[k]] = k.split(":")[1]; });
          draw();
        }, function () { /* opened from a file, or not served: ports stay as they are */ });
      } catch (e) { /* no fetch here: ports stay as they are */ }
    }

    function stepHref(q) {
      var hash = "#tour/" + encodeURIComponent(q.stepId);
      var hosted = window.TWIN_HOSTED;
      var m = /^localhost:(\d+)$/.exec(q.twin);
      if (hosted && hosted.byDir && hosted.byDir[q.twin]) return hosted.root + q.twin + "/" + hash;
      if (m) return "http://localhost:" + m[1] + "/" + hash;
      if (portOf[q.twin]) return "http://localhost:" + portOf[q.twin] + "/" + hash;
      return null;
    }

    function percent(x) { return x === null ? "" : x.toFixed(2); }

    function questionsView() {
      var box = el("section", { "class": "questions-view" });
      box.appendChild(el("h2", { text: "Questions" }));
      box.appendChild(reg("p", {
        standard: "Each twin's guided tour asks one question, and a progress file can carry the reader's first answer to each. This view shows questions, not readers: for each question, how many answered, the share who were right with its standard error, how well it separates readers who do well on the other questions from those who do not (r, the point-biserial correlation with the share right on the reader's other questions), and how many picked each choice. It is worked out in this browser from the files loaded above.",
        novice: "Each guided tour in the twins asks the reader one question. A progress file can keep the first answer the reader gave. This view shows questions, not readers. For each question it shows how many people answered, how many got it right, whether the people who did well on other questions also got this one, and how many picked each answer. Nothing leaves this browser."
      }, "how"));
      if (!S) return box;
      var readers = loaded.map(function (item) { return item.report.tourAnswers || []; });
      var result = S.analyse(readers, { portMap: portMap });
      if (!result.questions.length) {
        box.appendChild(el("p", { "class": "how empty", text: "None of the loaded files carries tour answers yet." }));
        return box;
      }
      var flagged = result.questions.filter(function (q) { return q.flags.length; }).length;
      box.appendChild(el("p", { "class": "how", text: result.questions.length + " questions answered across " + result.readers +
        " files; " + flagged + " flagged. A question shows a flag only once " + result.minAnswers +
        " readers have answered it, and a reader enters r only with " + result.minRest + " other answers. Readers chose which tours to take, so a question few took may look easier than it is." }));
      var table = el("table", { "class": "record-table questions-table" });
      table.appendChild(el("caption", { text: "Tour questions, flagged first" }));
      table.appendChild(el("thead", null, [row(["Question", "Answers", "Right (share, error)", "Separation r", "Choices", "What to check"], true)]));
      var body = el("tbody");
      result.questions.forEach(function (q) {
        var href = stepHref(q);
        var where = q.twin + ", " + q.stepId;
        var head = el("th", { scope: "row" }, [
          href ? el("a", { href: href, text: where }) : el("span", { text: where }),
          el("br"), el("span", { text: q.prompt })
        ]);
        var choices = el("ul", { "class": "question-choices" }, q.choices.map(function (c, i) {
          return el("li", { text: c + ": " + q.counts[i] + (i === q.correctChoice ? " (correct)" : "") });
        }));
        var rText = q.r === null ? "not computed" : q.r.toFixed(2);
        rText += " (" + q.restN + " readers" + (q.restLeftOut ? ", " + q.restLeftOut + " left out" : "") + ")";
        var check = q.tooFew ? "Too few answers yet." : q.flags.length ? q.flags.map(function (f) { return S.FLAG_TEXT[f]; }).join(" ") : "";
        body.appendChild(el("tr", { "data-question": q.key, "data-flags": q.flags.join(" ") }, [
          head,
          el("td", { text: String(q.n) }),
          el("td", { text: percent(q.p) + " \u00b1 " + percent(q.se) }),
          el("td", { text: rText }),
          el("td", null, [choices]),
          el("td", { "class": q.flags.length ? "flagged" : null, text: check })
        ]));
      });
      table.appendChild(body);
      box.appendChild(el("div", { "class": "table-scroll", tabindex: "0", role: "region", "aria-label": "Tour questions, flagged first" }, [table]));
      var csv = el("button", { type: "button", "class": "no-print", text: "Download the questions as CSV" });
      csv.addEventListener("click", function () {
        var blob = new Blob([S.toCsv(result)], { type: "text/csv" });
        var url = URL.createObjectURL(blob);
        var a = el("a", { href: url, download: "tour-questions-" + new Date().toISOString().slice(0, 10) + ".csv" });
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      });
      box.appendChild(el("div", { "class": "buttons no-print" }, [csv]));
      return box;
    }

    function draw() {
      clear(out);
      out.appendChild(el("h2", { text: "The class" }));
      out.appendChild(el("p", { "class": "how", text: "This course: " + COURSE.title + ", " + courseLine(COURSE, COURSE_HASH) + "." }));
      if (!loaded.length) {
        out.appendChild(el("p", { "class": "how empty", text: "No files loaded yet." }));
      } else {
        var table = el("table", { "class": "record-table class-table" });
        table.appendChild(el("caption", { text: "One row for each file" }));
        table.appendChild(el("thead", null, [row([
          "Name", "Exported", "Course version", "File check", "Modules finished", "In progress",
          "Labs passed", "Lab scores entered", "Not in this course"
        ], true)]));
        var body = el("tbody");
        loaded.forEach(function (item) {
          var r = item.report, c = item.sum.counts;
          var scores = [];
          item.sum.rows.forEach(function (m) { if (m.lab && m.lab.score !== null) scores.push(m.title + " " + m.lab.score); });
          item.sum.unknown.forEach(function (u) { u.labs.forEach(function (l) { if (l.score !== null) scores.push(u.id + " " + l.score); }); });
          body.appendChild(el("tr", { "data-intact": r.intact ? "yes" : "no", "data-same-course": r.sameCourse ? "yes" : "no" }, [
            el("th", { scope: "row", text: r.learner || item.fileName }),
            el("td", { text: day(r.exportedAt) }),
            el("td", { "class": "cell-course", text: r.sameCourse ? "This version" : "Different: " + courseLine(r.course, r.course.hash) }),
            el("td", { "class": "cell-check" + (r.intact ? "" : " flagged"), text: r.intact ? "Unchanged since export" : "Changed after export" }),
            el("td", { "class": "cell-finished", text: String(c.finished) }),
            el("td", { text: String(c.started) }),
            el("td", { text: String(c.labsPassed) }),
            el("td", { text: scores.join("; ") }),
            el("td", { "class": "cell-unknown", text: item.sum.unknown.map(function (u) {
              return (u.title ? u.title + " (" + u.id + ")" : u.id) + ": " + STATUS[u.status];
            }).join("; ") })
          ]));
        });
        table.appendChild(body);
        out.appendChild(el("div", { "class": "table-scroll", tabindex: "0", role: "region", "aria-label": "One row for each file" }, [table]));

        var grid = el("table", { "class": "record-table class-grid" });
        grid.appendChild(el("caption", { text: "Module by module" }));
        grid.appendChild(el("thead", null, [row(["Module"].concat(loaded.map(function (item) {
          return item.report.learner || item.fileName;
        })), true)]));
        var gbody = el("tbody");
        COURSE.modules.forEach(function (m, i) {
          gbody.appendChild(el("tr", null, [el("th", { scope: "row", text: m.title })].concat(loaded.map(function (item) {
            var s = item.sum.rows[i];
            var text = s.status === "new" ? "" : STATUS[s.status];
            if (s.lab && s.lab.passed) text += (text ? ", " : "") + "lab passed" + (s.lab.score !== null ? " " + s.lab.score : "");
            return el("td", { "class": "cell-" + s.status, text: text });
          }))));
        });
        grid.appendChild(gbody);
        out.appendChild(el("div", { "class": "table-scroll", tabindex: "0", role: "region", "aria-label": "Module by module" }, [grid]));
      }
      out.appendChild(questionsView());
      if (rejected.length) {
        out.appendChild(el("h3", { text: "Files that could not be read" }));
        out.appendChild(el("ul", { "class": "rejected" }, rejected.map(function (x) {
          return el("li", { text: x.fileName + ": " + x.reason });
        })));
      }
    }

    file.addEventListener("change", function () {
      var added = 0, again = 0, bad = 0;
      readFiles(file, function (fileName, text) {
        var report = P.readRecord(text, COURSE);
        if (report.ok && report.kind === "tour-answers") {
          report = { ok: false, errors: ["This is one twin's saved tour answers, not a progress file. Load it on the progress record page, then download the progress file and send that."] };
        }
        if (!report.ok) { rejected.push({ fileName: fileName, reason: report.errors.join(" ") }); bad++; return; }
        var key = P.hashOf(report.record);
        if (loaded.some(function (x) { return x.key === key; })) { again++; return; }
        loaded.push({ key: key, fileName: fileName, report: report, sum: P.summarise(COURSE, report.progress, report.titles) });
        added++;
      }, function () {
        loaded.sort(function (a, b) {
          var x = (a.report.learner || a.fileName).toLowerCase(), y = (b.report.learner || b.fileName).toLowerCase();
          return x < y ? -1 : x > y ? 1 : 0;
        });
        file.value = "";
        live.textContent = "Added " + added + ". Already in the table: " + again + ". Could not be read: " + bad + ".";
        draw();
      });
    });
    clearBtn.addEventListener("click", function () {
      loaded = []; rejected = [];
      live.textContent = "The table is empty.";
      draw();
    });
    print.addEventListener("click", function () { window.print(); });

    mount.appendChild(el("p", { "class": "next-nav no-print" }, [
      el("a", { "class": "next", href: "index.html", text: "Back to the course home" }),
      el("a", { href: "progress.html", text: "Your own progress record" })
    ]));
    draw();
  }

  if (mount.getAttribute("data-page") === "teacher") renderTeacher();
  else renderRecord();
})();
