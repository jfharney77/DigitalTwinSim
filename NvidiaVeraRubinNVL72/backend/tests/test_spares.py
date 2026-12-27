"""Spare trays in the NVLink domain (DCI-263): ``app/spares.py`` against the
spec's tables, against ``tools/nvl72_spares_tables.py`` (a second
implementation that shares only the constants), and against two seeded event
simulations in that tool."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import spares
from app.catalog import CATALOG
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

TOOL_PATH = Path(__file__).resolve().parents[3] / "tools" / "nvl72_spares_tables.py"
_spec = importlib.util.spec_from_file_location("nvl72_spares_tables", TOOL_PATH)
tool = importlib.util.module_from_spec(_spec)
sys.modules["nvl72_spares_tables"] = tool
_spec.loader.exec_module(tool)

USED = (18, 17, 16, 15)

# DCI-263's goodput table, percent of the rack, one crew.
SPEC_GOODPUT = {
    ("baseline", 4): (97.87, 93.00, 87.57, 82.14),
    ("baseline", 8): (97.31, 92.99, 87.57, 82.14),
    ("baseline", 24): (95.08, 92.90, 87.57, 82.14),
    ("baseline", 72): (88.42, 92.09, 87.49, 82.13),
    ("baseline", 168): (75.32, 88.16, 86.62, 81.96),
    ("three-times", 8): (93.92, 91.80, 86.57, 81.23),
    ("three-times", 24): (87.34, 91.01, 86.49, 81.23),
    ("three-times", 72): (68.08, 84.10, 84.61, 80.77),
    ("three-times", 168): (33.63, 54.55, 65.89, 70.49),
}
SPEC_CAN_RUN = {
    ("baseline", 8): (0.9886, 0.9999, 1.0000, 1.0000),
    ("baseline", 24): (0.9660, 0.9989, 1.0000, 1.0000),
    ("baseline", 72): (0.8983, 0.9902, 0.9991, 0.9999),
    ("baseline", 168): (0.7653, 0.9480, 0.9891, 0.9979),
    ("three-times", 8): (0.9660, 0.9989, 1.0000, 1.0000),
    ("three-times", 24): (0.8983, 0.9902, 0.9991, 0.9999),
    ("three-times", 72): (0.7002, 0.9151, 0.9773, 0.9943),
    ("three-times", 168): (0.3459, 0.5936, 0.7611, 0.8677),
}
SPEC_BEST = {
    ("baseline", 4): 18, ("baseline", 8): 18, ("baseline", 24): 18,
    ("baseline", 72): 17, ("baseline", 168): 17,
    ("three-times", 8): 18, ("three-times", 24): 17,
    ("three-times", 72): 16, ("three-times", 168): 15,
}
# Hours: (rate, crews, from) -> crossover.
SPEC_CROSSOVERS = {
    ("baseline", 18): 41.1, ("three-times", 18): 13.6,
    ("baseline", 17): 204.9, ("three-times", 17): 68.1,
}


def _table(rate_id, hours, crews=1):
    return spares.spare_table(spares.inputs_for(rate_id, float(hours), crews))


def test_the_module_is_pure():
    assert_engine_is_pure(spares)


def test_the_tray_count_is_the_catalogs():
    limits = " ".join(c.limits for c in CATALOG)
    assert f"72 GPUs and 36 CPUs per rack in {spares.TRAYS} compute trays" in limits
    assert spares.TRAYS * spares.GPUS_PER_TRAY == 72


def test_the_failure_rate_is_arithmetic_on_metas_counts():
    assert spares.TRAY_FAIL_PER_DAY == pytest.approx(419 / 54 / 16384 * 4)
    # The spec typed 1.894e-3 per day, an MTBF of about 528 days.
    assert spares.TRAY_FAIL_PER_DAY == pytest.approx(1.894e-3, rel=5e-4)
    assert 1 / spares.TRAY_FAIL_PER_DAY == pytest.approx(528, abs=0.5)


@pytest.mark.parametrize("key", sorted(SPEC_GOODPUT))
def test_goodput_reproduces_the_spec_to_a_hundredth_of_a_point(key):
    rows = _table(*key)
    assert [r.trays_used for r in rows] == list(USED)
    for r, want in zip(rows, SPEC_GOODPUT[key]):
        assert 100 * r.goodput == pytest.approx(want, abs=0.01), (key, r.trays_used)
    assert max(rows, key=lambda r: r.goodput).trays_used == SPEC_BEST[key]


@pytest.mark.parametrize("key", sorted(SPEC_CAN_RUN))
def test_can_run_reproduces_the_spec(key):
    for r, want in zip(_table(*key), SPEC_CAN_RUN[key]):
        assert r.can_run == pytest.approx(want, abs=1e-4)


def test_two_crews_at_three_times_and_a_week():
    got = [100 * r.goodput for r in _table("three-times", 168, crews=2)]
    assert got == pytest.approx([47.04, 76.31, 82.02, 79.99], abs=0.01)
    # A second crew is worth more there than any number of spares with one.
    assert max(got) > max(100 * r.goodput for r in _table("three-times", 168))


@pytest.mark.parametrize("key", sorted(SPEC_CROSSOVERS))
def test_crossovers_reproduce_the_spec(key):
    rate_id, m = key
    got = spares.crossover(spares.inputs_for(rate_id, 72.0, 1), m)
    assert got == pytest.approx(SPEC_CROSSOVERS[key], abs=0.5)
    assert got == pytest.approx(SPEC_CROSSOVERS[key], abs=0.05)


def test_a_crossover_is_where_the_two_goodputs_meet():
    inp = spares.inputs_for("baseline", 72.0, 1)
    for m in (18, 17):
        at = inp._replace(repair_hours=spares.crossover(inp, m))
        assert spares.goodput(at, m) == pytest.approx(spares.goodput(at, m - 1), abs=1e-12)
    # Below the first crossover no spare wins, above it one does.
    assert spares.goodput(inp._replace(repair_hours=30.0), 18) > spares.goodput(
        inp._replace(repair_hours=30.0), 17
    )
    assert spares.crossover(inp._replace(tray_fail_per_day=1e-9), 18) is None


def test_crossovers_scale_inversely_with_the_failure_rate():
    base = spares.inputs_for("baseline", 72.0, 1)
    for m in (18, 17):
        one = spares.crossover(base, m)
        three = spares.crossover(spares.inputs_for("three-times", 72.0, 1), m)
        # Not exactly a third: the checkpoint waste also moves with the rate.
        assert one / three == pytest.approx(3.0, rel=0.01)


def test_the_rule_of_thumb_is_close_and_always_short():
    inp = spares.inputs_for("baseline", 72.0, 1)
    assert spares.rule_of_thumb_hours(inp, 18) == pytest.approx(39.1, abs=0.05)
    assert spares.rule_of_thumb_hours(inp, 17) == pytest.approx(175.7, abs=0.05)
    for crews in (1, 2):
        for m in (18, 17):
            at = inp._replace(crews=crews)
            exact = spares.crossover(at, m)
            rough = spares.rule_of_thumb_hours(at, m)
            assert 0.75 * exact < rough < exact


def test_checkpoint_interval_and_waste_barely_move():
    rows = {r.trays_used: r for r in _table("baseline", 72)}
    assert [rows[m].tau_hours for m in (18, 17, 16)] == pytest.approx(
        [10.83, 11.14, 11.49], abs=0.005
    )
    assert [100 * rows[m].waste for m in (18, 17, 16)] == pytest.approx(
        [1.57, 1.53, 1.48], abs=0.005
    )


def test_the_stationary_chain():
    pi = spares.stationary(18, spares.TRAY_FAIL_PER_DAY / 24, 1 / 72, 1)
    assert len(pi) == 19 and sum(pi) == pytest.approx(1.0, abs=1e-12)
    assert pi[:4] == pytest.approx([0.8983, 0.0919, 0.0089, 0.0008], abs=5e-5)
    # Detailed balance on every edge.
    lam, mu = spares.TRAY_FAIL_PER_DAY / 24, 1 / 72
    for j in range(18):
        assert pi[j] * (18 - j) * lam == pytest.approx(pi[j + 1] * mu, rel=1e-9)
    # A crew per tray makes every tray independent: binomial.
    free = spares.stationary(18, lam, mu, 18)
    assert free[0] == pytest.approx((mu / (lam + mu)) ** 18, rel=1e-9)


def test_goodput_falls_with_repair_time_and_never_exceeds_the_share_used():
    for rate_id in spares.RATE_IDS:
        for m_index in range(4):
            g = [_table(rate_id, h)[m_index].goodput for h in spares.REPAIR_HOURS]
            assert g == sorted(g, reverse=True)
            assert g[0] < (18 - m_index) / 18


# --- the second implementation -------------------------------------------------


def test_the_tool_shares_only_constants_with_the_twin():
    import ast

    names = set()
    for node in ast.walk(ast.parse(TOOL_PATH.read_text())):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app"):
            assert node.module == "app.spares"
            names |= {a.name for a in node.names}
        if isinstance(node, ast.Import):
            assert not any(a.name.split(".")[0] in ("app", "twinkit") for a in node.names)
    assert names and all(n == n.upper() for n in names), names


@pytest.mark.parametrize("rate_id", spares.RATE_IDS)
@pytest.mark.parametrize("crews", spares.CREW_CHOICES)
def test_the_linear_solve_agrees_with_the_product_formula(rate_id, crews):
    lam = tool.LAM_H * tool.MULTIPLIERS[rate_id]
    for hours in spares.REPAIR_HOURS:
        mine = spares.stationary(18, lam, 1 / hours, crews)
        theirs = tool.down_shares(lam, hours, crews)
        assert mine == pytest.approx(theirs, abs=1e-12)
        rows = _table(rate_id, hours, crews)
        for r in rows:
            assert r.goodput == pytest.approx(
                tool.goodput(lam, hours, crews, r.trays_used), abs=1e-12
            )
            assert (r.tau_hours, r.waste) == pytest.approx(
                tool.young(r.trays_used * lam), rel=1e-12
            )


def test_the_tools_crossovers_agree():
    for rate_id in spares.RATE_IDS:
        for crews in spares.CREW_CHOICES:
            inp = spares.inputs_for(rate_id, 72.0, crews)
            for m in (18, 17):
                theirs = tool.crossover(tool.LAM_H * tool.MULTIPLIERS[rate_id], crews, m)
                assert spares.crossover(inp, m) == pytest.approx(theirs, abs=1e-6)


def test_youngs_waste_is_within_a_twentieth_of_a_point_of_the_exact_renewal_waste():
    worst = 0.0
    for rate_id in spares.RATE_IDS:
        for r in _table(rate_id, 72):
            rate = r.trays_used * tool.LAM_H * tool.MULTIPLIERS[rate_id]
            best = tool.best_interval(rate)
            exact = 1 - tool.efficiency(best, rate)
            assert 0 <= r.waste - exact < 5e-4
            assert best == pytest.approx(r.tau_hours, rel=0.02)
            worst = max(worst, r.waste - exact)
            # The crossovers do not move by a tenth of an hour.
        for m in (18, 17):
            lam = tool.LAM_H * tool.MULTIPLIERS[rate_id]
            assert tool.crossover(lam, 1, m, exact=True) == pytest.approx(
                tool.crossover(lam, 1, m), abs=0.1
            )
    assert worst > 0


def test_the_event_simulation_agrees_with_the_chain():
    """The spec asks for 0.002 on A(18) and A(17) at baseline and 72 h. It
    proposed 100,000 simulated years; 20,000 holds the same tolerance and
    keeps the suite quick. The tool's ``--simulate`` runs the full length."""
    sim = tool.simulate_chain(tool.LAM_H, 72.0, 1, years=20_000, seed=263)
    rows = {r.trays_used: r for r in _table("baseline", 72)}
    for m in (18, 17):
        assert tool.can_run(sim, m) == pytest.approx(rows[m].can_run, abs=0.002)


