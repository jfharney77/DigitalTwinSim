// Portable progress for the Learn course: the pure part.
//
// The course keeps a reader's progress in localStorage under STORAGE_KEY
// (learn.js writes it). This file turns that state into a small JSON record a
// reader can download, carry to another browser, print, or hand to a teacher,
// and turns such a record back into state. Nothing here touches the DOM, the
// network, storage or the clock: every function is data in, data out, so the
// pages (progress-page.js) and the tests (Learn/tests/test_progress.py, under
// node) run the same code.
//
// A record carries two fingerprints:
//   - course.hash   SHA-256 of the canonical JSON of window.COURSE, so a
//                   summary can say which version of the course it was earned
//                   on. Whitespace and key order in course.js do not change it.
//   - contentHash   SHA-256 of the canonical JSON of the record without this
//                   field. It shows that a file was changed after it was
//                   exported. It is not a signature: there is no key, and
//                   anyone can recompute it. The record is a record, not a
//                   credential, and the pages say so.
//
// Plain ES5, like learn.js: no build step, works from file://.

(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) module.exports = api;
  if (root) root.LearnProgress = api;
})(typeof window !== "undefined" ? window : null, function () {
  "use strict";

  var FORMAT = "learn-progress";
  // 2 (DCI-059): a record may carry `tourAnswers`, each reader's first answer
  // to the twins' tour questions. A format-1 file reads exactly as before.
  var FORMAT_VERSION = 2;
  var STORAGE_KEY = "learn-progress-v1"; // the key learn.js reads and writes
  // The twins' TourPlayer keeps first answers here (packages/twin-ui/src/
  // components/tour/tourAnswers.ts). On the hosted site the twins and the
  // course share one origin, so the export reads them directly; in
  // development a twin's "Save my answers" file is imported instead.
  var TOUR_ANSWERS_KEY = "twinsim-tour-answers-v1";
  var TOUR_FORMAT = "twinsim-tour-answers";
  var MAX_TOUR_ANSWERS = 2000;
  var MAX_BYTES = 2 * 1024 * 1024;       // a real record is a few kilobytes

  var has = Object.prototype.hasOwnProperty;
  function isObject(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
  function keysOf(o) { return Object.keys(o).sort(); }

  // ---- SHA-256 over the UTF-8 bytes of a string ---------------------------
  function utf8(str) {
    var out = [], i, c, d;
    for (i = 0; i < str.length; i++) {
      c = str.charCodeAt(i);
      if (c >= 0xd800 && c <= 0xdbff && i + 1 < str.length) {
        d = str.charCodeAt(i + 1);
        if (d >= 0xdc00 && d <= 0xdfff) { c = 0x10000 + ((c - 0xd800) << 10) + (d - 0xdc00); i++; }
      }
      if (c >= 0xd800 && c <= 0xdfff) c = 0xfffd; // a lone surrogate, as TextEncoder does
      if (c < 0x80) out.push(c);
      else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 63));
      else if (c < 0x10000) out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
      else out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    }
    return out;
  }

  var K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
  ];

  function sha256Hex(str) {
    var bytes = utf8(str);
    var bits = bytes.length * 8;
    bytes.push(0x80);
    while (bytes.length % 64 !== 56) bytes.push(0);
    var hi = Math.floor(bits / 4294967296), lo = bits >>> 0;
    bytes.push((hi >>> 24) & 255, (hi >>> 16) & 255, (hi >>> 8) & 255, hi & 255,
               (lo >>> 24) & 255, (lo >>> 16) & 255, (lo >>> 8) & 255, lo & 255);
    var h = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
    var w = new Array(64);
    function rotr(x, n) { return (x >>> n) | (x << (32 - n)); }
    for (var off = 0; off < bytes.length; off += 64) {
      var i;
      for (i = 0; i < 16; i++) {
        w[i] = (bytes[off + 4 * i] << 24) | (bytes[off + 4 * i + 1] << 16) |
               (bytes[off + 4 * i + 2] << 8) | bytes[off + 4 * i + 3];
      }
      for (i = 16; i < 64; i++) {
        var s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
        var s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
        w[i] = (w[i - 16] + s0 + w[i - 7] + s1) | 0;
      }
      var a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], hh = h[7];
      for (i = 0; i < 64; i++) {
        var S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
        var ch = (e & f) ^ (~e & g);
        var t1 = (hh + S1 + ch + K[i] + w[i]) | 0;
        var S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
        var maj = (a & b) ^ (a & c) ^ (b & c);
        var t2 = (S0 + maj) | 0;
        hh = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
      }
      h[0] = (h[0] + a) | 0; h[1] = (h[1] + b) | 0; h[2] = (h[2] + c) | 0; h[3] = (h[3] + d) | 0;
      h[4] = (h[4] + e) | 0; h[5] = (h[5] + f) | 0; h[6] = (h[6] + g) | 0; h[7] = (h[7] + hh) | 0;
    }
    var hex = "";
    for (var j = 0; j < 8; j++) hex += ("00000000" + (h[j] >>> 0).toString(16)).slice(-8);
    return hex;
  }

  // ---- canonical JSON: sorted keys, no whitespace --------------------------
  function canonical(value) {
    if (Array.isArray(value)) {
      return "[" + value.map(function (v) { return v === undefined ? "null" : canonical(v); }).join(",") + "]";
    }
    if (isObject(value)) {
      var parts = [];
      keysOf(value).forEach(function (k) {
        if (value[k] === undefined) return;
        parts.push(JSON.stringify(k) + ":" + canonical(value[k]));
      });
      return "{" + parts.join(",") + "}";
    }
    return JSON.stringify(value === undefined ? null : value);
  }

  function hashOf(value) { return "sha256:" + sha256Hex(canonical(value)); }
  function courseHash(course) { return hashOf(course); }
  // The first twelve hex digits: enough to tell two versions apart on paper.
  function shortHash(hash) { return String(hash || "").replace(/^sha256:/, "").slice(0, 12); }

  // ---- the state learn.js keeps, cleaned of anything else -------------------
  var ID = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/;
  var DATE = /^\d{4}-\d{2}-\d{2}$/;
  var UNSAFE = { "__proto__": 1, "constructor": 1, "prototype": 1 };
  function safeId(k) { return ID.test(k) && !UNSAFE[k]; }

  // Each cleaner copies the fields the course writes, when they have the type
  // the course writes them with, and records the path of anything it left out.
  function cleanAnswer(src, path, dropped) {
    var out = {};
    keysOf(src).forEach(function (k) {
      var v = src[k];
      if (k === "predicted" && typeof v === "number" && v >= 0 && v < 100 && Math.floor(v) === v) out.predicted = v;
      else if (k === "revealed" && typeof v === "boolean") out.revealed = v;
      else dropped.push(path + "." + k);
    });
    return out;
  }

  function cleanLab(src, path, dropped) {
    var out = {};
    keysOf(src).forEach(function (k) {
      var v = src[k];
      if ((k === "attempted" || k === "passed") && typeof v === "boolean") out[k] = v;
      else if (k === "score" && typeof v === "number" && v >= 0 && v <= 100) out.score = v;
      else if (k === "at" && typeof v === "string" && DATE.test(v)) out.at = v;
      else dropped.push(path + "." + k);
    });
    return out;
  }

  function cleanModule(src, path, dropped) {
    var out = {};
    keysOf(src).forEach(function (k) {
      var v = src[k], p = path + "." + k;
      if (k === "predicted" && typeof v === "number" && v >= 0 && v < 100 && Math.floor(v) === v) out.predicted = v;
      else if ((k === "revealed" || k === "done") && typeof v === "boolean") out[k] = v;
      else if ((k === "at" || k === "doneAt") && typeof v === "string" && DATE.test(v)) out[k] = v;
      else if (k === "checks" && isObject(v)) {
        out.checks = {};
        keysOf(v).forEach(function (i) {
          if (/^\d{1,3}$/.test(i) && (v[i] === "got" || v[i] === "missed")) out.checks[i] = v[i];
          else dropped.push(p + "." + i);
        });
      } else if (k === "failures" && isObject(v)) {
        out.failures = {};
        keysOf(v).forEach(function (s) {
          if (safeId(s) && isObject(v[s])) out.failures[s] = cleanAnswer(v[s], p + "." + s, dropped);
          else dropped.push(p + "." + s);
        });
      } else if (k === "labs" && isObject(v)) {
        out.labs = {};
        keysOf(v).forEach(function (l) {
          if (safeId(l) && isObject(v[l])) out.labs[l] = cleanLab(v[l], p + "." + l, dropped);
          else dropped.push(p + "." + l);
        });
      } else dropped.push(p);
    });
    return out;
  }

  // Returns { progress, dropped }. `progress` holds only what the course
  // itself writes; `dropped` names every field that was left out.
  function normalise(raw) {
    var dropped = [];
    var out = {};
    if (!isObject(raw)) return { progress: out, dropped: dropped };
    keysOf(raw).forEach(function (k) {
      var v = raw[k];
      if (k === "track" && typeof v === "string" && safeId(v)) out.track = v;
      else if (k === "learner" && typeof v === "string") { if (v.trim()) out.learner = v.trim().slice(0, 80); }
      else if (k === "modules" && isObject(v)) {
        out.modules = {};
        keysOf(v).forEach(function (id) {
          if (safeId(id) && isObject(v[id])) out.modules[id] = cleanModule(v[id], "modules." + id, dropped);
          else dropped.push("modules." + id);
        });
      } else if (k === "gates" && isObject(v)) {
        // DCI-335: a reader's answer to a skipped module's question, by track.
        out.gates = {};
        keysOf(v).forEach(function (t) {
          if (!(safeId(t) && isObject(v[t]))) { dropped.push("gates." + t); return; }
          out.gates[t] = {};
          keysOf(v[t]).forEach(function (id) {
            var g = v[t][id], p = "gates." + t + "." + id;
            if (safeId(id) && isObject(g) && isIndex(g.predicted, 0) && typeof g.right === "boolean") {
              out.gates[t][id] = { predicted: g.predicted, right: g.right };
              keysOf(g).forEach(function (f) { if (f !== "predicted" && f !== "right") dropped.push(p + "." + f); });
            } else dropped.push(p);
          });
        });
      } else dropped.push(k);
    });
    return { progress: out, dropped: dropped };
  }

  // ---- tour answers (DCI-059) -------------------------------------------------
  // One entry per question a reader answered in a twin's tour: which twin,
  // tour, step and question (qhash: a hash of the prompt and choices), the
  // choice, whether it was right, the day, and the question's own text so the
  // teacher page can name it. No name and nothing the reader typed.
  var TWIN = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$/;
  var QHASH = /^[0-9a-f]{8}$/;
  function isIndex(v, lo) { return typeof v === "number" && Math.floor(v) === v && v >= lo && v < 100; }
  function shortText(v, n) { return typeof v === "string" && v.length <= n; }

  function tourAnswerKey(e) { return e.twin + "/" + e.tourId + "/" + e.stepId + "@" + e.qhash; }

  // A clean copy of one entry, or null when any field is missing or not the
  // type the tour player writes. Extra fields are left out.
  function cleanTourAnswer(e) {
    if (!isObject(e)) return null;
    if (!(typeof e.twin === "string" && TWIN.test(e.twin) && !UNSAFE[e.twin])) return null;
    if (!(typeof e.tourId === "string" && safeId(e.tourId) && typeof e.stepId === "string" && safeId(e.stepId))) return null;
    if (!(typeof e.qhash === "string" && QHASH.test(e.qhash))) return null;
    if (!isIndex(e.choice, 0) || typeof e.correct !== "boolean" || !isIndex(e.key, -1)) return null;
    if (!(typeof e.at === "string" && DATE.test(e.at))) return null;
    if (!shortText(e.prompt, 1000) || !Array.isArray(e.choices) || e.choices.length < 1 || e.choices.length > 12) return null;
    for (var i = 0; i < e.choices.length; i++) if (!shortText(e.choices[i], 500)) return null;
    if (e.choice >= e.choices.length || e.key >= e.choices.length) return null;
    if (e.correct !== (e.choice === e.key)) return null;
    return {
      twin: e.twin, tourId: e.tourId, stepId: e.stepId, qhash: e.qhash, choice: e.choice, correct: e.correct,
      at: e.at, prompt: e.prompt, choices: e.choices.slice(), key: e.key
    };
  }

  // Accepts the array a file carries or the map the twins store (key -> entry).
  // Returns { list, dropped }: clean entries sorted by key, one per key, the
  // earliest day kept (the first answer is the one measured; on a tie the
  // one met first stays), and how many entries were left out as malformed.
  function normaliseTourAnswers(raw) {
    var items = Array.isArray(raw) ? raw : isObject(raw) ? keysOf(raw).map(function (k) { return raw[k]; }) : [];
    var byKey = {}, dropped = 0;
    items.slice(0, MAX_TOUR_ANSWERS).forEach(function (item) {
      var e = cleanTourAnswer(item);
      if (!e) { dropped++; return; }
      var k = tourAnswerKey(e);
      if (!has.call(byKey, k) || e.at < byKey[k].at) byKey[k] = e;
    });
    dropped += Math.max(0, items.length - MAX_TOUR_ANSWERS);
    return { list: keysOf(byKey).map(function (k) { return byKey[k]; }), dropped: dropped };
  }

  // What the twins store: the same entries as a map by key.
  function tourAnswerMap(list) {
    var out = {};
    normaliseTourAnswers(list).list.forEach(function (e) { out[tourAnswerKey(e)] = e; });
    return out;
  }

  // Both sides' entries, one per key, the earlier day kept; on the same day
  // the local one stays.
  function mergeTourAnswers(local, incoming) {
    var a = normaliseTourAnswers(local).list, b = normaliseTourAnswers(incoming).list;
    return normaliseTourAnswers(a.concat(b)).list;
  }

  function courseIndex(course) {
    var byId = {};
    ((course && course.modules) || []).forEach(function (m) { byId[m.id] = m; });
    return byId;
  }

  // ---- export ---------------------------------------------------------------
  // opts.now is an ISO timestamp supplied by the caller (the page reads the
  // clock; this file does not). opts.learner is an optional display name.
  function exportRecord(course, progress, opts) {
    opts = opts || {};
    var clean = normalise(progress).progress;
    var learner = typeof opts.learner === "string" ? opts.learner.trim().slice(0, 80) : (clean.learner || "");
    delete clean.learner;
    var byId = courseIndex(course);
    var titles = {};
    keysOf(clean.modules || {}).forEach(function (id) {
      if (byId[id]) titles[id] = byId[id].title;
    });
    // Titles this browser was given by an earlier import, for modules the
    // course no longer has: keep them, so the record can still name them.
    if (isObject(opts.titles)) {
      keysOf(opts.titles).forEach(function (id) {
        if (!titles[id] && clean.modules && has.call(clean.modules, id) && typeof opts.titles[id] === "string") {
          titles[id] = opts.titles[id].slice(0, 200);
        }
      });
    }
    var record = {
      format: FORMAT,
      formatVersion: FORMAT_VERSION,
      exportedAt: String(opts.now || ""),
      learner: learner,
      course: {
        title: String((course && course.title) || ""),
        version: course && typeof course.version === "number" ? course.version : null,
        hash: courseHash(course),
        moduleCount: ((course && course.modules) || []).length
      },
      titles: titles,
      progress: clean
    };
    // Optional: a reader who never answered a tour question exports the same
    // fields a format-1 record had.
    var answers = normaliseTourAnswers(opts.tourAnswers).list;
    if (answers.length) record.tourAnswers = answers;
    record.contentHash = hashOf(record);
    return record;
  }

  function serialise(record) { return JSON.stringify(record, null, 1) + "\n"; }

  function fileName(record) {
    var who = String(record.learner || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);
    var day = String(record.exportedAt || "").slice(0, 10);
    return "learn-progress" + (who ? "-" + who : "") + (DATE.test(day) ? "-" + day : "") + ".json";
  }

  // ---- import ---------------------------------------------------------------
  // Reads a record's text against the course in front of the reader.
  //   ok            the file is a progress record this code can read
  //   errors        why not, when it is not
  //   intact        its content hash matches its content
  //   sameCourse    it was exported from this exact course version
  //   unknown       modules it holds that this course does not have: kept,
  //                 never dropped, and listed for the reader
  //   dropped       fields the course does not write, left out of `progress`
  //   tourAnswers   the tour answers it carries (format 2), cleaned
  //   kind          "progress", or "tour-answers" for a twin's "Save my
  //                 answers" file, which carries answers and no progress
  function readRecord(text, course) {
    var report = {
      ok: false, errors: [], intact: false, sameCourse: false, record: null, progress: {},
      learner: "", exportedAt: "", course: null, titles: {}, unknown: [], known: [], dropped: [],
      kind: "progress", tourAnswers: [], tourAnswersDropped: 0
    };
    if (typeof text !== "string" || !text.trim()) { report.errors.push("The file is empty."); return report; }
    if (text.length > MAX_BYTES) { report.errors.push("The file is too large to be a progress record."); return report; }
    var data;
    try { data = JSON.parse(text); } catch (e) { report.errors.push("The file is not valid JSON."); return report; }
    if (isObject(data) && data.format === TOUR_FORMAT) return readTourAnswersFile(data, report);
    if (!isObject(data) || data.format !== FORMAT) {
      report.errors.push("This is not a Learn progress file.");
      return report;
    }
    if (typeof data.formatVersion !== "number" || data.formatVersion < 1) {
      report.errors.push("The file does not say which format version it is.");
      return report;
    }
    if (data.formatVersion > FORMAT_VERSION) {
      report.errors.push("The file was made by a newer version of these pages (format " + data.formatVersion + ").");
      return report;
    }
    if (!isObject(data.progress)) { report.errors.push("The file holds no progress."); return report; }

    var claimed = data.contentHash;
    var body = {};
    Object.keys(data).forEach(function (k) { if (k !== "contentHash") body[k] = data[k]; });
    report.intact = typeof claimed === "string" && claimed === hashOf(body);

    var clean = normalise(data.progress);
    report.progress = clean.progress;
    report.dropped = clean.dropped;
    report.record = data;
    report.learner = typeof data.learner === "string" ? data.learner.trim().slice(0, 80) : "";
    report.exportedAt = typeof data.exportedAt === "string" ? data.exportedAt.slice(0, 40) : "";
    var c = isObject(data.course) ? data.course : {};
    report.course = {
      title: typeof c.title === "string" ? c.title.slice(0, 200) : "",
      version: typeof c.version === "number" ? c.version : null,
      hash: typeof c.hash === "string" ? c.hash.slice(0, 80) : "",
      moduleCount: typeof c.moduleCount === "number" ? c.moduleCount : null
    };
    report.sameCourse = !!course && report.course.hash === courseHash(course);
    if (isObject(data.titles)) {
      keysOf(data.titles).forEach(function (id) {
        if (safeId(id) && typeof data.titles[id] === "string") report.titles[id] = data.titles[id].slice(0, 200);
      });
    }
    var byId = courseIndex(course);
    keysOf(report.progress.modules || {}).forEach(function (id) {
      if (byId[id]) report.known.push(id);
      else report.unknown.push({ id: id, title: report.titles[id] || "" });
    });
    if (has.call(data, "tourAnswers")) {
      var t = normaliseTourAnswers(data.tourAnswers);
      report.tourAnswers = t.list;
      report.tourAnswersDropped = t.dropped;
    }
    report.ok = true;
    return report;
  }

  // A twin's "Save my answers" file (development only, where each twin is its
  // own origin). It has no fingerprint and no progress: only answers.
  function readTourAnswersFile(data, report) {
    report.kind = "tour-answers";
    if (typeof data.formatVersion !== "number" || data.formatVersion !== 1) {
      report.errors.push("This tour answers file is a format these pages do not read.");
      return report;
    }
    if (!Array.isArray(data.tourAnswers)) { report.errors.push("The file holds no tour answers."); return report; }
    var t = normaliseTourAnswers(data.tourAnswers);
    report.tourAnswers = t.list;
    report.tourAnswersDropped = t.dropped;
    report.record = data;
    report.exportedAt = typeof data.savedAt === "string" ? data.savedAt.slice(0, 40) : "";
    report.ok = true;
    return report;
  }

  // ---- merge ----------------------------------------------------------------
  // Adds an imported record to what this browser already holds. Nothing the
  // reader did here is undone: an answer already committed here stays, a
  // mark already made here stays, and "revealed", "passed" and "done" are
  // true if either side says so. On an empty browser the result is the
  // imported progress, unchanged.
  function first(a, b) { return a !== undefined ? a : b; }
  function either(out, k, a, b) {
    if (a[k] !== undefined || b[k] !== undefined) out[k] = !!(a[k] || b[k]);
  }
  function put(out, k, v) { if (v !== undefined) out[k] = v; }

  function mergeMaps(a, b, each) {
    if (a === undefined && b === undefined) return undefined;
    a = a || {}; b = b || {};
    var out = {};
    keysOf(a).concat(keysOf(b)).forEach(function (k) {
      if (has.call(out, k) || !safeId(k)) return;
      out[k] = each(has.call(a, k) ? a[k] : undefined, has.call(b, k) ? b[k] : undefined);
    });
    return out;
  }

  function mergeAnswer(a, b) {
    a = a || {}; b = b || {};
    var out = {};
    put(out, "predicted", first(a.predicted, b.predicted));
    either(out, "revealed", a, b);
    return out;
  }

  function mergeLab(a, b) {
    a = a || {}; b = b || {};
    var out = {};
    either(out, "attempted", a, b);
    either(out, "passed", a, b);
    if (a.score !== undefined || b.score !== undefined) {
      out.score = Math.max(a.score === undefined ? -1 : a.score, b.score === undefined ? -1 : b.score);
    }
    put(out, "at", first(a.at, b.at));
    return out;
  }

  function mergeModule(a, b) {
    a = a || {}; b = b || {};
    var out = {};
    put(out, "predicted", first(a.predicted, b.predicted));
    either(out, "revealed", a, b);
    put(out, "at", first(a.at, b.at));
    either(out, "done", a, b);
    put(out, "doneAt", first(a.doneAt, b.doneAt));
    put(out, "checks", mergeMaps(a.checks, b.checks, first));
    put(out, "failures", mergeMaps(a.failures, b.failures, mergeAnswer));
    put(out, "labs", mergeMaps(a.labs, b.labs, mergeLab));
    return out;
  }

  function merge(local, incoming) {
    var a = normalise(local).progress, b = normalise(incoming).progress;
    var out = {};
    put(out, "track", first(a.track, b.track));
    put(out, "learner", first(a.learner, b.learner));
    put(out, "modules", mergeMaps(a.modules, b.modules, mergeModule));
    // A gate answered here stays as answered here; one only the file holds is added.
    put(out, "gates", mergeMaps(a.gates, b.gates, function (x, y) { return mergeMaps(x, y, first); }));
    return out;
  }

  // What the browser should hold after an import: the merged progress, the
  // record's name when this browser has none, and the titles of modules the
  // course no longer has (kept beside the progress so they can be listed and
  // exported again). `report` is what readRecord returned.
  // `localTourAnswers` is what the twins stored in this browser (a map or a
  // list); the result's `tourAnswers` is the merged map to store back.
  function applyImport(local, localTitles, report, localTourAnswers) {
    var incoming = normalise(report.progress).progress;
    if (report.learner) incoming.learner = report.learner;
    var titles = {};
    if (isObject(localTitles)) {
      keysOf(localTitles).forEach(function (id) {
        if (safeId(id) && typeof localTitles[id] === "string") titles[id] = localTitles[id];
      });
    }
    (report.unknown || []).forEach(function (u) { if (u.title && !titles[u.id]) titles[u.id] = u.title; });
    return {
      progress: merge(local, incoming), titles: titles,
      tourAnswers: tourAnswerMap(mergeTourAnswers(localTourAnswers, report.tourAnswers))
    };
  }

  function sameState(a, b) {
    return canonical(normalise(a).progress) === canonical(normalise(b).progress);
  }

  // ---- summary ----------------------------------------------------------------
  // What the printable page and the teacher's table show. A module of this
  // course is finished when its answer is revealed and every check is marked,
  // the rule the course home uses for the whole course. A module the course
  // does not have is reported from the record's own "done" flag.
  function summarise(course, progress, titles) {
    var state = normalise(progress).progress;
    var mods = state.modules || {};
    titles = titles || {};
    var rows = [], unknown = [];
    var counts = { modules: 0, finished: 0, started: 0, labs: 0, labsPassed: 0, failures: 0, failuresRevealed: 0 };
    var byId = courseIndex(course);

    ((course && course.modules) || []).forEach(function (m) {
      var s = has.call(mods, m.id) ? mods[m.id] : {};
      var checks = s.checks || {};
      var total = (m.checks || []).length, marked = 0, got = 0;
      for (var i = 0; i < total; i++) {
        if (checks[i]) marked++;
        if (checks[i] === "got") got++;
      }
      var stops = (m.failures || []).map(function (f) {
        var fs = (s.failures && has.call(s.failures, f.scenario) && s.failures[f.scenario]) || {};
        counts.failures++;
        if (fs.revealed) counts.failuresRevealed++;
        return { scenario: f.scenario, revealed: !!fs.revealed, predicted: fs.predicted !== undefined };
      });
      var lab = null;
      if (m.lab) {
        var ls = (s.labs && has.call(s.labs, m.lab.id) && s.labs[m.lab.id]) || {};
        lab = {
          id: m.lab.id,
          title: typeof m.lab.title === "string" ? m.lab.title : (m.lab.title && m.lab.title.standard) || m.lab.id,
          attempted: !!(ls.attempted || ls.passed), passed: !!ls.passed,
          score: ls.score === undefined ? null : ls.score, at: ls.at || ""
        };
        counts.labs++;
        if (lab.passed) counts.labsPassed++;
      }
      var finished = !!s.revealed && marked === total;
      var touched = s.predicted !== undefined || !!s.revealed || marked > 0 ||
        stops.some(function (f) { return f.predicted || f.revealed; }) || !!(lab && lab.attempted);
      var status = finished ? "done" : touched ? "started" : "new";
      counts.modules++;
      if (finished) counts.finished++;
      else if (touched) counts.started++;
      rows.push({
        id: m.id, title: m.title, status: status, predictedAt: s.at || "", doneAt: finished ? (s.doneAt || "") : "",
        checksTotal: total, checksMarked: marked, checksGot: got, failures: stops, lab: lab
      });
    });

    keysOf(mods).forEach(function (id) {
      if (byId[id]) return;
      var s = mods[id];
      var labs = keysOf(s.labs || {}).map(function (l) {
        var ls = s.labs[l];
        return { id: l, passed: !!ls.passed, score: ls.score === undefined ? null : ls.score, at: ls.at || "" };
      });
      unknown.push({
        id: id, title: titles[id] || "",
        status: s.done ? "done" : (s.predicted !== undefined || s.revealed) ? "started" : "new",
        predictedAt: s.at || "", doneAt: s.doneAt || "",
        checksMarked: keysOf(s.checks || {}).length, labs: labs
      });
    });

    return { rows: rows, unknown: unknown, counts: counts };
  }

  return {
    FORMAT: FORMAT, FORMAT_VERSION: FORMAT_VERSION, STORAGE_KEY: STORAGE_KEY,
    sha256Hex: sha256Hex, canonical: canonical, hashOf: hashOf, courseHash: courseHash, shortHash: shortHash,
    TOUR_ANSWERS_KEY: TOUR_ANSWERS_KEY, TOUR_FORMAT: TOUR_FORMAT,
    tourAnswerKey: tourAnswerKey, normaliseTourAnswers: normaliseTourAnswers, tourAnswerMap: tourAnswerMap,
    mergeTourAnswers: mergeTourAnswers,
    normalise: normalise, exportRecord: exportRecord, serialise: serialise, fileName: fileName,
    readRecord: readRecord, merge: merge, applyImport: applyImport, sameState: sameState, summarise: summarise
  };
});
