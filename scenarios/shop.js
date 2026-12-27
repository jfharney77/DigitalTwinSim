// Renders the scenarios gallery and each buying page from data.js (the
// briefs), catalog.js (the products, generated) and evaluate.js (the check).
//
// Everything is drawn synchronously, before CustomerSetup/shared/setup.js
// runs: that script wires the liveness chips and the reading-level control on
// DOMContentLoaded, so the links and the control must already exist. For the
// same reason the catalog is drawn once and never redrawn — a basket change
// only touches the quantities, the needs list and the basket panel.
(function () {
  "use strict";

  var DATA = window.SCENARIO_DATA.scenarios;
  var CATALOG = window.SCENARIO_CATALOG;
  var evaluate = window.evaluateBasket;
  var BY_TWIN = {};
  CATALOG.forEach(function (p) { BY_TWIN[p.twin] = p; });

  var FAMILY_ORDER = ["server", "rack", "edge", "facility", "storage", "network",
    "platform", "management", "resilience", "client"];
  var FAMILY_LABEL = {
    server: "Servers", rack: "Racks", edge: "Edge", facility: "Facility", storage: "Storage",
    network: "Networking", platform: "Platforms", management: "Management",
    resilience: "Resilience", client: "Client devices",
  };

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function money(n) { return "$" + Math.round(n).toLocaleString("en-US"); }
  function twinUrl(p, hash) { return "http://localhost:" + p.port + "/" + (hash || ""); }

  function loadCart(id) {
    try {
      var raw = JSON.parse(window.localStorage.getItem("scenario-cart-" + id) || "{}");
      var cart = {};
      Object.keys(raw).forEach(function (t) {
        var n = Math.floor(Number(raw[t]));
        if (BY_TWIN[t] && n > 0) cart[t] = Math.min(n, 999);
      });
      return cart;
    } catch (e) { return {}; }
  }
  function saveCart(id, cart) {
    try { window.localStorage.setItem("scenario-cart-" + id, JSON.stringify(cart)); } catch (e) { /* fine */ }
  }

  var NOTE =
    '<div class="note">The organisations on these pages are invented, and every price, budget, ' +
    "quantity and power figure is illustrative: round numbers chosen so the trade-offs are real, " +
    "not vendor list prices. What each product does is its twin's claim, and each need links to the " +
    "tour beat that makes it.</div>";

  // ---- gallery ---------------------------------------------------------------
  function renderHome(main) {
    var cards = DATA.map(function (s) {
      var cart = loadCart(s.id);
      var r = evaluate(s, CATALOG, cart);
      var state = r.empty ? "" :
        '<span class="basket-state ' + (r.pass ? "ok" : "open") + '">' +
        (r.pass ? "Your basket answers the brief" : "Basket started: " + money(r.total)) + "</span>";
      return '<a class="card scenario-card" href="scenario.html?id=' + esc(s.id) + '">' +
        "<h2>" + esc(s.title) + "</h2>" +
        '<p class="buyer">' + esc(s.buyer) + "</p>" +
        '<p class="one-idea">' + esc(s.oneLine) + "</p>" +
        '<p class="card-meta">Budget ' + money(s.budget) + " · " + s.needs.length + " needs" +
        (s.limits.length ? " · " + s.limits.length + " site limits" : "") + "</p>" +
        state + "</a>";
    }).join("");
    main.innerHTML =
      '<p class="crumb"><a href="../index.html">Twins</a> / Scenarios</p>' +
      "<h1>Buying scenarios</h1>" +
      '<p class="lede">Seven buyers, each with a problem, a budget and a site. Read the brief, then ' +
      "fill a basket from the " + CATALOG.length + " products that have a twin in this repository. " +
      "The page checks the basket against the brief as you build it: what is covered, what is " +
      "missing, what does not belong, and what it costs.</p>" +
      '<div class="cards">' + cards + "</div>" + NOTE;
  }

  // ---- one scenario ----------------------------------------------------------
  function renderScenario(main, s) {
    document.title = s.title + " · Buying scenarios";
    var cart = loadCart(s.id);
    var filter = { family: "all", text: "" };

    var families = FAMILY_ORDER.filter(function (f) {
      return CATALOG.some(function (p) { return p.family === f; });
    });

    var needsHtml = s.needs.map(function (n) {
      var p = BY_TWIN[n.see.twin];
      return '<li class="need" data-need="' + esc(n.id) + '">' +
        '<span class="need-mark" aria-hidden="true"></span>' +
        '<div><p class="need-title">' + esc(n.title) + ' <span class="need-status"></span></p>' +
        '<p class="need-why">' + esc(n.why) + " In the " + esc(p.label) + ' twin: <a href="' +
        twinUrl(p, n.see.hash) + '" data-twin-start="' + esc(p.twin) + '">' + esc(n.see.text) + "</a>.</p></div></li>";
    }).join("");
    var limitsHtml = s.limits.map(function (l) {
      return '<li class="need" data-limit="' + esc(l.id) + '">' +
        '<span class="need-mark" aria-hidden="true"></span>' +
        '<div><p class="need-title">' + esc(l.title) + ' <span class="need-status"></span></p></div></li>';
    }).join("");

    var productsHtml = families.map(function (f) {
      var items = CATALOG.filter(function (p) { return p.family === f; }).map(function (p) {
        var meta = [];
        if (p.kw) meta.push(p.kw + " kW");
        if (p.liquid) meta.push("liquid-cooled");
        return '<div class="product" data-twin="' + esc(p.twin) + '" data-family="' + esc(p.family) + '">' +
          '<div class="product-head"><h3>' + esc(p.label) + "</h3>" +
          '<p class="price">' + (p.price ? money(p.price) : "No charge") +
          ' <span class="unit">' + esc(p.unit) + "</span></p></div>" +
          (p.status ? '<p class="status">' + esc(p.status) + "</p>" : "") +
          '<p class="idea">' + esc(p.idea) + "</p>" +
          (meta.length ? '<p class="meta">' + esc(meta.join(" · ")) + "</p>" : "") +
          '<div class="product-foot">' +
          '<span class="twin-link"><a href="' + twinUrl(p) + '" data-twin-port="' + p.port +
          '" data-twin-start="' + esc(p.twin) + '">Open the twin</a></span>' +
          '<span class="stepper">' +
          '<button type="button" data-step="-1" aria-label="Remove one ' + esc(p.label) + '">−</button>' +
          '<input type="number" min="0" max="999" value="0" inputmode="numeric" aria-label="Quantity of ' + esc(p.label) + '" />' +
          '<button type="button" data-step="1" aria-label="Add one ' + esc(p.label) + '">+</button>' +
          "</span></div></div>";
      }).join("");
      return '<section class="family" data-family="' + f + '"><h3 class="family-name">' +
        FAMILY_LABEL[f] + '</h3><div class="products">' + items + "</div></section>";
    }).join("");

    var filterHtml = '<button type="button" class="active" data-family="all">All</button>' +
      families.map(function (f) {
        return '<button type="button" data-family="' + f + '">' + FAMILY_LABEL[f] + "</button>";
      }).join("");

    main.innerHTML =
      '<div class="level-control"></div>' +
      '<p class="crumb"><a href="../index.html">Twins</a> / <a href="index.html">Scenarios</a> / ' + esc(s.title) + "</p>" +
      "<h1>" + esc(s.title) + "</h1>" +
      '<p class="buyer">' + esc(s.buyer) + " · budget " + money(s.budget) + "</p>" +
      '<p class="lede lvl-standard">' + esc(s.brief.standard) + "</p>" +
      '<p class="lede lvl-novice">' + esc(s.brief.novice) + "</p>" +
      "<h2>What the buyer needs</h2>" +
      '<ul class="needs">' + needsHtml + limitsHtml + "</ul>" +
      '<div class="shop">' +
        '<div class="catalog">' +
          "<h2>Products</h2>" +
          '<div class="filters" role="group" aria-label="Filter products by family">' + filterHtml + "</div>" +
          '<input class="search" type="search" placeholder="Search products" aria-label="Search products" />' +
          '<p class="no-match" hidden>No product matches that search.</p>' +
          productsHtml +
        "</div>" +
        '<aside class="basket" aria-label="Your basket">' +
          "<h2>Your basket</h2>" +
          '<div class="basket-lines"></div>' +
          '<div class="basket-total"></div>' +
          '<div class="verdict" role="status" aria-live="polite"></div>' +
          '<div class="feedback"></div>' +
          '<div class="basket-actions">' +
          '<button type="button" data-action="empty">Empty the basket</button>' +
          '<button type="button" data-action="reference">Show one basket that works</button>' +
          "</div>" +
        "</aside>" +
      "</div>" + NOTE;

    var linesEl = main.querySelector(".basket-lines");
    var totalEl = main.querySelector(".basket-total");
    var verdictEl = main.querySelector(".verdict");
    var feedbackEl = main.querySelector(".feedback");

    function update() {
      var r = evaluate(s, CATALOG, cart);

      main.querySelectorAll(".product").forEach(function (el) {
        var q = cart[el.getAttribute("data-twin")] || 0;
        var input = el.querySelector("input");
        if (document.activeElement !== input) input.value = q;
        el.classList.toggle("in-basket", q > 0);
      });

      r.needs.forEach(function (n) {
        var el = main.querySelector('[data-need="' + n.id + '"]');
        el.classList.toggle("met", n.met);
        el.querySelector(".need-status").textContent = n.met
          ? "Covered by " + BY_TWIN[n.twin].label
          : (n.have ? n.have + " of " + n.want + " " + BY_TWIN[n.twin].label : "Not covered yet");
      });
      r.limits.forEach(function (l) {
        var el = main.querySelector('[data-limit="' + l.id + '"]');
        el.classList.toggle("met", l.ok && !r.empty);
        el.classList.toggle("broken", !l.ok);
        el.querySelector(".need-status").textContent = l.kind === "powerKw"
          ? l.value + " of " + l.max + " kW"
          : (l.ok ? (r.empty ? "" : "Holds") :
            "Broken by " + l.offenders.map(function (t) { return BY_TWIN[t].label; }).join(", "));
      });

      linesEl.innerHTML = r.empty
        ? '<p class="empty">Nothing yet. Add products from the list.</p>'
        : "<table><tbody>" + r.lines.map(function (l) {
            return "<tr><td>" + l.qty + " × " + esc(l.product.label) +
              (l.product.recurring ? " × " + l.years + (l.years === 1 ? " year" : " years") : "") + '</td><td class="num">' +
              (l.cost ? money(l.cost) : "No charge") + "</td></tr>";
          }).join("") + "</tbody></table>";

      var pct = Math.min(100, (r.total / r.budget) * 100);
      totalEl.innerHTML =
        '<p class="total' + (r.overBudget ? " over" : "") + '"><span>' + money(r.total) +
        "</span> of " + money(r.budget) + "</p>" +
        '<div class="bar" role="img" aria-label="' + Math.round((r.total / r.budget) * 100) +
        '% of budget spent"><div class="bar-fill' + (r.overBudget ? " over" : "") +
        '" style="width:' + pct + '%"></div></div>' +
        '<p class="left">' + (r.overBudget
          ? money(r.total - r.budget) + " over budget"
          : money(r.budget - r.total) + " left") + "</p>";

      var missing = r.needs.filter(function (n) { return !n.met; }).length;
      var broken = r.limits.filter(function (l) { return !l.ok; }).length;
      var mism = r.flags.filter(function (f) { return f.kind === "mismatch"; }).length;
      var parts = [];
      if (missing) parts.push(missing + (missing === 1 ? " need" : " needs") + " not covered");
      if (r.overBudget) parts.push("over budget");
      if (broken) parts.push(broken + (broken === 1 ? " site limit" : " site limits") + " broken");
      if (mism) parts.push(mism + (mism === 1 ? " product does" : " products do") + " not fit the brief");
      verdictEl.className = "verdict " + (r.empty ? "idle" : r.pass ? "pass" : "open");
      verdictEl.textContent = r.empty ? "" : r.pass
        ? "This basket answers the brief."
        : "Not there yet: " + parts.join(", ") + ".";

      var notes = r.flags.map(function (f) {
        return '<li class="' + f.kind + '"><strong>' + esc(BY_TWIN[f.twin].label) + "</strong> " +
          (f.kind === "mismatch" ? "does not fit this brief. " : "is a trade-off here. ") + esc(f.why) + "</li>";
      }).concat(r.unasked.map(function (u) {
        return '<li class="unasked"><strong>' + esc(BY_TWIN[u.twin].label) + "</strong> answers nothing " +
          "this brief asks for" + (u.cost ? ", and costs " + money(u.cost) : "") + ".</li>";
      }));
      feedbackEl.innerHTML = notes.length ? "<ul>" + notes.join("") + "</ul>" : "";

      saveCart(s.id, cart);
    }

    function setQty(twin, q) {
      q = Math.max(0, Math.min(999, Math.floor(Number(q)) || 0));
      if (q) cart[twin] = q; else delete cart[twin];
      update();
    }

    main.querySelector(".catalog").addEventListener("click", function (e) {
      var step = e.target.closest("button[data-step]");
      if (step) {
        var twin = step.closest(".product").getAttribute("data-twin");
        setQty(twin, (cart[twin] || 0) + Number(step.getAttribute("data-step")));
        return;
      }
      var fam = e.target.closest(".filters button");
      if (fam) {
        filter.family = fam.getAttribute("data-family");
        main.querySelectorAll(".filters button").forEach(function (b) {
          b.classList.toggle("active", b === fam);
          b.setAttribute("aria-pressed", b === fam ? "true" : "false");
        });
        applyFilter();
      }
    });
    main.querySelector(".catalog").addEventListener("change", function (e) {
      if (e.target.matches(".stepper input")) {
        setQty(e.target.closest(".product").getAttribute("data-twin"), e.target.value);
        e.target.value = cart[e.target.closest(".product").getAttribute("data-twin")] || 0;
      }
    });
    main.querySelector(".search").addEventListener("input", function (e) {
      filter.text = e.target.value.trim().toLowerCase();
      applyFilter();
    });
    main.querySelector(".basket-actions").addEventListener("click", function (e) {
      var b = e.target.closest("button[data-action]");
      if (!b) return;
      if (b.getAttribute("data-action") === "empty") cart = {};
      else {
        cart = {};
        Object.keys(s.reference).forEach(function (t) { cart[t] = s.reference[t]; });
      }
      update();
    });

    function applyFilter() {
      var any = false;
      main.querySelectorAll("section.family").forEach(function (sec) {
        var shown = 0;
        sec.querySelectorAll(".product").forEach(function (el) {
          var p = BY_TWIN[el.getAttribute("data-twin")];
          var ok = (filter.family === "all" || p.family === filter.family) &&
            (!filter.text || (p.label + " " + p.idea + " " + p.twin).toLowerCase().indexOf(filter.text) >= 0);
          el.hidden = !ok;
          if (ok) shown++;
        });
        sec.hidden = shown === 0;
        if (shown) any = true;
      });
      main.querySelector(".no-match").hidden = any;
    }

    update();
  }

  var main = document.getElementById("shop");
  if (main.getAttribute("data-page") === "home") { renderHome(main); return; }
  var id = new URLSearchParams(window.location.search).get("id");
  var scenario = DATA.filter(function (s) { return s.id === id; })[0];
  if (scenario) renderScenario(main, scenario);
  else {
    main.innerHTML = '<p class="crumb"><a href="index.html">Scenarios</a></p><h1>No such scenario</h1>' +
      '<p class="lede">There is no scenario called “' + esc(id || "") + '”. <a href="index.html">See all seven</a>.</p>';
  }
})();
