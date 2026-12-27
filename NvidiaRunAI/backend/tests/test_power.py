"""A power budget for the pool (DCI-128): one clock per gang, equal marginal
throughput per watt, and slowing rather than evicting. The day's trace is
untouched; ``GET /api/power`` is a new route."""

from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import dvfs, power, power_day
from app.engine import run
from app.main import app
from twinkit.testing import assert_deterministic, assert_engine_is_pure

client = TestClient(app)
GANGS, IDLE = power_day.gangs_at(run("reclaim")[power_day.TABLE_STEP])
FULL = power.full_power(GANGS, IDLE)
ROOT = Path(__file__).resolve().parents[3]


def _pct(result, evicted=()):
    return round(100 * power.fraction(GANGS, result, evicted), 2)


# --- the setting -----------------------------------------------------------------


def test_the_eleven_oclock_allocation():
    assert IDLE == 0
    assert sorted(g["id"] for g in GANGS) == sorted(
        ["v-serve", "n-notebooks", "r-sim", "v-train", "v-sweep", "r-policy", "r-explore"]
    )
    assert {g["id"] for g in GANGS if g["quota_status"] == "over"} == {"v-sweep", "r-explore"}
    assert round(FULL) == 19_628
    assert round(sum(g["gpus"] for g in GANGS) * power.PMAX_W * power.IDLE_FRACTION) == 2_688
    pinned = [g for g in GANGS if g["pinned"]]
    assert [g["id"] for g in pinned] == ["v-serve"]
    assert round(pinned[0]["gpus"] * power.gpu_power(pinned[0]["u"], 1)) == 2_061
    assert power.throughput(GANGS, {g["id"]: 1.0 for g in GANGS}) == pytest.approx(27.5)


def test_constants_match_the_physics_suite():
    import re

    src = (ROOT / "PhysicsAIFactory/backend/app/constants.py").read_text()

    def value(name):
        return float(re.search(rf'"{name}": Constant\(\s*value=([0-9.]+)', src).group(1))
    assert power.IDLE_FRACTION == value("gpu_idle_fraction")
    assert power.DVFS_ALPHA == value("dvfs_exponent")
    # The helpers are a copy of PhysicsAIFactory's: same function bodies.
    theirs = ast.parse((ROOT / "PhysicsAIFactory/backend/app/dvfs.py").read_text())
    ours = ast.parse(Path(dvfs.__file__).read_text())

    def bodies(tree):
        return {
            n.name: ast.dump(ast.Module(body=n.body[1:], type_ignores=[]))
            for n in tree.body if isinstance(n, ast.FunctionDef)
        }
    assert bodies(theirs) == bodies(ours)


# --- the four-policy table and the optimum ----------------------------------------

#: Budget % -> (equal clocks, same watt cap, borrowers first, equal
#: marginal). The first three columns are the item's to two decimals (its
#: same-cap cell at 90 % was blank; it is 96.69). The last differs: the item
#: priced a watt with the duty in the denominator of the marginal, which is
#: not the marginal of the work it maximises (see
#: test_the_items_marginal_is_not_the_optimum). The item's column read 97.14,
#: 93.43, 89.11, 83.92.
SPEC_TABLE = {
    90: (96.80, 96.69, 97.10, 97.15),
    80: (93.16, 93.04, 91.98, 93.47),
    70: (88.94, 88.79, 86.52, 89.19),
    60: (83.91, 83.70, 82.27, 84.09),
}
SPEC_CAPS = {80: 506, 70: 431, 60: 355}


@pytest.mark.parametrize("pct", sorted(SPEC_TABLE))
def test_the_four_policy_table(pct):
    budget = FULL * pct / 100
    got = [
        _pct(power.solve(GANGS, budget, p))
        for p in ("equal", "cap", "borrowers", "marginal")
    ]
    assert tuple(got) == SPEC_TABLE[pct]
    if pct in SPEC_CAPS:
        assert round(power.solve(GANGS, budget, "cap")["cap_w"]) == SPEC_CAPS[pct]
    # The served table is the same computation.
    row = next(r for r in power_day.power_model().table if r.budget_pct == pct)
    assert round(100 * next(f for f in row.fractions if f.policy == "marginal").throughput_fraction, 2) == got[3]


