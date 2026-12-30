"""The Alienware 16 Aurora (AC16250) profiles and the coverage read-out (DCI-342).

Dell's figures were read from its product page on 2026-12-19; the spec's own
table is pinned beside them where the two differ.
"""

from __future__ import annotations

import itertools
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.catalog import PROFILES
from app.engine import (
    COMBINED_CAP_W,
    COVERAGE_MODE,
    HYBRID_FLOOR_PCT,
    SESSION_MIN,
    analyze,
    coverage,
    coverage_table,
    full_demand,
    simulate,
)
from app.main import app as api
from app.models import Scenario

AURORA = PROFILES["aurora-16"]
AURORA_60 = PROFILES["aurora-16-60wh"]
MODES = ["quiet", "balanced", "performance", "fullSpeed"]
LOADS = ["idle", "gaming", "fullLoad"]

client = TestClient(api)


def adapter(profile, adapter_id):
    return next(a for a in profile.adapters if a.id == adapter_id)


def scenario(profile, adapter_id, mode="fullSpeed", load="gaming", start=100.0):
    return Scenario(
        profile_id=profile.id,
        adapter_id=adapter_id,
        start_battery_pct=start,
        thermal_mode=mode,
        workload=load,
    )


# --- what Dell's page says -----------------------------------------------------


def test_the_profiles_carry_dells_figures():
    # Product page: 130 W and 180 W adapters; 60 Whr with the RTX 4050 and
    # 96 Whr with the RTX 50-series; up to 85 W TGP, up to 45 W CPU, up to
    # 115 W for both together.
    assert [a.watts for a in AURORA.adapters if a.recognized] == [130, 180]
    assert [a.watts for a in AURORA_60.adapters if a.recognized] == [130]
    assert (AURORA.battery.wh, AURORA.battery.cells) == (96.0, 6)
    assert (AURORA_60.battery.wh, AURORA_60.battery.cells) == (60.0, 3)
    for p in (AURORA, AURORA_60):
        assert (p.cpu_max_w, p.gpu_tgp_w) == (45.0, 85.0)
        assert COMBINED_CAP_W[p.id] == 115.0
        assert p.family == "Aurora" and p.anatomy_id == "aurora-16"


def test_the_combined_cap_names_real_profiles_and_no_older_one():
    assert set(COMBINED_CAP_W) == {"aurora-16", "aurora-16-60wh"}
    assert set(COMBINED_CAP_W) <= set(PROFILES)


def test_the_estimates_are_named_as_estimates_in_the_catalog_text():
    for p in (AURORA, AURORA_60):
        assert "estimate" in p.description
        for a in p.adapters:
            # Reading the wattage off a pin is still an assumption, said once.
            assert "assum" in a.description or a.watts == 180, a.id
            assert "not read" not in a.description, a.id


def test_the_adapters_and_packs_against_dells_owners_manual():
    """AC16250 Owner's Manual, read 2026-12-29: Power adapter, Battery."""
    manual = {130: (19.5, 6.67), 180: (19.5, 9.23)}
    for p in (AURORA, AURORA_60):
        for a in p.adapters:
            assert a.connector == "barrel"
            assert (a.voltage, a.amps) == manual[a.watts]
            assert a.voltage * a.amps == pytest.approx(a.watts, rel=0.01)
            if a.recognized:
                assert "owner's manual rates it at 19.5 V" in a.description
    assert AURORA.battery.voltage == 11.7
    # The manual gives the 60 Wh pack 11.7 V too. The profile still serves the
    # 11.4 V it was built with, labelled, and no sum in the engine reads it.
    assert AURORA_60.battery.voltage == 11.4
    assert "11.7 V" in AURORA_60.description and "estimates" in AURORA_60.description
    engine = Path(__file__).parents[1] / "app" / "engine.py"
    assert "battery.voltage" not in engine.read_text(encoding="utf-8")


@pytest.mark.parametrize("profile", [AURORA, AURORA_60], ids=lambda p: p.id)
def test_the_two_chips_never_exceed_dells_cap(profile):
    for a, mode, load in itertools.product(profile.adapters, MODES, LOADS):
        cpu_w, gpu_w = full_demand(profile, a, scenario(profile, a.id, mode, load))
        assert cpu_w + gpu_w <= 115.0 + 1e-9
        assert cpu_w <= 45.0 + 1e-9 and gpu_w <= 85.0 + 1e-9
        for s in simulate(profile, a, scenario(profile, a.id, mode, load)):
            assert s.cpu_w + s.gpu_w <= 115.0 + 0.11, (a.id, mode, load, s.cycle)


