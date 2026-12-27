"""Drive health and the SmartFail choice (DCI-268).

``app/drivehealth.py`` uses closed forms. ``tools/h710_smart_backtest.py``
imports nothing from the backend: it solves the chain's linear systems and
simulates one chassis event by event (seed 268). The catalog spec's tables,
which hold the fleet's mix fixed under every policy and use a 1.5 % fleet
rate, are pinned beside the served figures, which let each policy settle
and use a rate Backblaze reports.
"""

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import drivehealth as H
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

SCRIPT = Path(__file__).resolve().parents[3] / "tools" / "h710_smart_backtest.py"
_spec = importlib.util.spec_from_file_location("h710_smart_backtest", SCRIPT)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

client = TestClient(app)
SPEC = H.calibrate(H.AFR_SPEC)


def test_module_is_pure():
    assert_engine_is_pure(H, also_ban=("random",))


def test_what_a_flag_is_worth_is_computed_from_the_two_fractions():
    flagged, clean = H.bayes(H.AFR_SPEC)
    assert flagged == pytest.approx(0.218, abs=5e-4)   # spec: 21.8 %
    assert clean == pytest.approx(0.0037, abs=5e-5)    # spec: 0.37 %
    assert flagged / clean == pytest.approx(59, abs=0.5)
    # Move an anchor and the answer moves.
    assert H.bayes(0.0157)[0] == pytest.approx(0.2256, abs=5e-5)
    assert H.bayes(H.AFR_SPEC, hit=0.5)[0] < flagged


def test_the_calibration_and_its_closure():
    k = SPEC
    assert (k.pi_h, k.pi_f, k.pi_g) == pytest.approx((0.958, 0.035, 0.007))
    assert k.lam_h == pytest.approx(0.00365, abs=5e-6)
    assert k.lam_f == pytest.approx(0.1096, abs=5e-5)
    assert k.lam_g == pytest.approx(1.096, abs=5e-4)
    assert k.a == pytest.approx(0.0208, abs=5e-5)
    assert k.b == pytest.approx(0.259, abs=5e-4)
    assert (k.absorb_g, k.absorb_f) == pytest.approx((0.846, 0.578), abs=5e-4)
    # The rates give back the fleet rate and the share of failures flagged.
    total = k.pi_h * k.lam_h + k.pi_f * k.lam_f + k.pi_g * k.lam_g
    assert total == pytest.approx(k.p)
    assert (k.pi_f * k.lam_f + k.pi_g * k.lam_g) / total == pytest.approx(H.HIT_RATE)
    # New flags a year per chassis, and the closure the spec states:
    # true retirements under "any flag" are the flagged share of failures.
    flags = 60 * k.pi_h * k.a
    assert flags == pytest.approx(1.194, abs=5e-4)
    assert flags * k.absorb_f == pytest.approx(0.767 * 0.90, abs=1e-9)
    # Independent: the mix is the stationary mix of the tool's generator.
    assert tool.slot_mix(tool.rates(0.015), "wait") == pytest.approx([0.958, 0.035, 0.007])
    assert tool.absorb(tool.rates(0.015)) == pytest.approx((k.absorb_f, k.absorb_g))


SPEC_COSTS = {0: (0.900, 0.996, 1.271), 0.25: (1.125, 1.106, 1.324), 0.5: (1.350, 1.216, 1.376),
              1: (1.800, 1.436, 1.481), 2: (2.700, 1.876, 1.691), 4: (4.500, 2.756, 2.110)}