def test_the_optimum_at_seventy_percent():
    r = power.solve(GANGS, FULL * 0.7, "marginal")
    assert r["lam"] * 1000 == pytest.approx(0.650, abs=5e-4)
    want = {
        "v-serve": (1.000, 515, 1.000),
        "n-notebooks": (0.796, 171, 0.867),
        "r-sim": (0.887, 518, 0.908),
        "v-train": (0.864, 490, 0.894),
        "r-policy": (0.818, 438, 0.874),
        "r-explore": (0.774, 376, 0.861),
        "v-sweep": (0.751, 355, 0.858),
    }
    for g in GANGS:
        phi = r["phis"][g["id"]]
        assert (round(phi, 3), round(power.gpu_power(g["u"], phi)), round(power.rate(g["m"], phi), 3)) == want[g["id"]]
    # The duty cancels: notebooks are priced like any other work.
    assert power.marginal(0.40, 0.25, 1.0) == power.marginal(0.40, 0.95, 1.0)


def _items_marginal(g, phi):
    """DCI-128's g_j as proposed: the duty u in the denominator."""
    return power.marginal(g["m"], g["u"], phi) / g["u"]


def test_the_items_marginal_is_not_the_optimum():
    """Run the item's price through the same bisection: it keeps notebooks
    at full clock (g(1) = 1.56 per kW, as the item says) and reproduces its
    89.11 %, and equal clocks beat it below about 56 % of full power."""
    def solve_items(budget):
        import math
        def at(lam):
            out = {}
            for g in GANGS:
                if g["pinned"] or _items_marginal(g, 1.0) >= lam:
                    out[g["id"]] = 1.0
                elif _items_marginal(g, power.PHI_MIN) <= lam:
                    out[g["id"]] = power.PHI_MIN
                else:
                    lo, hi = power.PHI_MIN, 1.0
                    for _ in range(80):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if _items_marginal(g, mid) > lam else (lo, mid)
                    out[g["id"]] = (lo + hi) / 2
            return out
        lo, hi = math.log(1e-9), 0.0
        for _ in range(200):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if power.pool_power(GANGS, at(math.exp(mid))) > budget else (lo, mid)
        return dict(phis=at(math.exp(hi)))
    notebooks = next(g for g in GANGS if g["id"] == "n-notebooks")
    assert _items_marginal(notebooks, 1.0) * 1000 == pytest.approx(1.56, abs=5e-3)
    assert _pct(solve_items(FULL * 0.7)) == 89.11
    items_50 = power.fraction(GANGS, solve_items(FULL * 0.5))
    assert power.fraction(GANGS, power.solve(GANGS, FULL * 0.5, "equal")) > items_50
    assert power.fraction(GANGS, power.solve(GANGS, FULL * 0.5, "marginal")) > items_50


def test_kkt_residual_and_budget():
    for pct in (90, 80, 70, 60, 55):
        budget = FULL * pct / 100
        r = power.solve(GANGS, budget, "marginal")
        assert budget - 1 <= r["power_w"] <= budget
        for g in GANGS:
            phi = r["phis"][g["id"]]
            g_val = power.marginal(g["m"], g["u"], phi)
            if g["pinned"]:
                assert phi == 1.0
            elif power.PHI_MIN + 1e-6 < phi < 1 - 1e-6:
                assert abs(g_val - r["lam"]) / r["lam"] < 1e-9
            elif phi >= 1 - 1e-6:
                assert g_val >= r["lam"]
            else:
                assert g_val <= r["lam"]


def test_weighted_guarantees():
    """Borrowed work weighted 1/2: in-quota training keeps 0.961, 0.873 and
    0.798 of clock or more at 80, 70 and 60 % (the item: 0.945, 0.866,
    0.789), and still beats borrowers-first."""
    for pct, total, floor in ((80, 92.52, 0.961), (70, 88.09, 0.873), (60, 83.00, 0.798)):
        r = power.solve(GANGS, FULL * pct / 100, "weighted")
        assert _pct(r) == total
        inquota = [r["phis"][g["id"]] for g in GANGS if g["quota_status"] == "in" and not g["pinned"] and g["id"] != "n-notebooks"]
        assert round(min(inquota), 3) == floor
    assert _pct(power.solve(GANGS, FULL * 0.7, "weighted")) - _pct(
        power.solve(GANGS, FULL * 0.7, "borrowers")
    ) == pytest.approx(1.57, abs=0.01)


def test_slowing_beats_evicting():
    for pct, idle, down in ((70, 71.33, 72.57), (60, 67.21, 68.71)):
        budget = FULL * pct / 100
        a = _pct(power.solve(GANGS, budget, "marginal", evicted={"v-sweep": True}), ("v-sweep",))
        b = _pct(power.solve(GANGS, budget, "marginal", evicted={"v-sweep": False}), ("v-sweep",))
        assert (a, b) == (idle, down)
        assert _pct(power.solve(GANGS, budget, "marginal")) > b


