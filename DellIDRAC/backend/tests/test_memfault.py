"""The memory-fault model and the ``memory-ce-history`` scenario (DCI-058).

Three kinds of check. The model against the spec's three tables, computed
with the spec's illustrative fixture (``memfault.spec_params``), to the
printed precision; the overlap formula against a seeded Monte Carlo; the
uniformisation solver against scaling and squaring. Then the scenario's
claims: the DIMM with the most errors is not the one replaced, and the trace
says why. ``spec_memfault.md`` holds the derivation.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app import memfault as M
from app import memhistory as H
from app.anatomy import ANATOMY
from app.engine import SCENARIO_IDS, simulate_scenario
from app.leveling import variant_for
from app.main import app
from app.prognostics import uniforms
from app.scenarios import SCENARIOS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

SCENARIO = "memory-ce-history"
GEO = M.DDR5_16GB_X4
YEAR = M.HOURS_PER_YEAR


@pytest.fixture(scope="module")
def trace():
    return H.simulate_memory_ce_history()


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


# --- geometry and overlap -------------------------------------------------------------


def test_the_device_is_sixteen_gibibits():
    assert GEO.bits == 2**34 == 17_179_869_184


@pytest.mark.parametrize(
    "f, g, expected",
    [
        ("row", "column", 1 / 32),
        ("row", "row", 1 / (32 * 65_536)),
        ("bit", "bank", 1 / 32),
        ("bit", "multibank", 1.0),
        ("multibank", "column", 1.0),
        ("column", "column", 1 / (32 * 2_048)),
        ("bank", "bank", 1 / 32),
    ],
)
def test_overlap_closed_form(f, g, expected):
    assert M.overlap(f, g, GEO) == pytest.approx(expected, rel=1e-12)
    assert M.overlap(g, f, GEO) == M.overlap(f, g, GEO)


def _place(mode: str, u: list[float]) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
    """A uniformly placed footprint as inclusive (lo, hi) per dimension."""
    out = []
    for extent, n, x in zip(M.extents(mode, GEO), (GEO.banks, GEO.rows, GEO.cols), u):
        lo = int(x * (n - extent + 1))
        out.append((lo, lo + extent - 1))
    return tuple(out)


def _monte_carlo(f: str, g: str, n: int, stream: int) -> float:
    u = uniforms(7, stream, 6 * n)
    hits = 0
    for i in range(n):
        a = _place(f, u[6 * i: 6 * i + 3])
        b = _place(g, u[6 * i + 3: 6 * i + 6])
        if all(x[0] <= y[1] and y[0] <= x[1] for x, y in zip(a, b)):
            hits += 1
    return hits / n


@pytest.mark.parametrize(
    "f, g, n",
    [("bit", "bank", 100_000), ("row", "column", 100_000), ("row", "bank", 100_000), ("bank", "bank", 100_000)],
)
def test_overlap_against_a_seeded_monte_carlo(f, g, n):
    """The spec's check (seed 7), within five standard errors."""
    p = M.overlap(f, g, GEO)
    est = _monte_carlo(f, g, n, stream=hash((f, g)) % 1000)
    sigma = math.sqrt(p * (1 - p) / n)
    assert abs(est - p) < 5 * sigma, (f, g, est, p)


# --- the spec's three tables (illustrative fixture) ----------------------------------------


def test_spread_and_no_growth_table():
    """Spec section 3: S(f), the ratio to a bit fault, P(UE) in 1 and 3 years."""
    p = M.spec_params()
    table = {
        "bit": (0.0547, 1.0, 0.013, 0.039),
        "row": (0.0594, 1.1, 0.014, 0.042),
        "column": (0.0594, 1.1, 0.014, 0.042),
        "bank": (0.0797, 1.5, 0.019, 0.057),
        "multibank": (1.0000, 18.3, 0.236, 0.707),
    }
    s_bit = M.spread("bit", p)
    for mode, (s, ratio, y1, y3) in table.items():
        assert round(M.spread(mode, p), 4) == s
        assert round(M.spread(mode, p) / s_bit, 1) == ratio
        h = M.hazard(mode, p)
        assert round(100 * (1 - math.exp(-h * YEAR)), 3) == y1
        assert round(100 * (1 - math.exp(-h * 3 * YEAR)), 3) == y3
        # With no growth the chain is the closed form.
        assert M.p_ue(mode, 3 * YEAR, p) == pytest.approx(1 - math.exp(-h * 3 * YEAR), rel=1e-9)