def test_the_specs_tables_with_the_mix_held_fixed():
    rows = {n: H.policy_rates(n, SPEC, steady=False) for n in H.POLICIES}
    assert (rows["wait"].unplanned, rows["growth"].unplanned, rows["any-flag"].unplanned) == pytest.approx(
        (0.90, 0.44, 0.21), abs=5e-3)
    assert (rows["growth"].retirements, rows["any-flag"].retirements) == pytest.approx((0.54, 1.19), abs=5e-3)
    assert (rows["growth"].false_retirements, rows["any-flag"].false_retirements) == pytest.approx(
        (0.08, 0.50), abs=5e-3)
    for u, want in SPEC_COSTS.items():
        got = H.policy_costs(u, SPEC, steady=False)
        assert (got["wait"], got["growth"], got["any-flag"]) == pytest.approx(want, abs=1e-3), u
    cross = [H.crossover(a, b, SPEC, steady=False) for a, b in
             (("growth", "wait"), ("any-flag", "wait"), ("any-flag", "growth"))]
    assert cross == pytest.approx([0.210, 0.538, 1.195], abs=5e-4)
    # With the mix held fixed, the fleet lines are the per-drive rule's.
    assert cross[0] == pytest.approx(H.rule_crossover(SPEC.absorb_g))
    assert cross[1] == pytest.approx(H.rule_crossover(SPEC.absorb_f))
    assert cross[2] == pytest.approx(H.watch_crossover(SPEC))
    now, intercept, slope = H.watch_costs(SPEC)
    assert (now, intercept, slope) == pytest.approx((0.889, 0.659, 0.193), abs=5e-4)
    assert H.threshold(0.2095) == pytest.approx(SPEC.absorb_g, abs=1e-3)


def test_letting_each_policy_settle_moves_the_lines():
    """A retired drive's bay holds a new clean drive, so under "any flag"
    all sixty are clean: 60 x 0.365 % = 0.219 unplanned failures a year, not
    0.958 x that. The tool gets the same from a linear solve and, inside
    its noise, from simulation."""
    k = tool.rates(0.015)
    for name, unplanned, retire in (("wait", 0.900, 0.0), ("growth", 0.443, 0.548), ("any-flag", 0.219, 1.247)):
        mine = H.policy_rates(name, SPEC)
        assert (mine.unplanned, mine.retirements) == pytest.approx((unplanned, retire), abs=5e-4)
        theirs = tool.policy(k, name)
        assert (mine.unplanned, mine.retirements, mine.false_retirements) == pytest.approx(
            (theirs["unplanned"], theirs["retire"], theirs["needless"]), rel=1e-9)
        sim = tool.simulate(k, name, 1500.0, 268)
        print(name, "simulated", round(sim["unplanned"], 3), round(sim["retire"], 3))
        assert sim["unplanned"] == pytest.approx(unplanned, rel=0.08)
        assert sim["retire"] == pytest.approx(retire, rel=0.08, abs=1e-9)
    cross = [H.crossover(a, b, SPEC) for a, b in
             (("growth", "wait"), ("any-flag", "wait"), ("any-flag", "growth"))]
    assert cross == pytest.approx([0.226, 0.627, 1.445], abs=5e-4)
    assert cross == pytest.approx([tool.cross(k, a, b) for a, b in
                                   (("growth", "wait"), ("any-flag", "wait"), ("any-flag", "growth"))], abs=1e-6)
    # The order of the three lines is the same either way.
    assert cross[0] < cross[1] < cross[2]


def test_durability_is_not_the_reason_unless_the_drives_share_a_lot():
    p = H.AFR_SPEC
    largest = H.rebuild_hours(24, 200)
    assert largest == pytest.approx(33.33, abs=0.01)
    # Spec's table, which uses (x^2)/2: 3.3e-7, 5.7e-6, 2.6e-5 per failure.
    for hours, want in ((8, 3.3e-7), (largest, 5.7e-6), (72, 2.6e-5)):
        assert H.exposure(hours, p) == pytest.approx(want, rel=0.03)
        assert H.exposure(hours, p) == pytest.approx(tool.two_more(hours, p, [1.0] * 59), rel=0.03)
    assert H.exposure(largest, p) * 0.90 == pytest.approx(5.1e-6, rel=0.02)
    # "A hundredfold" takes all 59 other drives failing ten times faster.
    whole = H.exposure(largest, p, fast=59, factor=10)
    assert whole == pytest.approx(5.7e-4, rel=0.04)
    assert whole / H.exposure(largest, p) == pytest.approx(98, abs=1)
    # The scenario's lot is fifteen drives: fourteen others. About tenfold.
    lot = H.exposure(largest, p, fast=14, factor=10)
    assert lot / H.exposure(largest, p) == pytest.approx(9.8, abs=0.1)
    assert lot == pytest.approx(tool.two_more(largest, p, [1.0] * 45 + [10.0] * 14), rel=0.05)
    # At thirty times the exact figure is 4.8e-3; the spec's 5.1e-3 is (x^2)/2.
    assert H.exposure(largest, p, fast=59, factor=30) == pytest.approx(4.77e-3, rel=0.01)


