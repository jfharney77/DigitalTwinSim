"""Time remaining two ways (DCI-375): the table reproduces from the twin's
own stretches, the instantaneous column is the trace's own figure, and the
day trace is untouched."""

from __future__ import annotations

import json
import math
import pathlib

import pytest
from fastapi.testclient import TestClient

from app import estimate
from app.engine import simulate
from app.leveling import registry
from app.machines import MACHINES
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
FIXTURE = (pathlib.Path(__file__).resolve().parents[2]
           / "frontend" / "test" / "fixtures" / "estimate.json")


def _steps(machine="xps14", scenario=None):
    return [(s.package_watts + s.platform_watts, s.duration_seconds)
            for s in simulate(machine, scenario)]


def _hours(machine="xps14", scenario=None):
    q = f"?machine={machine}" + (f"&scenario={scenario}" if scenario else "")
    body = client.get("/api/estimate" + q).json()
    return {r["phase"] + ("" if i not in (4, 5) else "-pl2" if i == 4 else "-pl1"):
            [c["hours"] for c in r["columns"]] for i, r in enumerate(body["rows"])}


def test_estimate_module_is_pure():
    assert_engine_is_pure(estimate, also_ban=("random",))


def test_the_table_reproduces_from_the_twins_own_day():
    """Columns: now, 5, 30 and 60 minutes of averaging. Hours at the end of
    each stretch, to the two places the trace rounds to."""
    assert _hours() == {
        "lid": [38.89, 38.89, 38.89, 38.89],
        "boot": [1.99, 17.71, 32.21, 35.18],
        "idle": [21.31, 21.3, 24.19, 27.7],
        "call": [9.91, 9.91, 11.32, 13.97],
        "burst-pl2": [1.39, 6.38, 10.14, 12.98],
        "burst-pl1": [2.05, 3.32, 7.37, 10.24],
        "settle": [17.79, 16.45, 10.17, 11.47],
        "standby": [395.33, 395.33, 395.33, 390.85],
    }


def test_the_spec_sentence_holds():
    """A compile drops "now" from 9.9 to 1.4 hours and video puts it back at
    17.8, while the 30-minute average reads 11.3, 10.1, 7.4 and 10.2."""
    h = _hours()
    one = lambda v: round(v + 1e-9, 1)
    assert [one(h[k][0]) for k in ("call", "burst-pl2", "settle")] == [9.9, 1.4, 17.8]
    assert [one(h[k][2]) for k in ("call", "burst-pl2", "burst-pl1", "settle")] == [
        11.3, 10.1, 7.4, 10.2]
    # "Now" falls by a factor of seven; "typical" dips by about a third.
    assert h["call"][0] / h["burst-pl2"][0] == pytest.approx(7.13, abs=0.01)
    assert 1 - h["burst-pl1"][2] / h["call"][2] == pytest.approx(0.349, abs=0.001)
    # Twenty minutes into video the 30-minute figure still trails the truth.
    assert h["settle"][2] < 0.6 * h["settle"][0]


@pytest.mark.parametrize("machine,scenario", [
    ("xps14", None), ("xps13", None), ("xps14", "hot-bag"), ("xps13", "hot-bag"),
])
def test_no_averaging_is_the_traces_own_figure(machine, scenario):
    """At tau = 0 the estimate equals ``hours_remaining`` on every step."""
    trace = simulate(machine, scenario)
    steps = _steps(machine, scenario)
    rows = estimate.table(MACHINES[machine]["battery_wh"][0], steps, (0,))
    assert len(rows) == len(trace)
    for s, row in zip(trace, rows):
        assert row["columns"][0]["hours"] == s.hours_remaining
        assert row["battery_wh_remaining"] == s.battery_wh_remaining
        assert row["system_watts"] == s.system_watts


def test_the_average_is_the_exact_update_recomputed_here():
    steps = _steps()
    for tau_min in (5, 30, 60):
        avg = steps[0][0]
        for (watts, seconds), got in zip(steps, estimate.ewma(steps, tau_min * 60)):
            k = math.exp(-seconds / (tau_min * 60))
            avg = avg * k + watts * (1 - k)
            assert got == pytest.approx(avg, rel=1e-12)


