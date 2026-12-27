"""The read tail and the parity hedge (DCI-138).

``app/readtail.py`` against the order-statistic algebra, against an
independent re-computation (``scripts/hedge_tables.py``: incomplete beta
for the analytic rows, a seeded simulation for the delayed hedge), and
against the three results the twin teaches.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.anatomy import INITIAL_NODES, NODE_COUNT
from app.engine import DATA_FRAGMENTS, OBJECT_MB, placement, simulate
from app.main import app as api
from app.readtail import (
    PANEL_LOADS,
    SLOW_FRAGMENT,
    SLOW_SHARE,
    SLOWNESS,
    TRACE_LOAD,
    at_least,
    delayed_option,
    delayed_table,
    eager_option,
    eager_table,
    fragment_cdf,
    fragments_touched,
    frame_read,
    k_of_n_cdf,
    mean_k_of_n,
    plain_option,
    plan_read,
    quantile,
    wide_read,
    width_table,
)
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "hedge_tables.py"


def _script():
    spec = importlib.util.spec_from_file_location("hedge_tables", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


INDEPENDENT = _script()


def _q(k: int, n: int, rho: float, s: float) -> float:
    """Unrounded quantile from readtail's own functions."""
    return quantile(lambda t: k_of_n_cdf(t, k, n, rho, s), 0.99)


# --- the algebra --------------------------------------------------------------


def test_k_of_n_is_a_cdf():
    for k, n, rho, s in ((12, 12, 0.5, 0.0), (12, 16, 0.7, 0.02), (1, 1, 0.3, 0.0)):
        assert k_of_n_cdf(0, k, n, rho, s) == 0.0
        assert k_of_n_cdf(1e4, k, n, rho, s) == pytest.approx(1.0, abs=1e-12)
        ts = [i * 0.25 for i in range(400)]
        values = [k_of_n_cdf(t, k, n, rho, s) for t in ts]
        assert values == sorted(values)


def test_the_binomial_sum_is_the_poisson_binomial_with_equal_odds():
    for t in (0.5, 2.0, 9.0):
        p = fragment_cdf(t, 0.5, SLOW_SHARE)
        assert at_least(12, [p] * 14) == pytest.approx(k_of_n_cdf(t, 12, 14, 0.5, SLOW_SHARE), rel=1e-12)


def test_the_mean_of_a_twelve_wide_read_is_two_h12_at_half_load():
    h12 = sum(1 / i for i in range(1, 13))
    assert mean_k_of_n(12, 12, 0.5) == pytest.approx(2 * h12) == pytest.approx(6.2064, abs=1e-4)
    # The integral of the survival function agrees with the closed form.
    dt, area, t = 0.001, 0.0, 0.0
    while t < 80:
        area += (1 - k_of_n_cdf(t + dt / 2, 12, 12, 0.5)) * dt
        t += dt
    assert area == pytest.approx(2 * h12, rel=1e-5)
    # And for a hedge: the 12th of 14 is the sum of the first 12 gaps.
    assert mean_k_of_n(12, 14, 0.5) == pytest.approx(sum(1 / i for i in range(3, 15)) / 0.5)


def test_no_hedge_is_the_plain_read_and_eager_load_is_exact():
    for w in (1, 2, 4, 8, 12):
        for rho in (0.1, 0.3, 0.5):
            assert plain_option(w, rho, "none").p99 == round(_q(w, w, rho, 0.0), 2)
            for r in range(1, 5):
                assert eager_option(w, r, rho, "reads").load == round(rho * (12 + r) / w, 4)


def test_no_unstable_option_is_chosen_or_given_a_tail():
    for slow in SLOWNESS:
        for rho in PANEL_LOADS:
            for w in (1, 2, 4, 12):
                plan = plan_read(w, rho, slow)
                chosen = next(o for o in plan.options if o.id == plan.choice)
                assert chosen.stable and chosen.load < 1
                assert chosen.p99 == plan.p99 == min(o.p99 for o in plan.options if o.stable)
                for o in plan.options:
                    assert o.stable == (o.load < 1)
                    assert (o.p99 is None) == (not o.stable)


# --- agreement with the independent script ------------------------------------


def test_eager_and_width_tables_agree_with_the_independent_script():
    theirs = INDEPENDENT.tables()
    for ours, row in zip(eager_table(), theirs["eager"]):
        for r, v in enumerate(row["p99"]):
            if v is None:
                assert ours["p99"][r] is None
                continue
            k, n = (12, 12) if r == 0 else (12, 12 + r)
            load = ours["rho"] * n / 12
            assert _q(k, n, load, ours["s"]) == pytest.approx(v, rel=1e-6, abs=1e-6)
            assert ours["p99"][r] == round(v, 2)
    for ours, row in zip(width_table(), theirs["width"]):
        assert ours["plain"] == round(row["plain"], 2)
        assert ours["load"] == pytest.approx(row["load"])
        assert ours["hedged"] == (None if row["hedged"] is None else round(row["hedged"], 2))