def test_classify_reads_seven_days_of_three_counters():
    S = H.SmartSnapshot
    assert H.classify((S(0), S(1))) is H.Health.CLEAN
    assert H.classify(tuple(S(t, r187=2) for t in range(10))) is H.Health.FLAGGED
    grew = tuple(S(t, r197=max(0, t - 3)) for t in range(6))
    assert H.classify(grew) is H.Health.GROWING
    held = grew + tuple(S(t, r197=2) for t in range(6, 6 + 8))
    assert H.classify(held) is H.Health.FLAGGED       # last rise is over a week old
    timeouts = tuple(S(t, r188=t) for t in range(5))  # 187 and 188 flag but do not count as growth
    assert H.classify(timeouts) is H.Health.FLAGGED


def test_the_batch_alarm_bound():
    assert H.poisson_bound(0.089) == 1 and H.poisson_bound(3.0) == 8
    assert H.batch_bound(15, SPEC) == 1          # two events in thirty days alarm a lot of fifteen
    assert H.batch_bound(600, SPEC) > 1


@pytest.mark.parametrize("u", H.U_VALUES)
def test_the_scheduler_never_overlaps_and_never_repeats_a_node(u):
    days, jobs = H.run_scenario(u, H.calibrate(H.AFR[H.AFR_DEFAULT]))
    assert len(days) == 31 and all(len(d.states) == 60 for d in days)
    for first, second in zip(jobs, jobs[1:]):
        assert second.start >= first.end                      # one at a time
        if second.node == first.node:
            assert second.start > first.end                   # not back to back
    for d in days:
        assert d.states.count("S") <= 1
        assert (d.running is not None) == ("S" in d.states)


def test_the_scenario_the_spec_describes():
    days, jobs = H.run_scenario(1.0, H.calibrate(H.AFR[H.AFR_DEFAULT]))
    assert set(days[0].states) == {"H", "F"} and days[0].states.count("F") == 2
    grow = next(x for x in days[12].decisions if x.drive == "n3-d07")
    assert (grow.state, grow.decision) == ("G", "retire") and "starts day 13" in grow.reason
    assert not any(x.state == "G" for x in days[11].decisions)
    assert (jobs[0].drive, jobs[0].start, jobs[0].end) == ("n3-d07", 13, 15)
    assert not days[19].alarm and days[20].alarm and days[20].batch_events == 2
    # The alarm turns a watched static flag in the same lot into a retirement.
    assert next(x for x in days[19].decisions if x.drive == "n3-d02").decision == "watch"
    assert next(x for x in days[20].decisions if x.drive == "n3-d02").decision == "retire"
    assert next(x for x in days[30].decisions if x.drive == "n1-d04").decision == "watch"
    assert [j.drive for j in jobs] == ["n3-d07", "n3-d11", "n3-d02"]
    # Where an unplanned rebuild costs two drives, static flags go first.
    _, costly = H.run_scenario(2.0, H.calibrate(H.AFR[H.AFR_DEFAULT]))
    assert [j.drive for j in costly][:2] == ["n1-d04", "n3-d02"]
    # Where it costs nothing, only the alarm retires anything.
    free_days, free = H.run_scenario(0.0, H.calibrate(H.AFR[H.AFR_DEFAULT]))
    assert free[0].start == 21
    assert next(x for x in free_days[12].decisions if x.drive == "n3-d07").decision == "watch"


