"""Full-trace invariants for the Pro 5 Micro power-ledger engine: assert
over the whole simulate() trace, no HTTP layer. The test names state the
claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    ADAPTER_EFFICIENCY,
    ADAPTER_RATING_W,
    FIRST_PASS_SCORE,
    LOAD_COLUMNS,
    POWER_PATH,
    SETTLED_SCORE,
    SUSTAINED_RATIO,
    USB_C_ADAPTER_RATING_W,
    _steps,
    internal_power_supplies,
    power_ledger,
    simulate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "plug", "boot", "idle", "burst", "sustained", "loaded", "standby",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
OUTSIDE = {r.id for r in ANATOMY.regions if r.zone == "outside"}
KIND = {r.id: r.kind for r in ANATOMY.regions}


def _at(phase: str):
    (state,) = [s for s in simulate() if s.phase == phase]
    return state


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_machine_never_draws_more_than_the_adapter_is_rated_for():
    """The one idea: overBudgetWatts is zero on every step, and the draw is
    at or under the rating on every step."""
    for s in simulate():
        assert s.over_budget_watts == 0, f"step {s.step} ({s.phase})"
        assert s.system_watts <= s.adapter_rating_watts, s.step
        assert s.adapter_rating_watts == ADAPTER_RATING_W == 90


def test_the_ledger_is_recomputed_from_the_loads():
    """systemWatts is the sum of the five columns, exactly, and headroom and
    over-budget follow from it. Nothing is asserted that is not computed."""
    for raw, s in zip(_steps(), simulate()):
        assert set(raw["loads"]) == set(LOAD_COLUMNS)
        columns = (
            s.package_watts + s.memory_watts + s.storage_watts
            + s.platform_watts + s.ports_watts
        )
        assert round(columns, 1) == s.system_watts, s.step
        assert round(sum(raw["loads"].values()), 1) == s.system_watts, s.step
        assert round(s.adapter_rating_watts - s.system_watts, 1) == s.headroom_watts
        assert s.over_budget_watts == round(max(0.0, s.system_watts - 90), 1)


def test_a_desktop_class_load_would_read_over_budget():
    """The zero is not a copy. Give the same ledger a 125 W desktop
    processor in place of the mobile one and the counter moves."""
    burst = dict(_steps()[4]["loads"])
    assert power_ledger(burst, ADAPTER_RATING_W)["over"] == 0
    burst["package"] = 125.0
    result = power_ledger(burst, ADAPTER_RATING_W)
    assert result["system"] == 143.0
    assert result["over"] == 53.0 and result["headroom"] == -53.0


def test_no_power_supply_is_inside_the_chassis_and_that_is_counted():
    """internalPowerSupplies is counted from the drawing, and the count
    would change if the drawing did."""
    assert internal_power_supplies() == 0
    assert {s.internal_power_supplies for s in simulate()} == {0}
    moved = ANATOMY.model_copy(deep=True)
    for r in moved.regions:
        if r.kind == "adapter":
            r.zone = "chassis"
    assert internal_power_supplies(moved) == 1


def test_the_budget_is_genuinely_approached():
    """Fitting under 90 W proves little at idle. The peak is within 10 W of
    the rating, and it comes with the ports loaded."""
    trace = simulate()
    peak = max(trace, key=lambda s: s.system_watts)
    assert peak.phase == "loaded"
    assert 0 < peak.headroom_watts <= 10
    assert peak.headroom_watts == min(s.headroom_watts for s in trace)
    assert peak.system_watts >= 0.9 * ADAPTER_RATING_W


def test_the_ports_spend_the_same_budget():
    """What USB devices draw is a ledger column like any other: it lowers
    headroom watt for watt, and only the loaded step lights the devices."""
    sustained, loaded = _at("sustained"), _at("loaded")
    assert loaded.ports_watts - sustained.ports_watts == 13
    assert loaded.package_watts == sustained.package_watts
    assert sustained.headroom_watts - loaded.headroom_watts == (
        loaded.system_watts - sustained.system_watts
    )
    for s in simulate():
        assert ("usb-devices" in s.active_regions) == (s.phase == "loaded"), s.step
        assert ("usb-ports" in s.active_regions) == (s.phase == "loaded"), s.step


def test_port_power_leaves_the_box_so_it_is_not_heat_inside_it():
    for s in simulate():
        assert s.chassis_heat_watts == round(s.system_watts - s.ports_watts, 1), s.step
    assert _at("loaded").system_watts > _at("burst").system_watts
    assert _at("loaded").chassis_heat_watts < _at("burst").chassis_heat_watts


def test_the_conversion_loss_is_outside_the_chassis():
    """wall = system / efficiency; the difference is the adapter's own loss,
    and it is not part of the heat the blower removes."""
    for s in simulate():
        assert s.wall_watts == round(s.system_watts / ADAPTER_EFFICIENCY, 1), s.step
        assert s.adapter_loss_watts == round(s.wall_watts - s.system_watts, 1)
        assert s.chassis_heat_watts <= s.system_watts
    assert 0.8 < ADAPTER_EFFICIENCY < 1
    assert _at("loaded").adapter_loss_watts > 5


def test_power_always_arrives_by_the_same_outside_path():
    """Whenever anything draws power, the outlet, the adapter and the DC-in
    jack are lit; unplugged, nothing in the box is."""
    for s in simulate():
        if s.adapter_connected:
            assert set(POWER_PATH) <= set(s.active_regions), s.step
            assert s.system_watts > 0
        else:
            assert s.system_watts == 0
            assert set(s.active_regions) <= OUTSIDE, s.step
    assert [s.adapter_connected for s in simulate()] == [False] + [True] * 7


def test_management_is_awake_on_standby_power_before_the_button():
    plug = _at("plug")
    assert {"management", "ethernet"} <= set(plug.active_regions)
    assert "soc" not in plug.active_regions
    assert 0 < plug.system_watts < 3
    assert plug.package_watts == 0 and plug.fan_percent == 0


def test_sustained_performance_settles_below_burst_by_the_measured_ratio():
    """The honest cost, and the one measured figure: StorageReview's
    30-minute loop settled at 3,352 against a first pass of 3,513."""
    assert (FIRST_PASS_SCORE, SETTLED_SCORE) == (3513, 3352)
    assert abs(SUSTAINED_RATIO - 0.954) < 0.001
    burst, sustained = _at("burst"), _at("sustained")
    assert burst.performance_percent == 100
    assert sustained.performance_percent == round(100 * SUSTAINED_RATIO) == 95
    assert _at("loaded").performance_percent == sustained.performance_percent
    assert sustained.package_watts < burst.package_watts
    for s in simulate():
        if s.phase not in ("burst", "sustained", "loaded"):
            assert s.performance_percent == 0, s.step


def test_the_sustained_limit_is_heat_not_the_adapter():
    """When the pace drops, the adapter has more headroom than during the
    burst: the binding ceiling is the one blower."""
    burst, sustained = _at("burst"), _at("sustained")
    assert sustained.headroom_watts > burst.headroom_watts > 0
    assert sustained.chassis_heat_watts < burst.chassis_heat_watts
    assert burst.fan_percent == 100 == max(s.fan_percent for s in simulate())


def test_the_blower_runs_exactly_when_the_processor_works():
    for s in simulate():
        working = s.package_watts >= 30
        assert ("cooling" in s.active_regions) == working, s.step
        assert (s.fan_percent >= 40) == working, s.step
        if s.package_watts == 0:
            assert s.fan_percent == 0, s.step


def test_the_sustained_run_is_the_unique_longest_stage():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    assert costs.count(max(costs)) == 1
    assert trace[costs.index(max(costs))].phase == "sustained"


def test_idle_is_a_small_fraction_of_the_budget():
    """Why a 90 W budget is workable: the mobile processor idles low."""
    idle = _at("idle")
    assert idle.system_watts <= 0.2 * ADAPTER_RATING_W
    assert idle.package_watts < 5
    assert _at("standby").system_watts < idle.system_watts


def test_the_alternative_adapter_only_adds_headroom():
    assert USB_C_ADAPTER_RATING_W == 100 > ADAPTER_RATING_W
    for raw in _steps():
        on_90 = power_ledger(raw["loads"], ADAPTER_RATING_W)
        on_100 = power_ledger(raw["loads"], USB_C_ADAPTER_RATING_W)
        assert on_100["system"] == on_90["system"]
        assert on_100["headroom"] == on_90["headroom"] + 10
        assert on_100["over"] == 0


def test_only_real_consumers_are_lit_and_the_parts_come_in_pairs():
    for s in simulate():
        lit = set(s.active_regions)
        assert ("sodimm-a" in lit) == ("sodimm-b" in lit), s.step
        assert ("sodimm-a" in lit) == (s.memory_watts > 0), s.step
        assert ("soc" in lit) == (s.package_watts > 0), s.step
        if "m2-b" in lit:
            assert "m2-a" in lit
        assert all(rid in KIND for rid in lit)


def test_illustrative_figures_are_labelled_in_the_prose():
    """At the standard level every step that quotes component watts says
    they are illustrative, and the measured ratio names its source."""
    for s in simulate():
        if s.phase in ("plug", "boot", "idle", "burst", "standby"):
            assert "illustrative" in s.description, s.step
    assert "StorageReview" in _at("sustained").description
    assert "not published" in _at("loaded").description
