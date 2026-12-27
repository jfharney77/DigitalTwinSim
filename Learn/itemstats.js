// Item analysis of the twins' tour questions (DCI-059): the pure part.
//
// The teacher page loads a class's progress files. Each file may carry
// `tourAnswers`, the reader's first answer to each tour question they met
// (progress.js cleans them). This file turns those answers into one row per
// question: how many answered (n), the share who were right (difficulty p)
// with its standard error, how well the question separates readers who do
// well on the other questions from those who do not (point-biserial r
// against the rest score), how many picked each choice, and flags that say
// which questions to reread. Nothing here touches the DOM, storage, the
// network or the clock; Learn/tests/test_itemstats.py runs it under node.
//
// It analyses questions, never readers: a row holds counts, not names.
//
// Plain ES5, like progress.js.

(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) module.exports = api;
  if (root) root.LearnItemStats = api;
})(typeof window !== "undefined" ? window : null, function () {
  "use strict";

  var MIN_ANSWERS = 10; // below this a question carries no flag: "too few answers yet"
  var MIN_REST = 5;     // a reader needs this many other answers to enter r

  // Flag ids in the order the table sorts by, with what each tells the author.
  var FLAGS = [
    { id: "wrong-wins", text: "A wrong answer wins; read it as a reader would." },
    { id: "negative-r", text: "Readers who do well elsewhere miss this one." },
    { id: "hard", text: "Hard; check the narration before the question." },
    { id: "easy", text: "Almost everyone gets it; is it asking anything?" }
  ];
  var FLAG_TEXT = {};
  FLAGS.forEach(function (f) { FLAG_TEXT[f.id] = f.text; });

  var has = Object.prototype.hasOwnProperty;

  function keyOf(e) { return e.twin + "/" + e.tourId + "/" + e.stepId + "@" + e.qhash; }

  // components.json -> { "localhost:<frontendPort>": directory }. A port two
  // components share (none today; PowerMax and E3200 did until 2026-12-19) is
  // left out: the name would be a guess, and the raw "localhost:<port>" stays
  // in the table.
  function portMapFrom(components) {
    var list = (components && components.components) || [];
    var seen = {}, out = {};
    list.forEach(function (c) {
      if (!c || typeof c.frontendPort !== "number" || typeof c.directory !== "string") return;
      var k = "localhost:" + c.frontendPort;
      seen[k] = (seen[k] || 0) + 1;
      out[k] = c.directory;
    });
    Object.keys(seen).forEach(function (k) { if (seen[k] > 1) delete out[k]; });
    return out;
  }

  function mean(xs) {
    var t = 0;
    for (var i = 0; i < xs.length; i++) t += xs[i];
    return xs.length ? t / xs.length : 0;
  }

  // Population standard deviation (divide by n): with it the formula below is
  // exactly Pearson's r between the 0/1 item score and the rest score.
  function sd(xs) {
    var m = mean(xs), t = 0;
    for (var i = 0; i < xs.length; i++) t += (xs[i] - m) * (xs[i] - m);
    return xs.length ? Math.sqrt(t / xs.length) : 0;
  }

  function difficulty(correct, n) { return n ? correct / n : null; }
  function standardError(p, n) { return n && p !== null ? Math.sqrt(p * (1 - p) / n) : null; }

  // r = (M1 - M0) / s * sqrt(p (1 - p)), over the pairs { right, rest }.
  // p is the share right among these readers. Null when it cannot be computed
  // (no one, everyone or nobody right, or every rest score the same).
  function pointBiserial(pairs) {
    if (pairs.length < 2) return null;
    var right = [], wrong = [], all = [];
    pairs.forEach(function (x) { (x.right ? right : wrong).push(x.rest); all.push(x.rest); });
    if (!right.length || !wrong.length) return null;
    var s = sd(all);
    if (s === 0) return null;
    var p = right.length / pairs.length;
    return (mean(right) - mean(wrong)) / s * Math.sqrt(p * (1 - p));
  }

  // One reader's answers, one per question: twins named through portMap, and
  // for a question met twice (in development and on the hosted site) the
  // earlier day.
  function readerAnswers(list, portMap) {
    var byKey = {};
    (list || []).forEach(function (e) {
      if (!e || typeof e.twin !== "string") return;
      var twin = portMap && has.call(portMap, e.twin) ? portMap[e.twin] : e.twin;
      var copy = {};
      Object.keys(e).forEach(function (k) { copy[k] = e[k]; });
      copy.twin = twin;
      var k = keyOf(copy);
      if (!has.call(byKey, k) || copy.at < byKey[k].at) byKey[k] = copy;
    });
    return byKey;
  }

  // readers: one array of tour answers per loaded file.
  // opts: { minAnswers, minRest, portMap }.
  function analyse(readers, opts) {
    opts = opts || {};
    var minAnswers = typeof opts.minAnswers === "number" ? opts.minAnswers : MIN_ANSWERS;
    var minRest = typeof opts.minRest === "number" ? opts.minRest : MIN_REST;
    var byReader = (readers || []).map(function (list) { return readerAnswers(list, opts.portMap); });

    var questions = {}, order = [];
    byReader.forEach(function (answers, ri) {
      var keys = Object.keys(answers);
      var got = 0;
      keys.forEach(function (k) { if (answers[k].correct) got++; });
      keys.forEach(function (k) {
        var e = answers[k];
        if (!has.call(questions, k)) {
          questions[k] = {
            key: k, twin: e.twin, tourId: e.tourId, stepId: e.stepId, qhash: e.qhash, prompt: e.prompt,
            choices: (e.choices || []).slice(), correctChoice: e.key, answers: [], restPairs: [], restLeftOut: 0
          };
          order.push(k);
        }
        var q = questions[k];
        q.answers.push(e);
        var others = keys.length - 1;
        if (others >= minRest) {
          q.restPairs.push({ right: !!e.correct, rest: (got - (e.correct ? 1 : 0)) / others, reader: ri });
        } else {
          q.restLeftOut++;
        }
      });
    });

    var rows = order.map(function (k) {
      var q = questions[k];
      var n = q.answers.length, correct = 0;
      var counts = q.choices.map(function () { return 0; });
      q.answers.forEach(function (e) {
        if (e.correct) correct++;
        if (e.choice >= 0 && e.choice < counts.length) counts[e.choice]++;
      });
      var p = difficulty(correct, n);
      var r = pointBiserial(q.restPairs);
      var flags = [];
      var tooFew = n < minAnswers;
      if (!tooFew) {
        var keyCount = q.correctChoice >= 0 ? counts[q.correctChoice] : 0;
        if (counts.some(function (c, i) { return i !== q.correctChoice && c > keyCount; })) flags.push("wrong-wins");
        if (r !== null && r < 0) flags.push("negative-r");
        if (p < 0.30) flags.push("hard");
        if (p > 0.95) flags.push("easy");
      }
      return {
        key: k, twin: q.twin, tourId: q.tourId, stepId: q.stepId, qhash: q.qhash, prompt: q.prompt,
        choices: q.choices, correctChoice: q.correctChoice, n: n, correct: correct, p: p,
        se: standardError(p, n), r: r, restN: q.restPairs.length, restLeftOut: q.restLeftOut,
        counts: counts, flags: flags, tooFew: tooFew
      };
    });

    rows.sort(function (a, b) {
      var x = rank(a), y = rank(b);
      if (x !== y) return x - y;
      if (a.p !== b.p) return a.p - b.p;
      return a.key < b.key ? -1 : a.key > b.key ? 1 : 0;
    });
    return { readers: byReader.length, questions: rows, minAnswers: minAnswers, minRest: minRest };
  }

  // Flagged rows first, by their first flag in FLAGS order; then unflagged
  // rows with enough answers; then rows with too few answers yet.
  function rank(row) {
    if (row.tooFew) return FLAGS.length + 1;
    for (var i = 0; i < FLAGS.length; i++) if (row.flags.indexOf(FLAGS[i].id) >= 0) return i;
    return FLAGS.length;
  }

  function fixed(x, d) { return x === null || x === undefined ? "" : x.toFixed(d); }

  // The table as CSV for the question's author. RFC 4180 quoting.
  function toCsv(result) {
    var head = ["twin", "tour", "step", "prompt", "n", "correct", "p", "se", "r", "readers_in_r", "readers_left_out_of_r",
      "correct_choice", "choice_counts", "flags"];
    var lines = [head.join(",")];
    result.questions.forEach(function (q) {
      var counts = q.choices.map(function (c, i) {
        return (i === q.correctChoice ? "*" : "") + c + " = " + q.counts[i];
      }).join("; ");
      var flags = q.tooFew ? "too few answers yet" : q.flags.map(function (f) { return FLAG_TEXT[f]; }).join(" ");
      lines.push([q.twin, q.tourId, q.stepId, q.prompt, q.n, q.correct, fixed(q.p, 2), fixed(q.se, 2), fixed(q.r, 2),
        q.restN, q.restLeftOut, q.correctChoice >= 0 ? q.choices[q.correctChoice] : "", counts, flags].map(cell).join(","));
    });
    return lines.join("\r\n") + "\r\n";
  }

  function cell(v) {
    var s = String(v === null || v === undefined ? "" : v);
    // A cell a spreadsheet would run as a formula is written as text.
    if (/^[=+\-@\t\r]/.test(s) && !/^-?\d/.test(s)) s = "'" + s;
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  return {
    MIN_ANSWERS: MIN_ANSWERS, MIN_REST: MIN_REST, FLAGS: FLAGS, FLAG_TEXT: FLAG_TEXT,
    keyOf: keyOf, portMapFrom: portMapFrom, difficulty: difficulty, standardError: standardError,
    pointBiserial: pointBiserial, analyse: analyse, toCsv: toCsv
  };
});