def test_the_delayed_hedge_formula_agrees_with_the_seeded_simulation():
    for ours, row in zip(delayed_table(), INDEPENDENT.tables()["delayed"]):
        assert ours["load"] == round(row["load"], 3)
        # 60,000 reads give the 99th percentile to about 1 %.
        assert ours["p99"] == pytest.approx(row["p99"], rel=0.015), ours


def test_the_spec_tables():
    rows = {(r["rho"], r["s"]): r for r in eager_table()}
    assert rows[(0.5, 0.0)]["p99"] == [14.17, 9.68, 8.18, 7.53, 7.3]
    assert rows[(0.8, 0.0)]["p99"] == [35.43, 33.28, 51.14, None, None]
    assert rows[(0.5, SLOW_SHARE)]["p99"][:2] == [63.47, 14.26]
    assert [rows[(rho, 0.0)]["best"] for rho in (0.3, 0.5, 0.7, 0.8, 0.85)] == [4, 4, 1, 1, 0]
    assert [rows[(rho, SLOW_SHARE)]["best"] for rho in (0.3, 0.5, 0.7, 0.8, 0.85)] == [4, 4, 2, 1, 1]
    assert [r["p99"] for r in delayed_table()] == [10.68, 11.35, 30.32, 37.77]
    assert [r["hedged"] for r in width_table()] == [None, None, 261.45, 12.75, 9.68]


# --- the three results ----------------------------------------------------------


def test_result_one_a_wide_read_has_a_long_tail_on_healthy_nodes():
    single = plain_option(1, 0.5, "none").p99
    wide = plain_option(12, 0.5, "none").p99
    assert (single, wide) == (9.21, 14.17)
    # p99 of a maximum of 12 sits at each node's 99.92nd percentile.
    t = _q(12, 12, 0.5, 0.0)
    assert fragment_cdf(t, 0.5) == pytest.approx(0.99 ** (1 / 12)) == pytest.approx(0.99916, abs=1e-5)


def test_result_two_hedging_pays_most_for_node_local_slowness():
    slow = plan_read(12, 0.5, "reads")
    one = next(o for o in slow.options if o.id == "eager-1")
    assert slow.plain_p99 / one.p99 == pytest.approx(4.45, abs=0.01)
    healthy = plan_read(12, 0.5, "none")
    assert next(o for o in healthy.options if o.id == "eager-1").p99 == 9.68
    # At 80 % load two eager parity reads are worse than none.
    at80 = {o.id: o for o in plan_read(12, 0.8, "none").options}
    assert at80["eager-2"].p99 > at80["plain"].p99 > at80["eager-1"].p99
    # The best eager r falls as load rises.
    for s in (0.0, SLOW_SHARE):
        best = [r["best"] for r in eager_table() if r["s"] == s]
        assert best == sorted(best, reverse=True)
    # The delayed hedge spends extra reads only on late reads, and beats
    # every eager one at 80 % load.
    for slow_kind in ("none", "reads"):
        plan = plan_read(12, 0.8, slow_kind)
        best_eager = min(o.p99 for o in plan.options if o.kind == "eager" and o.stable)
        best_delayed = min(o.p99 for o in plan.options if o.kind == "delayed" and o.stable)
        assert best_delayed < best_eager


def test_result_three_width_decides():
    for row in width_table():
        if row["w"] <= 2:
            assert row["hedged"] is None and row["load"] >= 1
        elif row["w"] == 4:
            assert row["hedged"] > row["plain"]
        else:
            assert row["hedged"] < row["plain"]
    # The frame touches one fragment; hedging it costs 13 reads for one.
    assert fragments_touched(0, OBJECT_MB) == 1
    assert fragments_touched(8, OBJECT_MB) == 2  # straddles the 10.67 MB boundary
    assert fragments_touched(0, 128) == DATA_FRAGMENTS
    frame = frame_read()
    assert frame.choice == "plain"
    assert next(o for o in frame.options if o.id == "eager-1").extra == 12


# --- what the twin decides ------------------------------------------------------


def test_the_frame_is_never_hedged():
    """The frame touches one fragment and is not hedged at any load from
    5 % up. Below that (an idle cluster, under 5 % with slow reads) 16 reads
    for one still leave every node lightly loaded and the hedge wins: the
    spec's "never worth it" is the twin's from 5 % load. A read of two
    fragments is hedged only below about 12 % load with slow reads."""
    for slow in SLOWNESS:
        for rho in (0.05, *PANEL_LOADS):
            assert plan_read(1, rho, slow).choice == "plain", (rho, slow)
            if rho >= 0.15:
                assert plan_read(2, rho, slow).choice == "plain", (rho, slow)
    assert plan_read(1, 0.02, "none").choice == "eager-4"
    assert plan_read(2, 0.1, "reads").choice == "eager-3"


