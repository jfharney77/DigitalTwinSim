"""DCI-203: the deadline-or-buffer reading of the loop. The tables are pinned
here and checked against the independent working in
``tools/thor_chunk_tables.py``."""

from __future__ import annotations

import ast
import importlib.util
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import chunking as c
from app.engine import arithmetic, simulate, work_us_at_cap
from app.leveling import leveled
from app.main import app

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "thor_chunk_tables.py"
_spec = importlib.util.spec_from_file_location("thor_chunk_tables", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

MODES = {m.id: m for m in c.plan_table()}


def plan(mode: str, h: int):
    return MODES[mode].plans[h - 1]


def test_the_synchronous_miss_rate_is_a_tail_probability():
    assert c.sync_limit_ms() == 43.0
    assert c.sync_miss_probability(0.04, 39.9) == pytest.approx(0.0307, abs=1e-4)
    assert tool.simulated_miss(0.04, 39.9) == pytest.approx(0.0307, abs=0.002)


@pytest.mark.parametrize(
    "sigma, maxn, clock",
    [(0.02, 0.00009, 0.996), (0.04, 0.0307, 0.907), (0.08, 0.175, 0.746)],
)
def test_the_miss_table(sigma, maxn, clock):
    assert c.sync_miss_probability(sigma, 39.9) == pytest.approx(maxn, abs=5e-4)
    # The spec prints 90.7% from 45.34 ms; whole-microsecond stages give
    # 45.342 ms and 90.76%.
    assert c.sync_miss_probability(sigma, 45.342) == pytest.approx(clock, abs=1e-3)
    assert tool.p_miss(sigma, 39.9) == c.sync_miss_probability(sigma, 39.9)


def test_the_acceptance_plans():
    assert c.chunk_plan(1, 39.9).average_watts == arithmetic().average_watts == 101.54
    assert c.chunk_plan(2, 39.9).average_watts == 72.80
    assert plan("90w", 1).feasible is False
    assert plan("90w", 1).average_watts is None


@pytest.mark.parametrize(
    "mode, h, duty, watts, mean, top",
    [
        ("maxn", 1, 0.80, 101.54, 50, 50),
        ("maxn", 2, 0.40, 72.80, 75, 100),
        ("maxn", 4, 0.20, 58.42, 125, 200),
        ("maxn", 16, 0.05, 47.64, 425, 800),
        ("120w-clock", 1, 0.91, 109.38, 100, 100),
        ("120w-clock", 2, 0.45, 76.72, 125, 150),
        ("90w", 2, 0.51, 68.32, 125, 150),
        ("70w", 2, 0.65, 62.25, 125, 150),
        ("70w", 4, 0.33, 53.15, 175, 250),
    ],
)
def test_the_chunked_table(mode, h, duty, watts, mean, top):
    p = plan(mode, h)
    assert p.gpu_duty == pytest.approx(duty, abs=0.006)
    assert (p.average_watts, p.mean_age_ms, p.max_age_ms) == (watts, mean, top)


@pytest.mark.parametrize("mode", tool.MODES)
def test_the_independent_script_agrees_on_every_interval(mode):
    for h in range(1, c.H_MAX + 1):
        ours, theirs = plan(mode, h), tool.plan(h, mode)
        if theirs is None:
            assert ours.average_watts is None, (mode, h)
            continue
        duty, watts, mean, top = theirs
        assert ours.average_watts == pytest.approx(watts, abs=0.01), (mode, h)
        assert (ours.mean_age_ms, ours.max_age_ms) == (mean, top), (mode, h)
        assert ours.gpu_duty == pytest.approx(duty, abs=0.001), (mode, h)


def test_times_and_energy_come_from_the_engine():
    assert c.inference_ms() == arithmetic().onboard_inference_us / 1000
    assert c._other_uj() + c.inference_uj() + 3_100 * 42 == arithmetic().energy_per_cycle_uj
    non_model = (arithmetic().work_us - arithmetic().onboard_inference_us) / 1000
    for cap in (90, 70):
        assert c.capped_inference(cap)[0] + non_model == work_us_at_cap(cap) / 1000


def test_the_buffer_holds_to_38_at_the_median_and_not_beyond():
    for mode in ("maxn", "120w-clock", "90w", "70w"):
        assert not any(p.runs_dry for p in MODES[mode].plans[:38]), mode
    assert MODES["70w"].max_replan_interval == 38
    assert plan("70w", 39).runs_dry
    # With a spread, "never" is not true at the far end: h = 38 at 70W.
    assert 1e-6 < plan("70w", 38).underrun_probability < 3e-6
    # At h = 2 it is more than 40 standard deviations away.
    z = math.log(c.dry_limit_ms(2, 40, 50) / c.capped_inference(70)[0]) / 0.08
    assert z > 42


def test_a_shorter_chunk_or_faster_actions_shorten_the_buffer():
    got = {
        (b.horizon, b.actions_per_second): (b.max_h_maxn, b.max_h_70w)
        for b in c.buffer_setups()
    }
    assert got == {(40, 20): (39, 38), (16, 20): (15, 14),
                   (40, 30): (38, 37), (16, 30): (14, 13)}


def test_power_falls_as_one_over_h():
    floor = plan("maxn", 2).average_watts * 2 - plan("maxn", 1).average_watts
    excess = plan("maxn", 1).average_watts - floor
    for h in (4, 8, 16, 38):
        assert plan("maxn", h).average_watts == pytest.approx(floor + excess / h, abs=0.02)


def test_correlation_leaves_the_rate_and_lengthens_the_runs():
    rows = [c.correlated_misses(r) for r in (0.0, 0.9, 0.99)]
    assert len({r.miss_probability for r in rows}) == 1
    assert rows[0].two_in_a_row_probability == pytest.approx(rows[0].miss_probability ** 2)
    assert rows[0].mean_run_ticks < rows[1].mean_run_ticks < rows[2].mean_run_ticks
    for row in rows:
        p, two = tool.two_state(row.persistence)
        # Persistent states give a short simulation few independent spells.
        assert p == pytest.approx(row.miss_probability, abs=0.006)
        assert two == pytest.approx(row.two_in_a_row_probability, abs=0.003)


def test_a_rare_long_stall_sets_the_underrun_floor():
    assert tool.stall_dry_probability(2, "70w") == pytest.approx(0.001)
    assert plan("70w", 2).underrun_probability == 0


def test_the_module_is_pure():
    tree = ast.parse(Path(c.__file__).read_text())
    imported = {
        (n.module or "").split(".")[0]
        for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
    } | {
        a.name.split(".")[0]
        for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names
    }
    assert not imported & {"random", "time", "datetime", "os", "fastapi", "asyncio"}


def test_the_default_trace_and_arithmetic_carry_none_of_it():
    assert simulate()[-1].deadlines_missed == 0
    assert "chunking" not in type(arithmetic()).model_fields


def test_the_endpoint_serves_every_level():
    client = TestClient(app)
    intros = []
    for level in range(1, 6):
        body = client.get(f"/api/chunking?level={level}").json()
        assert [m["id"] for m in body["modes"]] == ["maxn", "120w-clock", "90w", "70w", "n16"]
        assert all(len(m["plans"]) == 40 for m in body["modes"])
        assert body["buffers"][0]["maxH70w"] == 38
        intros.append(body["intro"])
    assert len(intros[0]) > len(intros[4])
    assert leveled(c.chunking(), 3).intro == intros[2]
