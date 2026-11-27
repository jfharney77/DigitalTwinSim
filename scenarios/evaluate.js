// Pure check of a basket against a brief. No DOM, no storage, no clock: the
// page (shop.js) and the tests (node, via tests/test_scenarios.py) call the
// same function, so the verdict a reader sees is the verdict that is tested.
//
//   evaluate(scenario, catalog, cart) -> result
//
// cart is { twin: quantity }. A basket answers the brief when every need is
// met, the spend is within budget, every limit holds and nothing in it is
// flagged as a mismatch. Trade-offs and items the brief never asked for are
// reported and cost money, but they do not fail the basket on their own.
(function (root) {
  "use strict";

  function evaluate(scenario, catalog, cart) {
    var byTwin = {};
    catalog.forEach(function (p) { byTwin[p.twin] = p; });
    var lines = Object.keys(cart)
      .filter(function (t) { return cart[t] > 0 && byTwin[t]; })
      .map(function (t) {
        // A recurring price is per year and is charged for the brief's term.
        var years = byTwin[t].recurring ? (scenario.termYears || 1) : 1;
        return { twin: t, qty: cart[t], product: byTwin[t], years: years, cost: cart[t] * byTwin[t].price * years };
      });
    var total = lines.reduce(function (s, l) { return s + l.cost; }, 0);

    var asked = {};
    var needs = scenario.needs.map(function (need) {
      var best = null;
      need.options.forEach(function (o) {
        asked[o.twin] = true;
        var have = cart[o.twin] || 0;
        var ratio = Math.min(1, have / o.qty);
        if (!best || ratio > best.ratio) best = { twin: o.twin, have: have, want: o.qty, ratio: ratio };
      });
      return { id: need.id, met: best.ratio >= 1, twin: best.twin, have: best.have, want: best.want };
    });

    var limits = (scenario.limits || []).map(function (limit) {
      if (limit.kind === "powerKw") {
        var kw = lines.reduce(function (s, l) { return s + l.qty * (l.product.kw || 0); }, 0);
        kw = Math.round(kw * 10) / 10;
        return { id: limit.id, kind: limit.kind, ok: kw <= limit.max, value: kw, max: limit.max, offenders: [] };
      }
      if (limit.kind === "noLiquid") {
        var wet = lines.filter(function (l) { return l.product.liquid; }).map(function (l) { return l.twin; });
        return { id: limit.id, kind: limit.kind, ok: wet.length === 0, value: wet.length, max: 0, offenders: wet };
      }
      throw new Error("unknown limit kind: " + limit.kind);
    });

    var flags = [], unasked = [];
    lines.forEach(function (l) {
      var f = (scenario.flags || {})[l.twin];
      if (f) flags.push({ twin: l.twin, kind: f.kind, why: f.why, cost: l.cost });
      else if (!asked[l.twin]) unasked.push({ twin: l.twin, cost: l.cost });
    });

    var overBudget = total > scenario.budget;
    var pass =
      needs.every(function (n) { return n.met; }) &&
      !overBudget &&
      limits.every(function (l) { return l.ok; }) &&
      !flags.some(function (f) { return f.kind === "mismatch"; });

    return {
      lines: lines, total: total, budget: scenario.budget, overBudget: overBudget,
      needs: needs, limits: limits, flags: flags, unasked: unasked,
      empty: lines.length === 0, pass: pass,
    };
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { evaluate: evaluate };
  else root.evaluateBasket = evaluate;
})(typeof window !== "undefined" ? window : this);