def test_playing_the_job_gives_the_closed_forms_goodput():
    """The closed form multiplies the share of time the job can run by one
    minus the waste. A simulation that plays work, checkpoints, interruptions,
    restarts and waiting measures goodput directly."""
    rows = {r.trays_used: r for r in _table("baseline", 72)}
    for m in (18, 17):
        got = tool.simulate_job(tool.LAM_H, 72.0, 1, m, years=20_000, seed=263 + m)
        assert got == pytest.approx(rows[m].goodput, abs=0.003)


def test_the_spec_documents_tables_are_the_tools():
    text = tool.DOC.read_text()
    block = text.split(tool.BEGIN, 1)[1].split(tool.END, 1)[0]
    assert block.strip() == tool.tables().strip()


# --- the route -------------------------------------------------------------------


def test_the_route_serves_the_grid_and_tags_every_input():
    body = TestClient(app).get("/api/spares").json()
    assert body["trays"] == 18 and body["custom"] is None
    assert len(body["cases"]) == 2 * 2 * 5
    assert {i["basis"] for i in body["inputs"]} == {"source", "derived", "estimate"}
    for i in body["inputs"]:
        assert i["note"]
        if i["id"] != "trays":
            assert i["basis"] in ("estimate", "derived")
    rate = next(i for i in body["inputs"] if i["id"] == "fail-per-day")
    assert "estimate" in rate["note"].lower() and rate["source"]["url"] == spares.LLAMA_URL
    default = next(
        c for c in body["cases"]
        if (c["rateId"], c["repairHours"], c["crews"]) == ("baseline", 72.0, 1)
    )
    assert [r["goodput"] for r in default["rows"]] == [0.8842, 0.9209, 0.8749, 0.8213]
    assert default["bestTraysUsed"] == 17
    assert default["downShares"] == [0.8983, 0.0919, 0.0089, 0.0008]
    cross = {(c["rateId"], c["crews"], c["fromTrays"]): c["repairHours"] for c in body["crossovers"]}
    assert cross[("baseline", 1, 18)] == 41.1 and cross[("baseline", 1, 17)] == 204.9
    assert cross[("three-times", 1, 18)] == 13.6 and cross[("three-times", 1, 17)] == 68.1
    assert "next rack" in body["question"]["prompt"]


def test_custom_inputs_and_their_bounds():
    client = TestClient(app)
    body = client.get("/api/spares?repairHours=168&failPerDay=0.00568305&crews=2").json()
    assert body["custom"]["rateId"] == "custom"
    assert [r["goodput"] for r in body["custom"]["rows"]] == pytest.approx(
        [0.4704, 0.7631, 0.8202, 0.7999], abs=2e-4
    )
    for bad in ("crews=0", "repairHours=0", "failPerDay=-1", "checkpointMin=0"):
        assert client.get(f"/api/spares?{bad}").status_code == 422


def test_every_level_serves_the_same_numbers():
    client = TestClient(app)
    bodies = [client.get(f"/api/spares?level={n}").json() for n in range(1, 6)]
    for b in bodies[1:]:
        assert b["cases"] == bodies[0]["cases"] and b["crossovers"] == bodies[0]["crossovers"]
    assert len({b["intro"] for b in bodies}) == 5
    assert len(bodies[0]["question"]["answer"]) > len(bodies[4]["question"]["answer"])


def test_the_default_trace_is_untouched():
    body = TestClient(app).get("/api/assemble").json()
    assert "spares" not in body
    assert [s["phase"] for s in body["trace"]] == [s.phase for s in simulate()]