def test_the_cap_bites_only_at_full_load_and_cuts_both_chips_alike():
    a = adapter(AURORA, "barrel-180")
    cpu_w, gpu_w = full_demand(AURORA, a, scenario(AURORA, a.id, "fullSpeed", "fullLoad"))
    assert cpu_w + gpu_w == pytest.approx(115.0)
    assert cpu_w / 45.0 == pytest.approx(gpu_w / 85.0)
    # The game (GPU at its limit, CPU at 60%) is 112 W and is not cut.
    assert full_demand(AURORA, a, scenario(AURORA, a.id)) == pytest.approx((27.0, 85.0))


# --- coverage() ---------------------------------------------------------------


def test_coverage_at_the_specs_break_even_point():
    # Spec: coverage(aurora, 130 W, 45, 65) has zero shortfall.
    c = coverage(AURORA, adapter(AURORA, "barrel-130"), 45.0, 65.0)
    assert (c.system_w, c.shortfall_w, c.headroom_w) == (130.0, 0.0, 0.0)
    assert c.hours_to_floor is None


def test_hours_to_floor_is_point_eight_wh_over_the_shortfall():
    a = adapter(AURORA, "barrel-130")
    for gpu_w, short in ((75.0, 10.0), (85.0, 20.0), (100.0, 35.0)):
        for p in (AURORA, AURORA_60):
            c = coverage(p, a, 45.0, gpu_w)
            assert c.shortfall_w == short
            assert c.hours_to_floor == round(0.8 * p.battery.wh / short, 1)
    assert HYBRID_FLOOR_PCT == 20.0


def test_the_specs_tables_are_arithmetic_dells_limits_rule_out():
    """The spec's headline: a 35 W shortfall empties 96 Wh to the floor in
    about 2.2 hours (1.4 h on 60 Wh). The arithmetic holds. The draw it needs
    (45 W CPU and 100 W of graphics) is 30 W past Dell's 115 W cap, so the
    engine never produces it."""
    a130, a180 = adapter(AURORA, "barrel-130"), adapter(AURORA, "barrel-180")
    assert coverage(AURORA, a130, 45.0, 100.0).hours_to_floor == 2.2
    assert coverage(AURORA_60, a130, 45.0, 100.0).hours_to_floor == 1.4
    assert coverage(AURORA, a130, 45.0, 75.0).hours_to_floor == 7.7
    assert coverage(AURORA_60, a130, 45.0, 85.0).hours_to_floor == 2.4
    # "Graphics left before the battery helps": 65 W and 115 W at 45 W of CPU,
    # none and 45 W at Intel's 115 W turbo.
    table = {r.adapter_id: r for r in coverage_table(AURORA).rows}
    assert table["barrel-130"].graphics_room_w == 65.0
    assert table["barrel-180"].graphics_room_w == 115.0
    assert 130 - 20 - 115 < 0 and 180 - 20 - 115 == 45
    # What Dell's limits make of them: 70 W is all the graphics the cap leaves
    # beside a 45 W processor, and the worst real shortfall is 5 W.
    assert table["barrel-130"].graphics_covered_w == 65.0
    assert table["barrel-180"].graphics_covered_w == 70.0
    worst = max(
        c.shortfall_w for r in table.values() for c in (r.game, r.full_load)
    )
    assert worst == 5.0
    assert table["barrel-130"].full_load.hours_to_floor == 15.4  # 0.8 * 96 / 5


def test_coverage_table_rows():
    t = coverage_table(AURORA)
    assert (t.rest_w, t.cpu_base_w, t.gpu_max_w, t.gpu_ceiling_w) == (20, 45, 85, 70)
    assert t.combined_cap_w == 115.0 and t.thermal_mode == COVERAGE_MODE
    small, large = t.rows
    assert (small.game.system_w, small.game.shortfall_w) == (132.0, 2.0)
    assert small.game.hours_to_floor == 38.4
    assert (small.full_load.system_w, small.full_load.shortfall_w) == (135.0, 5.0)
    assert small.charge_w_game == 0.0
    assert (large.game.headroom_w, large.full_load.headroom_w) == (48.0, 45.0)
    assert large.game.hours_to_floor is None and large.charge_w_game == 48.0
    # The smaller pack: same watts, fewer hours.
    small_60 = coverage_table(AURORA_60).rows[0]
    assert small_60.game.hours_to_floor == 24.0
    assert small_60.full_load.hours_to_floor == 9.6


def test_the_sweep_marks_what_dells_limits_rule_out():
    t = coverage_table(AURORA)
    by_gpu = {p.gpu_w: p for p in t.sweep}
    assert [g for g, p in by_gpu.items() if p.within_limits] == [50, 60, 65, 70]
    assert [c.shortfall_w for c in by_gpu[70.0].cells] == [5.0, 0.0]
    assert [c.shortfall_w for c in by_gpu[100.0].cells] == [35.0, 0.0]
    # The 180 W adapter covers every point of the sweep.
    assert all(p.cells[1].shortfall_w == 0.0 for p in t.sweep)


