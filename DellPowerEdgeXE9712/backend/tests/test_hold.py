"""DCI-374: hold the rack or run the survivors. The ledger reproduces from
the scenario's own repair delay, the break-even is (g / G) x T for any
inputs, a whole-domain job has no survivors' option, and no trace moved."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.hold
from app import engine
from app.engine import simulate
from app.hold import (
    GPUS,
    REPAIR_WAIT_S,
    SURVIVOR_GPUS,
    breakeven_restart,
    breakeven_wait,
    hold,
    hold_cost,
    row,
    survivor_cost,
)
from app.leveling import registry
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)
T_H = 5530 / 3600


def test_hold_module_is_pure():
    assert_engine_is_pure(app.hold, also_ban=("random",))


def test_the_wait_is_the_delay_the_scenario_adds():
    """Read from the two traces, and equal to the engine's own constant."""
    ready = lambda s: next(x.elapsed_seconds for x in simulate(s) if x.phase == "ready")
    assert REPAIR_WAIT_S == ready("coolant-fault") - ready("nominal") == 5530
    assert REPAIR_WAIT_S == engine._REPAIR_DELAY_S
    assert hold().wait_minutes == 92.2


def test_the_rack_is_eighteen_trays_of_four_with_one_out():
    assert (GPUS, SURVIVOR_GPUS) == (72, 68)
    trace = simulate("coolant-fault")
    assert max(s.gpus_in_domain for s in trace) == GPUS
    assert next(s.gpus_powered for s in trace if s.phase == "held") == SURVIVOR_GPUS


@pytest.mark.parametrize("restart, survivors, saving", [
    (5, 18.3, 92.3), (15, 30.3, 80.3), (45, 66.3, 44.3),
])
def test_the_table(restart, survivors, saving):
    """Recomputed here from G = 72, g = 64 and T = 5,530 s."""
    lost = (72 - 64) * T_H + 72 * restart / 60
    assert round(lost, 1) == survivors
    assert round(72 * T_H - lost, 1) == saving
    r = row(64, restart)
    assert (r.survivors_gpu_hours, r.saving_gpu_hours, r.verdict) == (
        survivors, saving, "run-survivors")
    assert r.waiting_gpu_hours == 12.3 and r.moving_gpu_hours == round(72 * restart / 60, 1)


def test_holding_idles_110_6_gpu_hours():
    assert round(hold_cost(72, T_H), 1) == 110.6
    assert hold().hold_gpu_hours == 110.6


def test_break_even_is_81_9_minutes_not_82():
    """(64 / 72) x 92.17 min = 81.93 min. At 82 minutes holding is already
    ahead, by a tenth of a GPU-hour."""
    h = hold()
    assert h.breakeven_restart_minutes == 81.9
    assert breakeven_restart(64, 72, T_H) * 60 == pytest.approx(81.926, abs=0.001)
    assert breakeven_restart(64, 72, T_H) / T_H == pytest.approx(0.889, abs=0.001)
    assert row(64, 81).verdict == "run-survivors"
    assert row(64, 82).verdict == "hold" and row(64, 82).saving_gpu_hours == -0.1


def test_a_fifteen_minute_restart_pays_for_waits_over_about_17_minutes():
    assert breakeven_wait(64, 72, 0.25) * 60 == pytest.approx(16.875)
    assert hold().breakeven_wait_minutes == 16.9
    assert hold(wait_min=17).verdict == "run-survivors"
    assert hold(wait_min=16).verdict == "hold"


def test_a_job_that_can_use_all_68_moves_the_line_in_its_favour():
    assert hold(job_gpus=68).breakeven_restart_minutes == 87.0  # 68/72 x 92.17
    assert row(68, 15).survivors_gpu_hours == 24.1  # 4 x 1.536 + 18