def test_the_route_serves_the_settled_figures_at_a_rate_backblaze_reports():
    body = client.get("/api/drive-health").json()
    assert body == client.get("/api/drive-health?afr=1.57").json()
    assert client.get("/api/drive-health?afr=1.5").status_code == 422
    assert (body["failIfFlagged"], body["failIfClean"]) == (0.2256, 0.00386)
    assert body["crossovers"] == {"growthBeatsWaiting": 0.221, "anyFlagBeatsWaiting": 0.607,
                                  "anyFlagBeatsGrowth": 1.392}
    assert body["ruleCrossovers"] == {"growing": 0.205, "flagged": 0.519, "watch": 1.146}
    assert [(p["id"], p["unplanned"], p["retirements"], p["needless"]) for p in body["policies"]] == [
        ("wait", 0.942, 0.0, 0.0), ("growth", 0.464, 0.57, 0.085), ("any-flag", 0.229, 1.28, 0.526)]
    assert [r["cheapest"] for r in body["runs"]] == ["wait", "growth", "growth", "growth", "any-flag", "any-flag"]
    for run in body["runs"]:
        assert run["cheapest"] == min(run["costs"], key=run["costs"].get)
    sourced = {a["id"] for a in body["anchors"] if a["sourced"]}
    assert sourced == {"hit", "false_alarm", "afr"}
    assert all(a["basis"] == "estimate" for a in body["anchors"] if not a["sourced"])
    assert body["exposure"][1]["largestDrive"] and body["exposure"][1]["windowHours"] == 33.3
    # Nothing here reaches the trace.
    assert len(simulate()) == 7


def test_the_tools_fit_recovers_the_rates_it_was_fed():
    """The fit has not been run on Backblaze's data. This checks only that it
    reads back the model's own rates from days the model generated."""
    got = tool.self_test(seed=268, drives=4000, n_days=900)
    k = tool.rates(0.015)
    print({key: round(got[key], 4) for key in ("lh", "lf", "lg", "a", "b")}, got["failures"], "failures")
    for key in ("lh", "lf", "lg", "a", "b"):
        assert got[key] == pytest.approx(k[key], rel=0.35), key


def test_the_frontends_options_are_the_backends():
    import json

    front = Path(__file__).resolve().parents[2] / "frontend"
    assert json.loads((front / "static.json").read_text())["params"]["afr"] == list(H.AFR)


# --- The backtest on Backblaze's Q3 2026 data (2026-12-26) ------------------------

SUMMARY = Path(__file__).resolve().parents[2] / "data" / "backblaze_2026q3_smart_fit.json"


def test_the_backtest_constants_are_the_derived_summary():
    import json
    s = json.loads(SUMMARY.read_text())
    q = H.BACKTEST_Q3_2026
    assert (q["first_day"], q["last_day"]) == (s["first_day"], s["last_day"])
    for key in ("drives", "drive_days", "failures", "failures_with_history", "p", "hit",
                "false_alarm", "static_per_growing", "growing_faster"):
        assert q[key] == s[key], key
    assert (q["pi_f"], q["pi_g"]) == (s["mix"]["pi_f"], s["mix"]["pi_g"])
    for mine, theirs in (("lam_h", "lh"), ("lam_f", "lf"), ("lam_g", "lg"), ("a", "a"), ("b", "b")):
        assert q[mine] == s["fitted"][theirs], mine
    assert (q["h_to_flag"], q["f_to_g"]) == (s["transitions"]["h_to_flag"], s["transitions"]["f_to_g"])
    for k in ("f", "g", "fg"):
        assert q[f"precision_{k}"] == s["precision"][k.upper()]
        assert q[f"recall_{k}"] == s["recall"][k.upper()]
    assert q["lead_median"] == s["lead_days"]["median"]
    assert s["source"]["file"] == H.BACKBLAZE_Q3_2026_FILE
    assert s["source"]["page"] == H.BACKBLAZE_DATA
    assert s["size_tb"] == [2.0, 24.0] == [float(min(H.HDD_SIZES_TB)), float(max(H.HDD_SIZES_TB))]