def test_a_machine_with_no_combined_cap_reads_its_own_limits():
    t = coverage_table(PROFILES["m18-r2"])
    assert t.combined_cap_w is None and t.gpu_ceiling_w == 175.0
    assert [r.adapter_id for r in t.rows] == ["barrel-280", "barrel-360"]
    assert t.rows[0].full_load.shortfall_w == 77.0  # 25 + 157 + 175 - 280


# --- the trace and the read-out agree -----------------------------------------


@pytest.mark.parametrize("profile", [AURORA, AURORA_60], ids=lambda p: p.id)
def test_the_trace_and_coverage_agree_on_when_the_battery_helps(profile):
    table = {r.adapter_id: r for r in coverage_table(profile).rows}
    for a in profile.adapters:
        if not a.recognized:
            continue
        for load, row in (("gaming", table[a.id].game), ("fullLoad", table[a.id].full_load)):
            sc = scenario(profile, a.id, COVERAGE_MODE, load, start=60.0)
            trace = simulate(profile, a, sc, session_min=SESSION_MIN)
            summary = analyze(profile, a, sc, trace)
            assert summary.peak_system_w == row.system_w
            assert summary.peak_hybrid_w == row.shortfall_w
            assert summary.hybrid_used == (row.shortfall_w > 0)
            assert trace[-1].cpu_w == row.cpu_w and trace[-1].gpu_w == row.gpu_w


def test_what_each_brick_does_under_the_game():
    """The spec expected the 130 W trace to reach the floor and throttle. On
    Dell's limits it does neither: the pack gives 2 W, and the floor is more
    than a session away. The 180 W adapter covers the game and charges."""
    sc = scenario(AURORA, "barrel-130", start=60.0)
    small = simulate(AURORA, adapter(AURORA, "barrel-130"), sc, session_min=SESSION_MIN)
    assert small[-1].hybrid and small[-1].battery_w == 2.0
    assert small[-1].charge_w == 0.0
    assert small[-1].minutes_to_floor > SESSION_MIN
    assert all(s.cpu_w + s.gpu_w >= 112.0 for s in small[-2:])  # not throttled
    sc = scenario(AURORA, "barrel-180", start=60.0)
    large = simulate(AURORA, adapter(AURORA, "barrel-180"), sc, session_min=SESSION_MIN)
    assert not any(s.hybrid for s in large)
    assert large[-1].charge_w == 48.0


def test_one_mode_down_the_small_brick_covers_the_game():
    sc = scenario(AURORA, "barrel-130", mode="performance", start=60.0)
    trace = simulate(AURORA, adapter(AURORA, "barrel-130"), sc)
    assert not any(s.hybrid for s in trace)
    assert trace[-1].system_w == 115.2


# --- the endpoint -------------------------------------------------------------


def test_coverage_endpoint_lists_every_profile():
    rows = client.get("/api/coverage").json()
    assert [r["profileId"] for r in rows] == list(PROFILES)
    aurora = next(r for r in rows if r["profileId"] == "aurora-16")
    assert aurora == {
        **coverage_table(AURORA).model_dump(by_alias=True),
        "note": aurora["note"],
    }
    assert "estimate" in aurora["note"] and "Dell" in aurora["note"]
    assert {"graphicsCoveredW", "chargeWGame", "fullLoad"} <= set(aurora["rows"][0])
    assert {"shortfallW", "hoursToFloor", "headroomW"} <= set(aurora["rows"][0]["game"])


def test_coverage_note_is_leveled_and_the_numbers_are_not():
    one = client.get("/api/coverage?level=1").json()
    five = client.get("/api/coverage?level=5").json()
    a1 = next(r for r in one if r["profileId"] == "aurora-16")
    a5 = next(r for r in five if r["profileId"] == "aurora-16")
    assert len(a1["note"]) > len(a5["note"])
    a1.pop("note"), a5.pop("note")
    assert a1 == a5


def test_the_aurora_simulates_over_the_api():
    body = {"scenario": scenario(AURORA_60, "barrel-130").model_dump(by_alias=True)}
    r = client.post("/api/simulate", json=body)
    assert r.status_code == 200
    out = r.json()
    assert out["profile"]["id"] == "aurora-16-60wh"
    assert out["summary"]["peakHybridW"] == 2.0
    assert [h["adapterId"] for h in out["hybridTable"]] == ["barrel-130", "barrel-unknown"]