def test_the_wide_read_is_hedged_at_half_load_and_not_near_saturation():
    """The spec asks that plan_read(12) at 0.85 with healthy nodes return the
    plain read. Every eager hedge does lose there, but a delayed hedge with
    one parity read still wins (43.72 against 47.24), so the twin follows
    the arithmetic: no option beats the plain read from 0.9 on."""
    assert plan_read(12, 0.5, "none").choice != "plain"
    at85 = plan_read(12, 0.85, "none")
    eager = {o.id: o.p99 for o in at85.options if o.kind == "eager" and o.stable}
    assert min(eager.values()) > at85.plain_p99
    assert at85.choice == "delayed-1" and at85.p99 < at85.plain_p99
    assert plan_read(12, 0.9, "none").choice == "plain"


def test_the_trace_step_uses_the_slow_node_on_the_map():
    trace = simulate()
    wide = trace[-1]
    assert wide.phase == "get-wide"
    assert wide.read.slow_node == placement(0, NODE_COUNT)[SLOW_FRAGMENT - 1] == 7
    plan = wide_read()
    assert plan.load == TRACE_LOAD == 0.5
    assert wide.read.read_p99_plain_ts == plan.plain_p99 == 92.1
    assert wide.read.hedge_choice == plan.choice == "eager-4"
    assert wide.read.fragments_issued == 16 and wide.read.fragments_needed == 12
    assert wide.read.node_load == pytest.approx(0.6667)
    get = trace[-2]
    assert get.read.hedge_choice == "plain" and get.read.fragments_touched == 1
    assert all(s.read is None for s in trace[:-2])
    # The field is left out of the served step, not sent as null.
    assert "read" not in trace[0].model_dump(by_alias=True)


def test_parity_shares_the_slow_nodes_fault_domain_on_eight_nodes():
    """The risk the spec names: on eight nodes fragment 15 (parity) sits on
    the same node as data fragment 7, so a hedge reading it reads the slow
    node again. On sixteen the parity nodes are distinct."""
    eight, sixteen = placement(0, INITIAL_NODES), placement(0, NODE_COUNT)
    assert eight[14] == eight[SLOW_FRAGMENT - 1]
    assert sixteen[SLOW_FRAGMENT - 1] not in sixteen[DATA_FRAGMENTS:]


# --- sensitivity of the estimates ------------------------------------------------


@pytest.mark.parametrize("factor", [0.8, 1.25])
@pytest.mark.parametrize("name", ["rho", "s", "m"])
def test_the_lessons_hold_when_an_estimate_moves(name, factor):
    """Each estimate moved by x0.8 and x1.25 (T_s is the time unit and moves
    nothing): the wide read is still hedged at the trace load, the frame is
    never hedged, and the best eager r still falls with load."""
    rho = TRACE_LOAD * (factor if name == "rho" else 1)
    s = SLOW_SHARE * (factor if name == "s" else 1)
    m = 10.0 * (factor if name == "m" else 1)
    assert plan_read(12, rho, "node", m=m).choice != "plain"
    assert plan_read(12, rho, "reads", s=s, m=m).choice != "plain"
    assert plan_read(1, rho, "reads", s=s, m=m).choice == "plain"
    best = []
    for load in (0.3, 0.5, 0.7, 0.8):
        opts = [plain_option(12, load, "reads", s=s, m=m)] + [
            eager_option(12, r, load, "reads", s=s, m=m) for r in range(1, 5)]
        best.append(min((o for o in opts if o.stable), key=lambda o: o.p99).extra)
    assert best == sorted(best, reverse=True), best


def test_the_qualitative_results_hold_for_a_shifted_exponential():
    """Disk service is closer to a seek plus a transfer. With a fixed half
    of T_s and an exponential rest whose rate falls with load, the best r
    still falls as load rises, and the width cut-off is unchanged (it is
    load arithmetic, not distribution)."""
    d = 0.5

    def cdf(t, rho):
        if t <= d:
            return 0.0
        return 1 - math.exp(-(t - d) * (1 - rho) / (1 - d))

    def p99(k, n, rho):
        return quantile(lambda t: at_least(k, [cdf(t, rho)] * n), 0.99)

    best = []
    for rho in (0.3, 0.5, 0.7, 0.8):
        opts = {0: p99(12, 12, rho)}
        for r in range(1, 5):
            load = rho * (12 + r) / 12
            if load < 1:
                opts[r] = p99(12, 12 + r, load)
        best.append(min(opts, key=opts.get))
    assert best == sorted(best, reverse=True) and best[0] > 0, best
    assert eager_option(1, 1, 0.3, "none").stable is False


# --- serving --------------------------------------------------------------------


def test_the_readtail_endpoint_serves_the_grid():
    body = TestClient(api).get("/api/readtail").json()
    assert len(body["plans"]) == len(SLOWNESS) * len(PANEL_LOADS)
    assert body["frame"]["choice"] == "plain"
    assert body["tSEstimated"] is True and "not documented ObjectScale" in body["note"]
    assert {p["slow"] for p in body["plans"]} == set(SLOWNESS)
    assert body["slowNode"] == 7


def test_readtail_module_is_pure():
    import app.readtail as module

    assert_engine_is_pure(module, also_ban=["random"])