def test_the_summary_is_self_consistent():
    import json
    s = json.loads(SUMMARY.read_text())
    days = s["state_drive_days"]
    fails = s["state_failures"]
    assert sum(fails.values()) <= s["failures"]
    total = sum(days.values())
    assert s["mix"]["pi_f"] == pytest.approx(days["F"] / total)
    assert s["fitted"]["lg"] == pytest.approx(365 * fails["G"] / days["G"])
    assert s["p"] == pytest.approx(365 * s["failures"] / s["drive_days"])
    # Backblaze's own page for the quarter: 1.30 % over the whole fleet. The
    # 2-to-24 TB slice sits close to it.
    assert 0.011 < s["p"] < 0.014
    num, den = s["precision_counts"]["G"]
    assert s["precision"]["G"] == pytest.approx(num / den)


def test_the_backtest_shares_the_fits_rate_estimates():
    """The streaming backtest and the original ``fit`` read days the same way."""
    k = tool.rates(0.015)
    days = tool.synthetic_days(k, drives=1500, n_days=300, seed=26)
    a = tool.fit(days)
    b = tool.backtest((str(i), d) for i, d in enumerate(days))
    for key in ("lh", "lf", "lg", "a", "b"):
        assert b["fitted"][key] == pytest.approx(a[key], rel=1e-12), key
    assert b["drive_days"] == sum(len(d) for d in days)


def test_precision_recall_and_lead_by_hand():
    """Two drives over 40 days. D1 is clean until day 10, when one sector is
    reallocated (SMART 5 rises, which already counts as growing), then from
    day 20 its pending sectors rise daily, and it fails on day 30. D2 stays
    clean."""
    days = []
    for n in range(40):
        today = {"D2": dict(failure="0", smart_5_raw="0", smart_187_raw="0", smart_188_raw="0",
                            smart_197_raw="0", smart_198_raw="0")}
        if n <= 30:
            today["D1"] = dict(failure="1" if n == 30 else "0",
                               smart_5_raw="1" if n >= 10 else "0", smart_187_raw="0",
                               smart_188_raw="0", smart_197_raw=str(max(0, n - 19)),
                               smart_198_raw="")
        days.append((f"d{n}", today))
    r = tool.backtest(days, horizon=30)
    assert r["failures"] == 1 and r["failures_with_history"] == 1
    assert r["recall"] == {"F": 1.0, "G": 1.0, "FG": 1.0}
    assert r["lead_days"]["median"] == 20.0          # first growing day 10, failed day 30
    # Every flagged drive-day of D1 is within 30 days of its failure.
    assert r["precision"]["FG"] == 1.0
    assert r["hit"] == 1.0 and r["false_alarm"] == 0.0


def test_the_backtest_route_regenerates_the_tables():
    r = client.get("/api/drive-health/backtest").json()
    assert r["quarter"] == "Q3 2026" and r["failures"] == 1102
    rows = {x["id"]: x for x in r["rows"]}
    assert rows["hit"]["assumed"] == 76.7 and rows["hit"]["measured"] == pytest.approx(83.9, abs=0.05)
    assert rows["split"]["assumedBasis"] == "estimate"
    k = H.backtest_rates()
    assert r["crossovers"]["growthBeatsWaiting"] == round(H.crossover("growth", "wait", k), 3)
    # The served default did not move.
    assert r["servedCrossovers"] == client.get("/api/drive-health").json()["crossovers"]
    # Pinned, to show what the refit says: growth from about a quarter of a
    # drive, any flag only past more than a drive.
    assert r["crossovers"] == {"growthBeatsWaiting": 0.262, "anyFlagBeatsWaiting": 1.364,
                               "anyFlagBeatsGrowth": 3.488}
    assert r["failIfFlagged"] == pytest.approx(0.107, abs=5e-4)