def test_growth_table():
    """Spec section 4: P(UE) in % by start mode, for none/slow/fast growth."""
    cols = {
        ("none", 3): {"bit": 0.039, "row": 0.042, "column": 0.042, "bank": 0.057, "multibank": 0.707},
        ("slow", 3): {"bit": 0.039, "row": 0.046, "column": 0.046, "bank": 0.135, "multibank": 0.707},
        ("fast", 1): {"bit": 0.014, "row": 0.025, "column": 0.025, "bank": 0.091, "multibank": 0.236},
        ("fast", 3): {"bit": 0.081, "row": 0.205, "column": 0.205, "bank": 0.478, "multibank": 0.707},
    }
    for (growth, years), want in cols.items():
        got = M.p_ue_all(years * YEAR, M.spec_params(growth))
        assert {m: round(100 * got[m], 3) for m in M.MODES} == want, (growth, years)


@pytest.mark.parametrize("growth", ["none", "slow", "fast"])
@pytest.mark.parametrize("years", [0.5, 1, 3, 10, 40])
def test_uniformisation_matches_scaling_and_squaring(growth, years):
    q = M.generator(M.spec_params(growth))
    a = M.expm_uniform(q, years * YEAR)
    b = M.expm_taylor(q, years * YEAR)
    assert max(abs(a[i][j] - b[i][j]) for i in range(6) for j in range(6)) < 1e-9
    # A proper transition matrix: rows sum to one, nothing negative.
    for row in a:
        assert sum(row) == pytest.approx(1.0, abs=1e-12)
        assert min(row) >= 0.0


def test_posterior_table():
    """Spec section 5, to the printed precision."""
    p = M.spec_params()
    cases = [
        ((2, (1, 1, 1)), "bit", ("row", 1.5e-4)),
        ((2, (1, 1, 2)), "row", ("bank", 1.5e-5)),
        ((2, (1, 2, 1)), "column", ("bank", 4.9e-4)),
        ((3, (1, 2, 2)), "bank", ("multibank", 3.3e-4)),
        ((3, (2, 3, 3)), "multibank", None),
    ]
    for (k, distinct), top, second in cases:
        post = M.posterior(k, distinct, p)
        assert sum(post.values()) == pytest.approx(1.0, abs=1e-15)
        assert round(post[top], 3) == 1.0
        if second:
            mode, value = second
            assert float(f"{post[mode]:.2g}") == value


def test_impossible_modes_have_zero_likelihood_exactly():
    # Two rows cannot come from a row fault or a bit fault.
    assert M.log_likelihood("row", 2, (1, 2, 1), GEO) == -math.inf
    assert M.log_likelihood("bit", 2, (1, 2, 1), GEO) == -math.inf
    # Two banks can only be a multibank fault.
    post = M.posterior(2, (2, 2, 2), M.spec_params())
    assert post["multibank"] == 1.0
    assert all(post[m] == 0.0 for m in M.MODES if m != "multibank")


def test_many_events_at_one_cell_do_not_underflow():
    post = M.posterior(400, (1, 1, 1), M.params())
    assert post["bit"] == 1.0 and sum(post.values()) == pytest.approx(1.0)


def test_bit_ecc_makes_any_wide_fault_a_ue():
    p = M.spec_params(scheme="bit")
    assert all(M.p_ue(m, YEAR, p) == 1.0 for m in ("row", "column", "bank", "multibank"))
    assert 0 < M.p_ue("bit", YEAR, p) < 1
    with pytest.raises(ValueError):
        M.hazard("bit", M.spec_params(scheme="parity"))


