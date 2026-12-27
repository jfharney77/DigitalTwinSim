"""The flash write-amplification model in the engine (DCI-023): the spec's
section 9 invariants and its acceptance criteria, on traces."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.constants import CONSTANTS, PROTECTION_OVERHEAD, value as C
from app.engine import (
    fill_adjusted_capacity_k,
    iops_capacity_k,
    network_cap_iops_k,
    simulate,
    wa_at_used_pct,
)
from app.flash import (
    ceiling_factor,
    host_write_tb_day,
    live_fraction,
    protection_write_multiplier,
    wa_fifo,
)
from app.flash_view import ALERT_USED_PCT, flash_readout
from app.main import app
from app.models import FlashSettings, Scenario, SimEvent
from app.presets import (
    EXASCALE_32,
    GUIDED_SCENARIOS,
    OBJECTSCALE_12,
    OLTP,
    POWERFLEX_20,
    POWERSTORE_2,
)

ON = FlashSettings()


def _fill(ingest: float = 56, demand: int = 480, hours: int = 336, **wl):
    return OLTP.model_copy(update={
        "iops_demand_k": demand, "ingest_tb_day": ingest, **wl})


def run(**kw):
    base = dict(config=POWERSTORE_2, workload=_fill(), duration_h=336, flash=ON)
    base.update(kw)
    return simulate(Scenario(**base))


def at_fill(trace, used_pct):
    return min(trace, key=lambda s: abs(s.used_pct - used_pct))


# --- Off means off ----------------------------------------------------------

def test_the_model_is_off_unless_the_scenario_asks():
    trace, log, summary = run(flash=None)
    for s in trace:
        assert not s.flash_model
        assert s.write_amplification == 1.0 and s.write_cost_factor == 1.0
        assert s.ceiling_factor == 1.0 and s.live_fraction == 0.0
        assert s.flash_tb_day == 0.0 and s.wear_pct == 0.0
        assert s.years_to_rated_wear is None
        assert s.iops_capacity_k == 800.0, "fill does not move the ceiling"
    assert not any("Flash" in e.message for e in log)
    assert summary.peak_write_amplification == 1.0 and summary.final_wear_pct == 0.0


def test_hdd_pools_report_wa_one_and_no_wear():
    wl = OLTP.model_copy(update={"iops_demand_k": 40, "ingest_tb_day": 100})
    cfg = OBJECTSCALE_12.model_copy(update={"units": 4, "drives_per_unit": 12})
    assert cfg.drive_class == "hdd"
    on, _, _ = simulate(Scenario(config=cfg, workload=wl, duration_h=480, flash=ON))
    off, _, _ = simulate(Scenario(config=cfg, workload=wl, duration_h=480))
    assert on[-1].used_pct > 50
    for a, b in zip(on, off):
        assert a.flash_model, "the scenario asked"
        assert a.write_amplification == 1.0 and a.ceiling_factor == 1.0
        assert a.wear_pct == 0.0 and a.flash_tb_day == 0.0 and a.years_to_rated_wear is None
        assert a.iops_capacity_k == b.iops_capacity_k and a.latency_ms == b.latency_ms


# --- The shape ---------------------------------------------------------------

def test_wa_rises_with_fill_and_never_below_one():
    trace, _, _ = run()
    was = [s.write_amplification for s in trace]
    assert all(w >= 1.0 for w in was)
    assert was == sorted(was), "ingest only fills, so WA only rises"
    assert was[0] == 1.0 and was[-1] > 3.5


def test_live_fraction_is_the_one_the_reported_fill_implies():
    trace, _, _ = run()
    o = C("flash_overprovision")
    for s in trace:
        # used_pct is rounded to 2 dp on the wire.
        assert s.live_fraction == pytest.approx(live_fraction(s.used_pct, o), abs=1e-4)
        assert s.write_amplification == pytest.approx(
            wa_fifo(s.live_fraction, C("alpha_floor"), C("alpha_clamp")),
            rel=2e-3)


def test_existing_presets_keep_their_ceiling_at_the_reference_fill():
    """Acceptance: today's numbers at 50% used. The ceiling factor is exactly
    1 there, so the 800k two-appliance ceiling is 800k."""
    assert C("wa_reference_used_pct") == 50
    ref = wa_at_used_pct(50.0, C("flash_overprovision"))
    assert ceiling_factor(0.3, wa_at_used_pct(50.0, C("flash_overprovision")) / ref) == 1.0
    assert fill_adjusted_capacity_k(POWERSTORE_2, 2, 8, 1.0) == iops_capacity_k(POWERSTORE_2, 2, 8)
    trace, _, _ = run()
    half = at_fill(trace, 50)
    assert abs(half.used_pct - 50) < 0.2
    assert half.iops_capacity_k == pytest.approx(800.0, abs=0.5)
    assert half.utilization_pct == pytest.approx(60.0, abs=0.1)
    assert half.latency_ms == simulate(Scenario(
        config=POWERSTORE_2, workload=_fill(), duration_h=6))[0][0].latency_ms


def test_at_95_pct_used_the_ceiling_is_60_pct_of_its_half_full_value():
    """Acceptance: within 2% of 60%, and the latency is on the knee."""
    trace, _, _ = run()
    half, full = at_fill(trace, 50), at_fill(trace, 95)
    assert abs(full.used_pct - 95) < 0.3
    ratio = full.iops_capacity_k / half.iops_capacity_k
    assert abs(ratio / 0.60 - 1.0) < 0.02, ratio
    assert full.utilization_pct > 97, "rho 0.6 half full is rho 1.0 at 95%"
    assert full.latency_ms > 10 * half.latency_ms


def test_spec_headline_70_to_95_pct():
    trace, _, _ = run()
    a, b = at_fill(trace, 70), at_fill(trace, 95)
    assert b.write_amplification / a.write_amplification > 2.0
    assert 0.30 < 1 - b.iops_capacity_k / a.iops_capacity_k < 0.37, "about a third"
    assert b.years_to_rated_wear / a.years_to_rated_wear < 0.55


def test_a_pure_read_workload_ceiling_does_not_move_with_fill():
    trace, _, _ = run(workload=_fill(read_pct=100))
    assert trace[-1].used_pct > 90
    assert {s.iops_capacity_k for s in trace} == {800.0}
    assert {s.ceiling_factor for s in trace} == {1.0}
    assert trace[-1].write_amplification > 3, "the flash is as full; nothing writes to it"
    assert all(s.flash_tb_day == 0.0 and s.years_to_rated_wear is None for s in trace)


def test_higher_reduction_at_the_same_logical_data_lowers_alpha_wa_and_wear():
    lo, _, _ = run(workload=_fill(reduction_ratio=2.0, ingest=30))
    hi, _, _ = run(workload=_fill(reduction_ratio=4.0, ingest=30))
    a, b = lo[-1], hi[-1]
    assert b.live_fraction < a.live_fraction
    assert b.write_amplification < a.write_amplification
    assert b.flash_tb_day < a.flash_tb_day
    assert b.wear_pct < a.wear_pct
    assert b.years_to_rated_wear > a.years_to_rated_wear


def test_a_delete_lowers_wa_on_the_tick_it_lands():
    cfg = OBJECTSCALE_12.model_copy(update={"drive_class": "nvme", "immutable": False})
    wl = OLTP.model_copy(update={"iops_demand_k": 100, "ingest_tb_day": 100, "reduction_ratio": 1.0})
    trace, _, _ = simulate(Scenario(
        config=cfg, workload=wl, duration_h=1100, flash=ON,
        events=[SimEvent(at_h=1000, action="attempt-delete")]))
    before, after = trace[999], trace[1000]
    assert before.used_pct > 70
    assert after.used_pct < before.used_pct
    assert after.write_amplification < before.write_amplification
    assert after.iops_capacity_k > before.iops_capacity_k


def test_more_spare_flash_lowers_wa_and_more_cycles_last_longer():
    base, _, _ = run()
    spare, _, _ = run(flash=FlashSettings(overprovision_pct=28))
    tough, _, _ = run(flash=FlashSettings(pe_cycles=6000))
    assert spare[-1].write_amplification < base[-1].write_amplification
    assert spare[-1].iops_capacity_k > base[-1].iops_capacity_k
    assert tough[-1].years_to_rated_wear == pytest.approx(2 * base[-1].years_to_rated_wear, rel=1e-3)
    assert tough[-1].iops_capacity_k == base[-1].iops_capacity_k, "cycles do not change speed"


# --- Endurance ---------------------------------------------------------------

def _check_wear_identity(scenario: Scenario) -> None:
    trace, _, _ = simulate(scenario)
    cfg = scenario.config
    o = (scenario.flash.overprovision_pct / 100.0
         if scenario.flash.overprovision_pct is not None else C("flash_overprovision"))
    pe = scenario.flash.pe_cycles or C("flash_pe_cycles")
    m = protection_write_multiplier(C(PROTECTION_OVERHEAD[cfg.protection]))
    physical = cfg.units * cfg.drives_per_unit * cfg.drive_tb * (1 + o)
    wl = scenario.workload
    run_wear = 0.0
    for s in trace:
        w = 1 - wl.read_pct / 100.0
        # Rounded inputs from the wire: delivered to 0.1k, WA to 1e-4.
        host = host_write_tb_day(s.iops_delivered_k, w, wl.block_kb)
        assert s.host_tb_day == pytest.approx(host, rel=2e-3, abs=2e-3)
        flash = s.host_tb_day * m * s.write_amplification / wl.reduction_ratio
        assert s.flash_tb_day == pytest.approx(flash, rel=2e-4, abs=2e-3)
        cycles = s.flash_tb_day / physical
        assert s.wear_pct_per_year == pytest.approx(100 * 365 * cycles / pe, rel=1e-3, abs=2e-4)
        if s.flash_tb_day > 0:
            assert s.years_to_rated_wear == pytest.approx(pe / (365 * cycles), rel=2e-3, abs=0.01)
            assert s.years_to_rated_wear == pytest.approx(100 / s.wear_pct_per_year, rel=2e-3, abs=0.01)
        else:
            assert s.years_to_rated_wear is None
        run_wear += s.wear_pct_per_year / (365 * 24)
        assert s.wear_pct == pytest.approx(run_wear, rel=1e-3, abs=2e-5)
    assert [s.wear_pct for s in trace] == sorted(s.wear_pct for s in trace)


def test_wear_follows_the_identity_in_every_state():
    """Acceptance: flash = host x m x WA / r, cycles = flash / physical flash,
    years = PE / (365 x cycles), and the wear so far is their running sum."""
    _check_wear_identity(Scenario(config=POWERSTORE_2, workload=_fill(), duration_h=336, flash=ON))
    _check_wear_identity(Scenario(
        config=POWERFLEX_20, workload=_fill(ingest=40, demand=900, reduction_ratio=1.5),
        duration_h=240, flash=FlashSettings(overprovision_pct=28, pe_cycles=10000)))
    _check_wear_identity(Scenario(
        config=POWERSTORE_2.model_copy(update={"protection": "raid5", "drive_class": "ssd"}),
        workload=_fill(ingest=20, demand=1200, block_kb=64), duration_h=120, flash=ON))


def test_wear_hand_calculation_on_the_first_tick():
    """480k at 30% writes of 8 KiB is 144,000 x 8192 B/s = 101.92 TB/day.
    RAID 6 (6+2) writes 4/3 of that, reduction 3:1 leaves 4/9, and the log is
    empty so WA is 1: 45.30 TB/day onto 368.64 x 1.1 = 405.5 TB of flash.
    0.1117 cycles a day against 3000: 73.6 years."""
    s = run()[0][0]
    assert s.host_tb_day == pytest.approx(101.922, abs=0.001)
    assert s.flash_tb_day == pytest.approx(101.922 * (4 / 3) / 3, abs=0.01)
    assert s.years_to_rated_wear == pytest.approx(3000 / (365 * 45.299 / 405.504), abs=0.05)
    assert s.years_to_rated_wear == pytest.approx(73.6, abs=0.1)


# --- Where the model meets the product personalities --------------------------

def test_powerflex_network_cap_is_not_touched_by_fill():
    """The wire does not garbage-collect: while the NICs bind, fill moves
    nothing; once the node ceilings fall below the wire, they bind."""
    slow = POWERFLEX_20.model_copy(update={"nic_gbps": 10})
    net = network_cap_iops_k(slow, 20, 8)
    assert fill_adjusted_capacity_k(slow, 20, 8, 0.9) == net
    assert fill_adjusted_capacity_k(slow, 20, 8, 0.3) == pytest.approx(20 * 150 * 0.3)
    assert fill_adjusted_capacity_k(POWERFLEX_20, 20, 8, 0.5) == pytest.approx(1500.0)


def test_a_write_burst_pays_more_than_the_steady_mix():
    """During a x5 burst the mix is 68% writes, so the same fill costs more."""
    trace, _, _ = run(workload=_fill(ingest=50), events=[SimEvent(at_h=300, action="write-burst", value=5)])
    calm, burst = trace[299], trace[300]
    assert burst.write_amplification == pytest.approx(calm.write_amplification, rel=0.01)
    assert burst.ceiling_factor < calm.ceiling_factor - 0.1
    assert burst.host_tb_day == pytest.approx(calm.host_tb_day * 5 * burst.iops_delivered_k / (2.2 * calm.iops_delivered_k), rel=1e-3)
    w = 0.3 * 5 / (0.7 + 0.3 * 5)
    assert burst.ceiling_factor == pytest.approx(ceiling_factor(w, burst.write_cost_factor), abs=2e-4)


def test_exascale_pools_share_the_factor():
    wl = OLTP.model_copy(update={"iops_demand_k": 2000, "ingest_tb_day": 100, "read_pct": 50})
    cfg = EXASCALE_32.model_copy(update={"drives_per_unit": 2, "drive_tb": 7.68})
    on, _, _ = simulate(Scenario(config=cfg, workload=wl, duration_h=239, flash=ON))
    off, _, _ = simulate(Scenario(config=cfg, workload=wl, duration_h=239))
    a, b = on[-1], off[-1]
    assert a.used_pct == b.used_pct > 60
    assert a.iops_capacity_k == pytest.approx(b.iops_capacity_k * a.ceiling_factor, rel=1e-3)
    assert a.pool_util_pct["lightning"] > b.pool_util_pct["lightning"]


def test_the_log_mentions_each_wa_threshold_once():
    _, log, _ = run(workload=_fill(ingest=60))
    lines = [e.message for e in log if e.message.startswith("Flash now programs")]
    assert len(lines) == 2 and "×2" in lines[0] and "×4" in lines[1]


def test_the_summary_is_the_trace():
    trace, _, summary = run()
    assert summary.peak_write_amplification == max(s.write_amplification for s in trace)
    assert summary.min_ceiling_factor == min(s.ceiling_factor for s in trace)
    assert summary.final_wear_pct == trace[-1].wear_pct > 0


def test_the_model_is_deterministic():
    a = simulate(Scenario(config=POWERSTORE_2, workload=_fill(), duration_h=100, flash=ON))
    b = simulate(Scenario(config=POWERSTORE_2, workload=_fill(), duration_h=100, flash=ON))
    assert [s.model_dump() for s in a[0]] == [s.model_dump() for s in b[0]]


# --- Constants, read-out, API ---------------------------------------------------

def test_flash_constants_carry_units_sources_and_honest_flags():
    for name in ("flash_overprovision", "flash_pe_cycles"):
        c = CONSTANTS[name]
        assert c.estimated and c.unit and "estimate" in c.source
    for name in ("wa_reference_used_pct", "alpha_clamp", "alpha_floor"):
        c = CONSTANTS[name]
        assert not c.estimated and "modeling choice" in c.source and c.unit
    assert 0 < C("alpha_floor") < C("alpha_clamp") < 1


def test_the_readout_carries_everything_the_panel_draws():
    r = flash_readout(Scenario(config=POWERSTORE_2, workload=OLTP, flash=FlashSettings(overprovision_pct=28)))
    assert r.enabled and r.flash_pool
    assert r.overprovision_pct == 28 and r.default_overprovision_pct == 10
    assert r.pe_cycles == r.default_pe_cycles == 3000
    assert r.overprovision_pct_range == [0, 50] and r.pe_cycles_range == [500, 100000]
    assert r.reference_used_pct == 50 and r.alert_used_pct == [80, 90, 95]
    assert [p.used_pct for p in r.curve] == [float(i) for i in range(101)]
    was = [p.write_amplification for p in r.curve]
    assert was == sorted(was) and was[0] == 1.0
    assert r.curve[50].write_cost_factor == 1.0
    assert r.curve[50].write_amplification == r.wa_reference
    off = flash_readout(Scenario(config=OBJECTSCALE_12, workload=OLTP))
    assert not off.enabled and not off.flash_pool and off.overprovision_pct == 10
    assert set(off.estimated) == {"overprovisionPct", "peCycles"}


def test_the_readout_alert_lines_are_the_engines():
    wl = OLTP.model_copy(update={"ingest_tb_day": 100})
    trace, _, _ = simulate(Scenario(config=POWERSTORE_2, workload=wl, duration_h=400))
    fired = sorted({int(s.capacity_alert) for s in trace if s.capacity_alert != "none"})
    assert fired == ALERT_USED_PCT


def test_the_curve_agrees_with_a_trace():
    trace, _, _ = run()
    r = flash_readout(Scenario(config=POWERSTORE_2, workload=_fill(), flash=ON))
    for used in (20, 50, 70, 90):
        s = at_fill(trace, used)
        lo, hi = r.curve[int(s.used_pct)], r.curve[int(s.used_pct) + 1]
        assert lo.write_amplification - 1e-4 <= s.write_amplification <= hi.write_amplification + 1e-4


def test_api_round_trip_and_bounds():
    client = TestClient(app)
    body = Scenario(config=POWERSTORE_2, workload=_fill(), duration_h=48, flash=ON).model_dump(by_alias=True)
    out = client.post("/api/simulate", json=body).json()
    assert out["flash"]["enabled"] and len(out["flash"]["curve"]) == 101
    assert out["trace"][-1]["flashModel"] and out["trace"][-1]["writeAmplification"] >= 1
    default = client.get("/api/simulate").json()
    assert default["flash"]["enabled"] is False
    assert default["trace"][-1]["writeAmplification"] == 1.0
    body["flash"] = {"overprovisionPct": 80}
    assert client.post("/api/simulate", json=body).status_code == 422
    body["flash"] = {"peCycles": 10}
    assert client.post("/api/simulate", json=body).status_code == 422
    # A body with no flash key at all is what every page sent before the model.
    del body["flash"]
    assert client.post("/api/simulate", json=body).json()["flash"]["enabled"] is False


def test_the_guided_scenario_shows_the_lesson():
    g = next(x for x in GUIDED_SCENARIOS if x.id == "same-load-fuller-array")
    trace, _, summary = simulate(g.scenario)
    assert {s.iops_demand_k for s in trace} == {480.0}, "the load never changes"
    assert trace[0].utilization_pct == pytest.approx(57.2, abs=0.1)
    assert at_fill(trace, 50).utilization_pct == pytest.approx(60.0, abs=0.1)
    assert at_fill(trace, 73).utilization_pct == pytest.approx(68, abs=0.5)
    assert trace[-1].used_pct == pytest.approx(94.8, abs=0.1)
    assert trace[-1].utilization_pct > 99
    assert summary.hours_saturated == 0
    first_over = next(s for s in trace if s.utilization_pct > 80)
    assert 85 < first_over.used_pct < 87, "past 80% utilization between the 80% and 90% alerts"
