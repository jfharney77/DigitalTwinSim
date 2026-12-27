"""Integrity tests for the buying scenarios.

The pages are static, so nothing fails loudly when a twin is renamed, a tour
beat moves or a price edit makes a brief unanswerable. Each of those is pinned
here. The basket check is not reimplemented: the tests run scenarios/evaluate.js
itself under node, so the verdict tested is the verdict the reader sees.

Run with either:
    python3 scenarios/tests/test_scenarios.py
    pytest -q scenarios
"""

import json
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "scenarios"
PORT = 5171

# Loads the three scripts the pages load, then evaluates the baskets each test
# needs: the reference, the empty basket, the reference plus each mismatch, and
# the reference with each need's product taken out.
HARNESS = r"""
const fs = require("fs"), vm = require("vm"), path = require("path");
const dir = process.argv[1];
const ctx = { window: {} };
vm.createContext(ctx);
for (const f of ["catalog.js", "data.js", "evaluate.js"])
  vm.runInContext(fs.readFileSync(path.join(dir, f), "utf8"), ctx);
const { SCENARIO_CATALOG: catalog, SCENARIO_DATA: data, evaluateBasket: evaluate } = ctx.window;
const out = { catalog, scenarios: data.scenarios, runs: {} };
for (const s of data.scenarios) {
  const run = (cart) => evaluate(s, catalog, cart);
  const r = { reference: run(s.reference), empty: run({}), plusFlag: {}, minusNeed: {}, swapped: {} };
  for (const t of Object.keys(s.flags)) r.plusFlag[t] = run({ ...s.reference, [t]: 1 });
  for (const n of s.needs) {
    const cart = { ...s.reference };
    for (const o of n.options) delete cart[o.twin];
    r.minusNeed[n.id] = run(cart);
    for (const o of n.options) r.swapped[n.id + "/" + o.twin] = run({ ...cart, [o.twin]: o.qty });
  }
  out.runs[s.id] = r;
}
process.stdout.write(JSON.stringify(out));
"""