def test_equal_marginal_is_never_beaten():
    for pct in range(50, 101):
        budget = FULL * pct / 100
        best = power.fraction(GANGS, power.solve(GANGS, budget, "marginal"))
        for p in ("equal", "cap", "borrowers", "weighted"):
            other = power.solve(GANGS, budget, p)
            if other["feasible"]:
                assert best >= power.fraction(GANGS, other) - 1e-9, (pct, p)


# --- Lemma 1 ---------------------------------------------------------------------


def test_uneven_clocks_never_beat_even_ones():
    rng = random.Random(128)
    for _ in range(500):
        g = rng.choice(GANGS)
        phis = [rng.uniform(power.PHI_MIN, 1.0) for _ in range(g["gpus"])]
        uneven_w = sum(power.gpu_power(g["u"], p) for p in phis)
        even = [min(phis)] * g["gpus"]
        even_w = sum(power.gpu_power(g["u"], p) for p in even)
        assert power.gang_rate_uneven(g, even) == power.gang_rate_uneven(g, phis)
        assert even_w <= uneven_w
        assert power.watts_wasted_at_barriers([g], {g["id"]: phis}) == pytest.approx(uneven_w - even_w)


def test_watts_wasted_at_barriers_is_zero_on_every_step_and_positive_when_uneven():
    for pct in (50, 70, 100):
        for policy in power.POLICIES:
            for step in power_day.power_steps(pct, policy):
                assert step.watts_wasted_at_barriers == 0
                assert step.pool_w <= step.budget_w + 1e-6 or not step.feasible
                for w in step.workloads:
                    assert w.cap_w_per_gpu <= round(power.gpu_power(w.duty, 1.0))
                    if w.pinned:
                        assert w.phi == 1.0
    g = next(g for g in GANGS if g["id"] == "v-train")
    uneven = {g["id"]: [1.0] * 4 + [0.8] * 4}
    assert power.watts_wasted_at_barriers([g], uneven) > 0


def test_concavity_on_a_grid():
    for g in GANGS:
        if g["pinned"]:
            continue
        pts = []
        for k in range(201):
            phi = power.PHI_MIN + (1 - power.PHI_MIN) * k / 200
            pts.append((g["gpus"] * power.gpu_power(g["u"], phi), g["gpus"] * g["u"] * power.rate(g["m"], phi)))
        slopes = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(pts, pts[1:])]
        assert all(s2 <= s1 + 1e-12 for s1, s2 in zip(slopes, slopes[1:])), g["id"]


# --- the day and the route --------------------------------------------------------


def test_the_day_under_a_cap():
    steps = power_day.power_steps()
    assert [s.step for s in steps] == list(range(9))
    budget = steps[0].budget_w
    assert all(s.budget_w == budget for s in steps)
    assert round(budget, 1) == round(FULL * 0.7, 1)
    # The cap does not bind until 10:00.
    assert [s.throughput_fraction == 1.0 for s in steps[:3]] == [True] * 3
    assert steps[4].lambda_per_kw == pytest.approx(0.650, abs=5e-4)
    # The reclaim raises the price: the fine-tune is less memory-bound than
    # the sweep it replaces.
    assert steps[6].lambda_per_kw > steps[5].lambda_per_kw
    assert steps[4].evict_id == "v-sweep" and steps[6].evict_id == "r-explore"


def test_route_and_purity():
    body = client.get("/api/power").json()
    assert body["power"]["budgetPct"] == 70 and len(body["steps"]) == 9
    assert client.get("/api/power?policy=evict").status_code == 422
    assert client.get("/api/power?budget_pct=49").status_code == 422
    assert client.get("/api/power?budget_pct=100&policy=borrowers").status_code == 200
    assert "power" not in client.get("/api/schedule").json()
    for module in (power, power_day, dvfs):
        assert_engine_is_pure(module)
    assert_deterministic(lambda: power_day.power_steps(70, "marginal"))


def test_static_params_cover_the_route():
    import json

    params = json.loads((ROOT / "NvidiaRunAI/frontend/static.json").read_text())["params"]
    assert params["budget_pct"] == [str(b) for b in power_day.BUDGET_CHOICES]
    assert params["policy"] == list(power.POLICIES)