def test_the_average_stays_between_the_draws_it_has_seen():
    steps = _steps()
    for tau in (1, 60, 300, 1800, 3600, 86_400):
        for i, avg in enumerate(estimate.ewma(steps, tau)):
            seen = [w for w, _ in steps[: i + 1]]
            assert min(seen) - 1e-12 <= avg <= max(seen) + 1e-12


def test_a_constant_draw_averages_to_itself():
    assert estimate.ewma([(4.0, 10), (4.0, 5000), (4.0, 1)], 1800) == [4.0, 4.0, 4.0]


def test_a_longer_memory_is_calmer_at_the_burst_and_slower_after_it():
    h = _hours()
    assert h["burst-pl1"][0] < h["burst-pl1"][1] < h["burst-pl1"][2] < h["burst-pl1"][3]
    # After twenty quiet minutes the 5-minute average has nearly caught up
    # and the 30-minute one has not.
    assert h["settle"][1] > 0.9 * h["settle"][0]
    assert h["settle"][2] < h["settle"][1]


def test_standby_is_shown_in_days_and_the_burst_as_hours_of_video():
    body = client.get("/api/estimate").json()
    assert body["standbyDays"] == 16.5  # 59.3 Wh / 0.15 W = 395.3 h
    # (45.5 - 3.4) W x 28 s + (30 - 3.4) W x 170 s = 1.584 Wh; / 3.4 W
    assert body["burstCostHours"] == 0.47
    assert body["typicalTauMinutes"] == 30 and body["tausMinutes"] == [0, 5, 30, 60]
    assert body["basis"] == "estimate"
    assert client.get("/api/estimate?scenario=hot-bag").json()["standbyDays"] is None


def test_nothing_drawn_gives_no_figure():
    assert estimate.hours(10.0, 0.0) is None
    assert estimate.hours(-1.0, 2.0) == 0.0


def test_unknown_machine_or_scenario_is_a_404():
    assert client.get("/api/estimate?machine=xps99").status_code == 404
    assert client.get("/api/estimate?scenario=nope").status_code == 404


def test_the_day_trace_is_not_changed():
    day = client.get("/api/day").json()
    assert "hoursRemainingTypical" not in day["trace"][0]
    assert [s["hoursRemaining"] for s in day["trace"]] == [
        38.89, 1.99, 21.31, 9.91, 1.39, 2.05, 17.79, 395.33]


def test_the_note_is_leveled_and_says_it_is_not_windows():
    texts = {lv: client.get(f"/api/estimate?level={lv}").json()["note"] for lv in range(1, 6)}
    assert len(set(texts.values())) == 5
    assert len(texts[1]) > len(texts[5])
    assert all("Windows" in t for t in texts.values())
    assert estimate.NOTE in registry()


def expected_fixture() -> dict:
    """What the frontend's own estimator is tested against (test/estimate.test.ts)."""
    out = {}
    for machine, scenario in (("xps14", None), ("xps13", None), ("xps14", "hot-bag")):
        q = f"?machine={machine}" + (f"&scenario={scenario}" if scenario else "")
        key = machine + (f"+{scenario}" if scenario else "")
        day = client.get("/api/day" + q).json()
        out[key] = {
            "trace": [
                {k: s[k] for k in ("phase", "systemWatts", "durationSeconds",
                                   "batteryWhRemaining", "hoursRemaining")}
                for s in day["trace"]
            ],
            "estimate": client.get("/api/estimate" + q).json(),
        }
    return out


def test_the_frontend_fixture_is_todays_answer():
    """Regenerate with:
    .venv/bin/python -c "import json,tests.test_estimate as t; \
t.FIXTURE.write_text(json.dumps(t.expected_fixture(), indent=1) + '\\n')"
    """
    assert json.loads(FIXTURE.read_text()) == expected_fixture()