# --- the recommendation ---------------------------------------------------------------------


def _ev(dimm: str, device: int, cells: list[tuple[int, int, int]]) -> list[M.CeEvent]:
    return [M.CeEvent(float(i), dimm, 0, device, b, r, c) for i, (b, r, c) in enumerate(cells)]


def test_recommendation_thresholds_on_the_spec_tables():
    """Spec section 6: with fast growth over three years and theta = 0.1 %,
    row faults are repaired, column, bank and multibank replaced; with no
    growth only the multibank DIMM is replaced."""
    evs = (
        _ev("BIT", 0, [(1, 1, 1)] * 5)
        + _ev("ROW", 0, [(2, 7, 1), (2, 7, 900)])
        + _ev("COL", 0, [(3, 5, 9), (3, 600, 9)])
        + _ev("BANK", 0, [(4, 5, 6), (4, 50, 60), (4, 500, 600)])
        + _ev("MB", 0, [(4, 5, 6), (8, 50, 60), (9, 500, 600)])
    )
    fast = {v.dimm: v.action for v in M.recommend(evs, 3 * YEAR, 0.001, M.spec_params("fast"))}
    assert fast == {"BIT": "keep", "ROW": "repair-row", "COL": "replace", "BANK": "replace", "MB": "replace"}
    none = {v.dimm: v.action for v in M.recommend(evs, 3 * YEAR, 0.001, M.spec_params("none"))}
    assert none == {"BIT": "keep", "ROW": "repair-row", "COL": "keep", "BANK": "keep", "MB": "replace"}
    # Without post-package repair a row is kept (no growth) or replaced (fast).
    assert {v.dimm: v.action for v in M.recommend(evs, 3 * YEAR, 0.001, M.spec_params("none"), ppr=False)}["ROW"] == "keep"
    assert {v.dimm: v.action for v in M.recommend(evs, 3 * YEAR, 0.001, M.spec_params("fast"), ppr=False)}["ROW"] == "replace"


def test_years_to_theta_is_where_the_risk_crosses():
    evs = _ev("BIT", 0, [(1, 1, 1)] * 3)
    p = M.spec_params("none")
    curve = M.risk_curve(p)
    v = M.recommend(evs, 3 * YEAR, 0.001, p, curve=curve)[0]
    assert v.action == "keep" and v.years_to_theta is not None
    h = M.hazard("bit", p)
    exact = -math.log(1 - 0.001) / h / YEAR
    assert v.years_to_theta == pytest.approx(exact, abs=0.02)


def test_risk_curve_agrees_with_the_direct_exponential():
    p = M.params("fast")
    curve = M.risk_curve(p)
    for i in (4, 12, 40):
        direct = M.p_ue_all(i * 0.25 * YEAR, p)
        for m in M.MODES:
            assert curve[i][m] == pytest.approx(direct[m], rel=1e-9, abs=1e-15)


def test_sourced_parameters():
    """Hopper's mix renormalised; the rate and geometry carry their source;
    every estimate says so."""
    mix = dict(M.HOPPER_MIX)
    assert sum(mix.values()) == pytest.approx(1.0)
    assert mix["bit"] == pytest.approx(78.9 / 99.9)
    assert mix["multibank"] == pytest.approx(1.6 / 99.9)
    for name, n in M.NUMBERS.items():
        assert n.source and n.unit, name
        if not n.estimated:
            assert any(s in n.source for s in ("Micron", "Sridharan")), name
        else:
            assert any(s in n.source for s in ("estimate", "choice", "Not confirmed")), name
    # With the sourced mix a whole-device fault stands out further still.
    p = M.params()
    assert M.spread("multibank", p) / M.spread("bit", p) > 50


# --- the scenario -------------------------------------------------------------------------------


def test_trace_invariants(trace):
    assert_trace_invariants(trace, TraceProfile(phases=H.PHASES, anatomy=ANATOMY))
    assert_deterministic(H.simulate_memory_ce_history)
    assert [s.model_dump() for s in simulate_scenario(SCENARIO)] == [s.model_dump() for s in trace]


