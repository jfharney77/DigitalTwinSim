"""A mix of work (TI-004): 70 Wh over the time-weighted watts."""

from __future__ import annotations

import itertools

import pytest
from fastapi.testclient import TestClient

import app.power
from app.main import app as api
from app.mix import EQUAL_THIRDS, SCREENS, mix
from app.power import MIX_WORKLOADS, claim_for, max_share_for, mix_hours, workload_hours
from app.profiles import CLAIMS

MACHINES = ("ds14260", "ds16260")


def shares(p: float, s: float) -> dict[str, float]:
    return {"productivity": p, "streaming": s, "video": 1 - p - s}


GRID = [shares(i / 10, j / 10) for i in range(11) for j in range(11 - i)]
GRID = [{w: max(0.0, v) for w, v in g.items()} for g in GRID]


@pytest.mark.parametrize("claim", CLAIMS, ids=lambda c: f"{c['machine']}-{c['workload']}")
def test_one_workload_alone_returns_dells_hours_exactly(claim):
    only = {w: float(w == claim["workload"]) for w in MIX_WORKLOADS}
    assert mix_hours(claim["machine"], only) == claim["hours"]


@pytest.mark.parametrize("screen", SCREENS, ids=lambda s: s[0])
def test_a_mix_is_below_the_mean_of_the_hours(screen):
    _, _, panel, nits = screen
    for machine, mine in itertools.product(MACHINES, GRID):
        hours = workload_hours(machine, nits, panel)
        mean = sum(mine[w] * hours[w] for w in MIX_WORKLOADS)
        got = mix_hours(machine, mine, nits, panel)
        if sum(v > 1e-9 for v in mine.values()) == 1:
            assert got == pytest.approx(mean)
        else:
            assert got < mean - 1e-6, (machine, mine)


def test_equal_thirds():
    assert mix_hours("ds14260", EQUAL_THIRDS) == pytest.approx(24.4, abs=0.1)
    assert mix_hours("ds16260", EQUAL_THIRDS) == pytest.approx(20.8, abs=0.1)
    dell = {m.machine: m.screens[0] for m in mix().machines}
    assert dell["ds14260"].equal_thirds_watts == pytest.approx(2.87, abs=0.005)
    assert dell["ds16260"].equal_thirds_watts == pytest.approx(3.37, abs=0.005)
    assert dell["ds14260"].mean_of_hours == 27
    assert dell["ds16260"].mean_of_hours == 23


def test_dells_figures_only_reads_no_panel_estimate(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("an estimate was read")

    before = mix_hours("ds14260", EQUAL_THIRDS)
    monkeypatch.setattr(app.power, "panel_watts", refuse)
    monkeypatch.setattr(app.power, "LCD_W_PER_M2_NIT", float("nan"))
    monkeypatch.setattr(app.power, "OLED_W_PER_M2_NIT", float("nan"))
    assert mix_hours("ds14260", EQUAL_THIRDS) == before
    assert max_share_for("ds16260", 24) is not None


def test_my_screen_at_lcd_150_is_dells_and_a_brighter_screen_is_shorter():
    for machine in MACHINES:
        base = mix_hours(machine, EQUAL_THIRDS)
        assert mix_hours(machine, EQUAL_THIRDS, 150, "lcd") == pytest.approx(base)
        assert mix_hours(machine, EQUAL_THIRDS, 300, "lcd") < base
        assert mix_hours(machine, EQUAL_THIRDS, 300, "oled") < base


def test_bad_shares_are_refused():
    with pytest.raises(ValueError):
        mix_hours("ds14260", shares(0.5, 0.6))
    with pytest.raises(ValueError):
        mix_hours("ds14260", {"productivity": 1.0, "boot": 0.0})
    with pytest.raises(ValueError):
        workload_hours("ds14260", 300)


@pytest.mark.parametrize("machine", MACHINES)
@pytest.mark.parametrize("rest", [0.0, 0.5, 1.0])
def test_the_shares_that_reach_a_need(machine, rest):
    for target in range(10, 41):
        found = max_share_for(machine, target, rest)
        for i in range(101):
            p = i / 100
            mine = {"productivity": p, "streaming": (1 - p) * rest,
                    "video": (1 - p) * (1 - rest)}
            reaches = mix_hours(machine, mine) >= target - 1e-6
            inside = found is not None and found[0] - 1e-6 <= p <= found[1] + 1e-6
            assert reaches == inside, (target, p, found)


def test_productivity_is_the_lighter_load_against_streaming_on_the_14s():
    """18 h streaming against 24 h productivity: to reach 20 h with no local
    video the constraint is a floor, not a ceiling."""
    low, high = max_share_for("ds14260", 20, 1.0)
    assert high == 1.0 and 0 < low < 1


def test_a_need_of_24_hours_on_the_16s():
    low, high = max_share_for("ds16260", 24)
    assert low == 0.0 and high == pytest.approx(0.149, abs=0.001)


def test_every_row_says_what_it_was_tested_on():
    for machine in mix().machines:
        for screen in machine.screens:
            for row in screen.rows:
                c = claim_for(machine.machine, row.workload)
                assert row.processor in row.tested_on
                assert c["memory"] in row.tested_on and c["test"] in row.tested_on
            # Productivity was tested on another processor on both machines.
            assert screen.rows[0].processor not in {r.processor for r in screen.rows[1:]}


def test_the_endpoint():
    body = TestClient(api).get("/api/mix").json()
    assert [m["machine"] for m in body["machines"]] == list(MACHINES)
    assert "no single laptop" in body["lead"]
    assert TestClient(api).get("/api/mix?level=5").json()["lead"] != body["lead"]