@lru_cache(maxsize=None)
def world():
    node = shutil.which("node")
    if node is None:
        try:
            import pytest
        except ImportError:
            raise SystemExit("node is required to run scenarios/evaluate.js")
        pytest.skip("node is required to run scenarios/evaluate.js")
    done = subprocess.run([node, "-e", HARNESS, str(HERE)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def scenarios():
    return world()["scenarios"]


def catalog():
    return {p["twin"]: p for p in world()["catalog"]}


def test_catalog_is_fresh():
    done = subprocess.run([sys.executable, str(HERE / "scripts" / "gen_catalog.py"), "--check"],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr


def test_there_are_seven_scenarios_with_unique_ids():
    ids = [s["id"] for s in scenarios()]
    assert len(ids) == 7 and len(set(ids)) == 7, ids


def test_every_named_product_is_in_the_catalog():
    cat = catalog()
    for s in scenarios():
        named = set(s["flags"]) | set(s["reference"])
        for n in s["needs"]:
            named |= {o["twin"] for o in n["options"]} | {n["see"]["twin"]}
        missing = sorted(named - set(cat))
        assert not missing, f"{s['id']}: not in catalog.js: {missing}"


def test_see_links_open_a_real_tour_beat_of_an_offered_product():
    for s in scenarios():
        for n in s["needs"]:
            see = n["see"]
            assert see["twin"] in {o["twin"] for o in n["options"]}, (s["id"], n["id"])
            assert see["hash"].startswith("#tour/"), see
            step = see["hash"].removeprefix("#tour/")
            tour = (ROOT / see["twin"] / "backend" / "app" / "tour.py").read_text()
            # Quoted, so a prose mention does not count: either id="..." on the
            # step or the module's SIGNATURE_STEP_ID constant.
            assert f'"{step}"' in tour, f"{s['id']}/{n['id']}: no tour step {step} in {see['twin']}"


def test_no_product_is_both_asked_for_and_flagged():
    for s in scenarios():
        asked = {o["twin"] for n in s["needs"] for o in n["options"]}
        both = sorted(asked & set(s["flags"]))
        assert not both, f"{s['id']}: {both}"


def test_briefs_are_written_in_both_registers():
    for s in scenarios():
        assert s["brief"]["standard"] and s["brief"]["novice"], s["id"]
        assert s["brief"]["standard"] != s["brief"]["novice"], s["id"]


def test_the_reference_basket_answers_the_brief():
    for s in scenarios():
        r = world()["runs"][s["id"]]["reference"]
        assert r["pass"], f"{s['id']}: {r}"
        assert not r["flags"] and not r["unasked"], s["id"]
        # The budget has to bind: a brief with room for anything teaches nothing.
        assert r["total"] >= 0.7 * s["budget"], f"{s['id']}: budget is slack"


def test_an_empty_basket_never_passes():
    for s in scenarios():
        assert not world()["runs"][s["id"]]["empty"]["pass"], s["id"]


def test_every_need_is_necessary():
    for s in scenarios():
        for need, r in world()["runs"][s["id"]]["minusNeed"].items():
            assert not r["pass"], f"{s['id']}: passes without {need}"
            unmet = [n["id"] for n in r["needs"] if not n["met"]]
            assert unmet == [need], f"{s['id']}: removing {need} left {unmet} unmet"


def test_every_offered_option_meets_its_need():
    for s in scenarios():
        for key, r in world()["runs"][s["id"]]["swapped"].items():
            assert all(n["met"] for n in r["needs"]), f"{s['id']}: {key} does not meet its need"


def test_a_mismatch_fails_the_basket_and_a_tradeoff_only_costs_money():
    for s in scenarios():
        kinds = {f["kind"] for f in s["flags"].values()}
        assert "mismatch" in kinds, f"{s['id']}: no mismatch to learn from"
        assert kinds <= {"mismatch", "tradeoff"}, kinds
        ref = world()["runs"][s["id"]]["reference"]
        for twin, r in world()["runs"][s["id"]]["plusFlag"].items():
            if s["flags"][twin]["kind"] == "mismatch":
                assert not r["pass"], f"{s['id']}: {twin} is a mismatch and the basket passed"
            else:
                product = catalog()[twin]
                price = product["price"] * (s.get("termYears", 1) if product["recurring"] else 1)
                assert r["total"] == ref["total"] + price
                assert r["pass"] == (r["total"] <= s["budget"] and all(l["ok"] for l in r["limits"]))


def test_the_ai_pod_limits_bite():
    runs = world()["runs"]["ai-pod"]
    power = {l["id"]: l for l in runs["reference"]["limits"]}["power"]
    assert 0 < power["value"] <= power["max"]
    rack = {l["id"]: l for l in runs["plusFlag"]["DellPowerEdgeXE9712"]["limits"]}
    assert not rack["power"]["ok"] and not rack["air"]["ok"]
    assert rack["air"]["offenders"] == ["DellPowerEdgeXE9712"]


def test_port_is_reserved_and_free():
    ports = json.loads((ROOT / "ports.json").read_text())
    assert PORT in ports["reserved"].values(), "5171 is not reserved in ports.json"
    for name, p in ports["twins"].items():
        assert PORT not in (p.get("frontend"), p.get("backend")), name
    assert str(PORT) in (HERE / "scripts" / "serve.sh").read_text()


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"ok    {name}")
            except AssertionError as e:
                failed += 1
                print(f"FAIL  {name}: {e}")
    sys.exit(1 if failed else 0)


def test_a_recurring_price_is_charged_for_the_term():
    """A per-year product costs its price times the brief's termYears; a
    one-off product never does. Both halves, on the briefs that set a term."""
    termed = [s for s in scenarios() if s.get("termYears", 1) > 1]
    assert termed, "no brief sets a term, so recurring prices are untested"
    for s in termed:
        lines = world()["runs"][s["id"]]["reference"]["lines"]
        recurring = [l for l in lines if l["product"]["recurring"]]
        assert recurring, f"{s['id']}: sets a term and buys nothing recurring"
        for l in lines:
            years = s["termYears"] if l["product"]["recurring"] else 1
            assert l["cost"] == l["qty"] * l["product"]["price"] * years, l["twin"]


def test_the_gpu_pool_limits_bite():
    runs = world()["runs"]["gpu-pool"]
    power = {l["id"]: l for l in runs["reference"]["limits"]}["power"]
    assert 0 < power["value"] <= power["max"]
    rack = {l["id"]: l for l in runs["plusFlag"]["NvidiaVeraRubinNVL72"]["limits"]}
    assert not rack["power"]["ok"] and not rack["air"]["ok"]