def test_the_new_modules_are_pure():
    for module in (M, H):
        assert_engine_is_pure(module, also_ban=("datetime", "secrets", "numpy"))


def test_the_noisiest_dimm_is_not_the_one_replaced(trace):
    final = trace[-1].memory
    assert final.most_errors == "A1"
    assert H.action(final, "A1") == "keep"
    assert H.action(final, "A3") == "replace"
    assert H.action(final, "B2") == "repair-row"
    counts = {d.dimm: d.events for d in final.dimms}
    assert counts["A1"] > 4 * counts["A3"]
    # And the text says why, in one sentence.
    assert "The count measures how often the bad cell is read, not how dangerous the fault is." in trace[-1].description


def test_the_story_reads_from_the_data(trace):
    phases = [s.phase for s in trace]
    assert phases[0] == "quiet" and phases[-1] == "verdict"
    assert phases.index("widening") > phases.index("patterns") > phases.index("first-errors")
    widen = next(s for s in trace if s.phase == "widening")
    a3 = next(d for d in widen.memory.dimms if d.dimm == "A3")
    assert a3.devices[0].dominant == "multibank"
    # Before widening, A3 reads as a bank fault: kept with no growth, replaced with fast growth.
    before = trace[widen.step - 1].memory
    assert next(d for d in before.dimms if d.dimm == "A3").devices[0].dominant == "bank"
    assert H.action(before, "A3", "none") == "keep" and H.action(before, "A3", "fast") == "replace"
    # Every step's host is up: every error in the log was corrected.
    assert all(s.host_powered for s in trace)
    # Counts only grow.
    totals = [sum(d.events for d in s.memory.dimms) for s in trace]
    assert totals == sorted(totals)


def test_every_step_is_leveled_and_free_of_em_dashes(trace):
    for s in trace:
        texts = {level: variant_for(s.description, level) for level in (1, 3, 5)}
        assert len({*texts.values()}) == 3, s.step
        assert len(texts[1]) > len(texts[3]) > len(texts[5]), s.step
        for text in (*texts.values(), s.label, s.log_entry or ""):
            assert "—" not in text and "–" not in text, s.step


def test_the_scenario_is_listed_with_sources(client):
    assert SCENARIO in SCENARIO_IDS
    info = next(s for s in SCENARIOS if s.id == SCENARIO)
    assert info.phases == H.PHASES
    assert "Illustrative" in info.basis and "Not found" in info.basis
    assert "not Dell's policy" in info.basis
    assert len(info.sources) >= 3
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == list(SCENARIO_IDS)


def test_the_route_serves_the_model_beside_the_trace(client):
    body = client.get(f"/api/bringup?scenario={SCENARIO}").json()
    assert_viz(body)
    mf = body["memfault"]
    assert mf["theta"] == 0.001 and mf["defaultHorizon"] == 3 and mf["horizons"] == [1, 2, 3, 4, 5]
    assert [r["mode"] for r in mf["modes"]] == list(M.MODES)
    assert all(n["source"] for n in mf["numbers"])
    last = body["trace"][-1]["memory"]
    a1 = next(d for d in last["dimms"] if d["dimm"] == "A1")
    assert len(a1["risks"]) == 15 and a1["yearsToTheta"]["none"] > 3
    novice = client.get(f"/api/bringup?scenario={SCENARIO}&level=1").json()
    assert novice["trace"][-1]["description"] != body["trace"][-1]["description"]
    assert [s["memory"] for s in novice["trace"]] == [s["memory"] for s in body["trace"]]


def test_the_other_scenarios_carry_none_of_it(client):
    for query in ("", "?scenario=firmware-update-rollback", "?scenario=predictive-failure"):
        body = client.get("/api/bringup" + query).json()
        assert "memfault" not in body
        for s in body["trace"]:
            assert not {"week", "memory"} & set(s)
