// What a track skips (DCI-335): the pure part.
//
// A module names the modules whose ideas it builds on (`prereqs`). A track is
// an ordered subset of the course, so a track can leave out a module that a
// later stop builds on. That is allowed by design: prerequisites are ideas,
// and a reader may already hold them. These functions say which ideas a track
// takes for granted, so learn.js can ask the skipped module's own prediction
// question at the moment it matters, and Learn/tests/test_links.py can pin
// the table and refuse a track that teaches an idea after the stop that
// needs it.
//
// Nothing here touches the DOM, storage or the clock: data in, data out, so
// the pages and the tests (under node) run the same code. Plain ES5, like
// learn.js: no build step, works from file://.

(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module && module.exports) module.exports = api;
  if (root) root.LearnPrereqs = api;
})(typeof window !== "undefined" ? window : null, function () {
  "use strict";

  // At most this many questions open a module. More than two turns a short
  // track into a quiz before its first stop.
  var GATE_CAP = 2;

  function index(course) {
    var byId = {}, order = {};
    ((course && course.modules) || []).forEach(function (m, i) { byId[m.id] = m; order[m.id] = i; });
    return { byId: byId, order: order };
  }

  function stepIds(track) {
    return ((track && track.steps) || []).map(function (s) { return s.module; });
  }

  // Each stop's prerequisites that the track does not include, in track
  // order: [{ module, missing: [ids] }], stops with nothing missing left out.
  function skippedPrereqs(course, track) {
    var ix = index(course), ids = stepIds(track), out = [];
    ids.forEach(function (id) {
      var m = ix.byId[id];
      if (!m) return;
      var missing = (m.prereqs || []).filter(function (p) { return ids.indexOf(p) < 0; });
      if (missing.length) out.push({ module: id, missing: missing });
    });
    return out;
  }

  // Each stop's prerequisites that the track includes, but only after the
  // stop itself: the same shape. A sound track returns [].
  function latePrereqs(course, track) {
    var ix = index(course), ids = stepIds(track), out = [];
    ids.forEach(function (id, at) {
      var m = ix.byId[id];
      if (!m) return;
      var late = (m.prereqs || []).filter(function (p) { return ids.indexOf(p) > at; });
      if (late.length) out.push({ module: id, late: late });
    });
    return out;
  }

  // The modules a track skips although a stop builds on them, each once, in
  // course order, with the stops that need it: [{ module, neededBy: [ids] }].
  function assumed(course, track) {
    var ix = index(course), need = {};
    skippedPrereqs(course, track).forEach(function (row) {
      row.missing.forEach(function (p) {
        if (!need[p]) need[p] = [];
        need[p].push(row.module);
      });
    });
    return Object.keys(need)
      .sort(function (a, b) { return ix.order[a] - ix.order[b]; })
      .map(function (p) { return { module: p, neededBy: need[p] }; });
  }

  // How many prerequisite hops lie under a module: 0 for one with none.
  function depth(ix, id, seen) {
    var m = ix.byId[id];
    if (!m || !(m.prereqs || []).length) return 0;
    seen = seen || {};
    if (seen[id]) return 0; // a cycle is the tests' business, not a hang here
    seen[id] = true;
    var best = 0;
    m.prereqs.forEach(function (p) { best = Math.max(best, 1 + depth(ix, p, seen)); });
    seen[id] = false;
    return best;
  }

  // What opens one module under one track: `ask` are the skipped modules
  // whose question is asked, `link` the rest, both in course order.
  //
  // A failures-only or labs-only track asks nothing (its stops have no
  // prediction of their own), so everything is a link. Otherwise at most
  // GATE_CAP questions: the prerequisites closest to the module, which is
  // the deepest in the prerequisite graph, and on a tie the later in course
  // order. A deeper skipped module already rests on the shallower ones.
  function gatesFor(course, track, moduleId) {
    var ix = index(course), ids = stepIds(track), m = ix.byId[moduleId];
    var out = { ask: [], link: [] };
    if (!m || ids.indexOf(moduleId) < 0) return out;
    var missing = (m.prereqs || []).filter(function (p) { return ids.indexOf(p) < 0 && ix.byId[p]; });
    var inCourseOrder = function (a, b) { return ix.order[a] - ix.order[b]; };
    if (track.failuresOnly || track.labsOnly) {
      out.link = missing.slice().sort(inCourseOrder);
      return out;
    }
    var ranked = missing.slice().sort(function (a, b) {
      return (depth(ix, b) - depth(ix, a)) || (ix.order[b] - ix.order[a]);
    });
    out.ask = ranked.slice(0, GATE_CAP).sort(inCourseOrder);
    out.link = ranked.slice(GATE_CAP).sort(inCourseOrder);
    return out;
  }

  // What the reader has shown about a skipped module's idea, from the
  // progress store: "right", "wrong" or "unasked". An answer given at a gate
  // on this track counts; so does the module's own prediction, committed
  // anywhere. A store with no `gates` (every record before DCI-335) means
  // nothing was asked.
  function held(course, progress, trackId, moduleId) {
    var m = index(course).byId[moduleId];
    var g = progress && progress.gates && progress.gates[trackId] && progress.gates[trackId][moduleId];
    if (g && typeof g.right === "boolean") return g.right ? "right" : "wrong";
    var s = progress && progress.modules && progress.modules[moduleId];
    if (m && s && typeof s.predicted === "number") return s.predicted === m.predict.answer ? "right" : "wrong";
    return "unasked";
  }

  return {
    GATE_CAP: GATE_CAP,
    skippedPrereqs: skippedPrereqs,
    latePrereqs: latePrereqs,
    assumed: assumed,
    gatesFor: gatesFor,
    held: held
  };
});