def test_a_whole_domain_job_has_no_survivors_option():
    h = hold(whole_domain=True)
    assert h.result is None and h.verdict == "hold"
    assert h.breakeven_restart_minutes is None and h.breakeven_wait_minutes is None
    assert h.hold_gpu_hours == 110.6
    body = client.get("/api/hold?whole_domain=true").json()
    assert body["result"] is None and body["verdict"] == "hold"
    assert "72" in body["wholeDomainReason"]


def test_break_even_is_g_over_G_times_T_for_any_inputs():
    """A sweep, not Hypothesis (this backend's environment does not carry
    it): every job size from 1 to 71 GPUs, waits from a minute to eleven
    days, and restart times from zero to four times the break-even."""
    gpus, checked = 72, 0
    for g in range(1, gpus):
        for wait_s in (60, 601, 5530, 86_400, 1_000_003):
            wait_h = wait_s / 3600
            even = breakeven_restart(g, gpus, wait_h)
            assert even == pytest.approx(g / gpus * wait_h)
            # At the break-even the two costs are the same number.
            assert survivor_cost(gpus, g, wait_h, even) == pytest.approx(
                hold_cost(gpus, wait_h))
            # The two break-evens are one line seen from both axes.
            assert breakeven_wait(g, gpus, even) == pytest.approx(wait_h)
            # Either side of it, the cheaper choice is the one the rule names.
            for k in (0, 0.25, 0.5, 0.999, 1.001, 2, 4):
                diff = hold_cost(gpus, wait_h) - survivor_cost(gpus, g, wait_h, k * even)
                assert (diff > 0) == (k < 1), (g, wait_s, k)
                checked += 1
    assert checked == 71 * 5 * 7


def test_exactly_even_reads_even():
    # 72 GPUs, a 36-GPU job, a 60-minute wait: break-even is 30 minutes.
    assert row(36, 30, wait_s=3600).verdict == "even"
    assert row(36, 30, wait_s=3600).saving_gpu_hours == 0


def test_the_grid_answers_every_choice_the_panel_offers():
    h = hold()
    assert len(h.grid) == 2 * 25
    assert {r.job_gpus for r in h.grid} == {64, 68}
    assert h.result in h.grid
    for r in h.grid:
        assert r.survivors_gpu_hours == pytest.approx(
            r.waiting_gpu_hours + r.moving_gpu_hours, abs=0.11)


def test_the_endpoint_validates_and_defaults():
    body = client.get("/api/hold").json()
    assert (body["jobGpus"], body["restartMinutes"], body["basis"]) == (64, 15, "estimate")
    assert body["result"]["savingGpuHours"] == 80.3
    assert client.get("/api/hold?job_gpus=69").status_code == 422
    assert client.get("/api/hold?restart_min=-1").status_code == 422
    assert all(s["url"].startswith("https://") for s in body["sources"])


def test_the_prose_is_leveled_and_says_what_is_assumed():
    intros = {lv: client.get(f"/api/hold?level={lv}").json()["intro"] for lv in range(1, 6)}
    why = {lv: client.get(f"/api/hold?level={lv}").json()["wholeDomainReason"] for lv in range(1, 6)}
    assert len(set(intros.values())) == 5 and len(set(why.values())) == 5
    assert len(intros[1]) > len(intros[5]) and len(why[1]) > len(why[5])
    assert app.hold.INTRO in registry() and app.hold.WHOLE_DOMAIN in registry()
    assert any("assumptions" in a for a in hold().assumptions)


def test_no_trace_moved():
    """The ledger reads the traces and changes neither."""
    assert [s.elapsed_seconds for s in simulate("coolant-fault")][5:8] == [5500, 5590, 5680]
    assert "hold" not in client.get("/api/poweron?scenario=coolant-fault").json()


FIXTURE = (
    __import__("pathlib").Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "hold.json"
)


def test_the_frontend_fixture_is_todays_answer():
    """Regenerate with:
    .venv/bin/python -c "import json,tests.test_hold as t; \
t.FIXTURE.write_text(json.dumps(t.client.get('/api/hold').json(), indent=1) + '\\n')"
    """
    import json

    assert json.loads(FIXTURE.read_text()) == client.get("/api/hold").json()
