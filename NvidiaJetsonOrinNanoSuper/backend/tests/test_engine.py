"""Full-trace invariants for the Jetson Orin Nano Super power-mode engine:
assert over the whole simulate() trace, no HTTP layer. The test names state
the claims."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    LOAD_COLUMNS,
    MEMORY_TOTAL_GB,
    MODE,
    MODES,
    POWER_PATH,
    R_TH_NO_FAN_C_PER_W,
    RATE_ORIGINAL_TOK_S,
    RATE_SUPER_TOK_S,
    SETTING_KEYS,
    THROTTLE_TRIP_C,
    _steps,
    hardware_changed,
    is_throttled,
    memory_ledger,
    model_fits,
    needs_reboot,
    new_kit,
    parts_list,
    power_ledger,
    set_power_mode,
    settings_changed,
    simulate,
    steady_temp,
    swap_module,
    token_rate,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "boot", "load", "low", "switch", "high", "steady", "restore",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
ZONE = {r.id: r.zone for r in ANATOMY.regions}
KIND = {r.id: r.kind for r in ANATOMY.regions}
HARDWARE = {rid for rid, zone in ZONE.items() if zone != "software"}


def _at(phase: str):
    (state,) = [s for s in simulate() if s.phase == phase]
    return state


def _hardware_lit(state) -> set[str]:
    return set(state.active_regions) & HARDWARE


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


# ---- The one idea: the same silicon ---------------------------------------


def test_no_part_is_added_or_removed_on_any_step():
    """hardwareChanged is zero on every step, and the parts list every step
    runs on is the one read from the map."""
    for s in simulate():
        assert s.hardware_changed == 0, f"step {s.step} ({s.phase})"
        assert s.parts_count == len(parts_list()) == len(HARDWARE) == 11


def test_the_parts_list_is_read_from_the_map():
    assert parts_list() == frozenset(HARDWARE)
    assert not parts_list() & {r.id for r in ANATOMY.regions if r.zone == "software"}
    assert {"cpu", "gpu", "memory", "cooling", "dc-jack"} <= parts_list()


def test_a_mode_switch_returns_the_parts_it_was_given():
    """The zero is not a constant. nvpmodel changes settings and hands the
    parts back; swapping one part moves the counter by two."""
    kit = new_kit(MODE["super-15w"])
    switched = set_power_mode(kit, MODE["super-25w"])
    assert switched["mode"] is MODE["super-25w"]
    assert switched["parts"] == kit["parts"]
    assert hardware_changed(kit["parts"], switched["parts"]) == 0

    swapped = swap_module(switched, "memory", "memory-16gb")
    assert hardware_changed(kit["parts"], swapped["parts"]) == 2
    assert hardware_changed(kit["parts"], kit["parts"] | {"second-fan"}) == 1


def test_the_same_hardware_is_lit_at_15_w_and_at_25_w():
    """Generation lights identical hardware in both modes; only the row on
    the software side differs."""
    low, high, steady = _at("low"), _at("high"), _at("steady")
    assert _hardware_lit(low) == _hardware_lit(high) == _hardware_lit(steady)
    assert {"cpu", "gpu", "memory"} <= _hardware_lit(low)
    assert set(low.active_regions) - HARDWARE == {"mode-15w"}
    assert set(high.active_regions) - HARDWARE == {"mode-25w"}


def test_settings_are_what_changed_and_they_change_back():
    """The counter that is allowed to move: four of a row's five settings
    differ between the 15 W and 25 W rows, and all return."""
    assert len(SETTING_KEYS) == 5
    assert settings_changed(MODE["super-15w"], MODE["super-25w"]) == 4
    assert [s.settings_changed for s in simulate()] == [0, 0, 0, 0, 4, 4, 4, 0]
    assert [s.power_mode for s in simulate()] == [
        "15W", "15W", "15W", "15W", "25W", "25W", "25W", "15W",
    ]
    assert [s.nvpmodel_id for s in simulate()] == [0, 0, 0, 0, 1, 1, 1, 0]


def test_the_rows_are_nvidias_table():
    """Every cap in the trace is the documented row, not a number typed
    into a step."""
    assert [(m.config, m.name) for m in MODES] == [
        ("original", "15W"), ("original", "7W"),
        ("super", "15W"), ("super", "25W"), ("super", "MAXN_SUPER"),
    ]
    low, high, maxn = MODE["super-15w"], MODE["super-25w"], MODE["super-maxn"]
    assert (low.budget_watts, low.cpu_max_mhz, low.gpu_max_mhz, low.memory_max_mhz) == (15, 1497.6, 612, 2133)
    assert (high.budget_watts, high.cpu_max_mhz, high.gpu_max_mhz, high.memory_max_mhz) == (25, 1344, 918, 3199)
    assert (maxn.budget_watts, maxn.cpu_max_mhz, maxn.gpu_max_mhz, maxn.memory_max_mhz) == (None, 1728, 1020, 3199)
    assert {m.cpu_cores_online for m in MODES if m.config == "super"} == {6}
    for s in simulate():
        row = MODE["super-15w"] if s.power_mode == "15W" else MODE["super-25w"]
        assert s.mode_budget_watts == row.budget_watts
        assert (s.cpu_max_mhz, s.gpu_max_mhz, s.memory_max_mhz, s.cpu_cores_online) == (
            row.cpu_max_mhz, row.gpu_max_mhz, row.memory_max_mhz, row.cpu_cores_online
        )


def test_the_25_w_row_spends_its_budget_on_the_gpu_and_the_memory():
    """A row divides a budget: GPU and memory clocks go up by half, the CPU
    cap goes down, and the core count does not move."""
    low, high = MODE["super-15w"], MODE["super-25w"]
    assert high.gpu_max_mhz / low.gpu_max_mhz == 1.5
    assert abs(high.memory_max_mhz / low.memory_max_mhz - 1.5) < 0.001
    assert high.cpu_max_mhz < low.cpu_max_mhz
    assert high.cpu_cores_online == low.cpu_cores_online


def test_the_update_added_rows_the_original_table_did_not_have():
    original = [m for m in MODES if m.config == "original"]
    assert max(m.budget_watts for m in original) == 15
    assert max(m.gpu_max_mhz for m in original) == 624.75
    assert max(m.memory_max_mhz for m in original) == 2133
    assert MODE["super-25w"].gpu_max_mhz > 624.75
    # The 15 W rows of the two tables are within 2% of each other, which is
    # what lets NVIDIA's original-configuration rate stand in for the trace.
    a, b = MODE["original-15w"], MODE["super-15w"]
    assert abs(a.gpu_max_mhz - b.gpu_max_mhz) / a.gpu_max_mhz < 0.021
    assert abs(a.cpu_max_mhz - b.cpu_max_mhz) / a.cpu_max_mhz < 0.02


def test_no_switch_in_the_trace_needs_a_reboot():
    assert not needs_reboot(MODE["super-15w"], MODE["super-25w"])
    assert needs_reboot(MODE["original-15w"], MODE["super-25w"])
    assert all(s.powered for s in simulate()[1:])
    # The model stays resident across both switches.
    assert {s.memory_used_gb for s in simulate()[2:]} == {4.2}


# ---- The budget ledger ----------------------------------------------------


def test_the_module_never_draws_more_than_the_mode_allows():
    for s in simulate():
        assert s.watts_over_mode_budget == 0, f"step {s.step} ({s.phase})"
        assert s.module_watts <= s.mode_budget_watts, s.step


def test_the_ledger_is_recomputed_from_the_loads():
    """moduleWatts is the sum of the four columns, exactly, and headroom,
    over-budget and the kit total follow from it."""
    for raw, s in zip(_steps(), simulate()):
        assert set(raw["loads"]) == set(LOAD_COLUMNS)
        columns = s.cpu_watts + s.gpu_watts + s.memory_watts + s.soc_watts
        assert round(columns, 1) == s.module_watts, s.step
        assert round(sum(raw["loads"].values()), 1) == s.module_watts, s.step
        assert round(s.mode_budget_watts - s.module_watts, 1) == s.headroom_watts
        assert s.watts_over_mode_budget == round(max(0.0, s.module_watts - s.mode_budget_watts), 1)
        assert s.kit_watts == round(s.module_watts + s.carrier_watts, 1)


def test_the_25_w_loads_would_read_over_in_the_15_w_row():
    """The zero is not a copy, and this is why the speed needed a new row."""
    loads = dict(_steps()[5]["loads"])
    assert power_ledger(loads, 25.0)["over"] == 0
    against_15 = power_ledger(loads, 15.0)
    assert against_15["module"] == 24.0
    assert against_15["over"] == 9.0 and against_15["headroom"] == -9.0


def test_both_budgets_are_genuinely_approached():
    """Fitting under a budget proves little at idle. Generation spends at
    least 95% of whichever budget is in force."""
    for phase in ("low", "high", "steady", "restore"):
        s = _at(phase)
        assert 0 < s.headroom_watts <= 1.0, phase
        assert s.module_watts >= 0.95 * s.mode_budget_watts, phase
    assert _at("high").module_watts > _at("low").mode_budget_watts


def test_unpowered_draws_nothing_and_lights_nothing():
    off = simulate()[0]
    assert not off.powered and off.module_watts == off.kit_watts == 0
    assert off.active_regions == []
    assert [s.powered for s in simulate()] == [False] + [True] * 7
    for s in simulate()[1:]:
        assert set(POWER_PATH) <= set(s.active_regions), s.step
        assert s.module_watts > 0


# ---- Rate, energy and heat: what the higher row buys and costs ------------


def test_the_same_model_runs_faster_and_the_ends_are_nvidias():
    assert (RATE_ORIGINAL_TOK_S, RATE_SUPER_TOK_S) == (27.7, 43.1)
    assert token_rate(MODE["super-15w"]) == 27.7
    assert token_rate(MODE["super-maxn"]) == 43.1
    low, high = _at("low"), _at("high")
    assert low.tokens_per_second == 27.7
    assert high.tokens_per_second == token_rate(MODE["super-25w"])
    assert 27.7 < high.tokens_per_second < 43.1
    assert round(high.tokens_per_second / low.tokens_per_second, 1) == 1.4
    assert _at("steady").tokens_per_second == high.tokens_per_second
    assert _at("restore").tokens_per_second == low.tokens_per_second
    for s in simulate():
        if s.phase not in ("low", "high", "steady", "restore"):
            assert s.tokens_per_second == 0 == s.tokens_per_joule, s.step


def test_the_higher_mode_buys_fewer_tokens_per_joule():
    """The honest cost: more rate for proportionally more power."""
    low, high = _at("low"), _at("high")
    assert low.tokens_per_joule == round(27.7 / 14.5, 2) == 1.91
    assert high.tokens_per_joule == round(high.tokens_per_second / 24.0, 2)
    assert high.tokens_per_joule < low.tokens_per_joule
    assert high.module_watts / low.module_watts > high.tokens_per_second / low.tokens_per_second


def test_thermal_steady_state_is_hotter_and_under_the_trip_point():
    assert THROTTLE_TRIP_C == 99
    low, high, steady, restore = _at("low"), _at("high"), _at("steady"), _at("restore")
    assert low.junction_temp_c < high.junction_temp_c < steady.junction_temp_c
    assert 15 < steady.junction_temp_c - low.junction_temp_c < 25
    assert abs(steady.junction_temp_c - steady_temp(24.0)) < 1.0
    assert restore.junction_temp_c < steady.junction_temp_c
    assert steady.fan_percent == max(s.fan_percent for s in simulate())
    for s in simulate():
        assert s.throttled is (s.junction_temp_c >= THROTTLE_TRIP_C) is False, s.step


def test_without_the_fan_the_25_w_row_would_throttle():
    """The margin is real: the same load on the illustrative fanless
    resistance settles above the trip point, and the 15 W row does not."""
    assert is_throttled(steady_temp(24.0, R_TH_NO_FAN_C_PER_W))
    assert not is_throttled(steady_temp(14.5, R_TH_NO_FAN_C_PER_W))
    assert not is_throttled(steady_temp(24.0))


def test_the_thermal_steady_state_is_the_unique_longest_stage():
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    assert costs.count(max(costs)) == 1
    assert trace[costs.index(max(costs))].phase == "steady"


# ---- The second lesson: 8 GB decides what fits ----------------------------


def test_the_memory_pool_is_eight_gigabytes_in_every_mode():
    assert MEMORY_TOTAL_GB == 8
    for s in simulate():
        assert s.memory_total_gb == 8, s.step
        assert round(s.memory_used_gb + s.memory_free_gb, 1) == 8, s.step
        assert s.memory_free_gb >= 0
    assert _at("low").memory_used_gb == _at("high").memory_used_gb == 4.2
    assert [s.memory_used_gb for s in simulate()[:3]] == [0, 1.6, 4.2]


def test_what_fits_does_not_depend_on_the_mode():
    """model_fits takes no mode. The trace's model fits; one whose weights
    need 7 GB does not, and the ledger says by how much."""
    assert model_fits(2.0) and model_fits(5.0)
    assert not model_fits(7.0)
    over = memory_ledger({"system": 1.6, "weights": 7.0, "runtime": 0.6})
    assert over["used"] == 9.2 and over["over"] == 1.2 and over["free"] == -1.2


# ---- What is lit ----------------------------------------------------------


def test_exactly_one_row_is_lit_whenever_the_kit_is_powered():
    by_name = {"15W": "mode-15w", "25W": "mode-25w"}
    for s in simulate()[1:]:
        rows = [rid for rid in s.active_regions if KIND[rid] == "mode"]
        assert rows == [by_name[s.power_mode]], s.step
    assert all("mode-maxn" not in s.active_regions for s in simulate())


def test_nvpmodel_is_lit_exactly_when_a_row_is_applied():
    lit = [s.phase for s in simulate() if "nvpmodel" in s.active_regions]
    assert lit == ["boot", "switch", "restore"]


def test_the_gpu_and_fan_are_lit_whenever_tokens_flow():
    for s in simulate():
        if s.tokens_per_second > 0:
            assert {"gpu", "memory", "cooling"} <= set(s.active_regions), s.step
        if "gpu" in s.active_regions:
            assert s.memory_used_gb == 4.2, s.step
    assert "m2-nvme" in _at("load").active_regions
    assert "sd-card" in _at("boot").active_regions


def test_the_clock_advances_and_the_long_runs_are_ten_minutes():
    minutes = [s.elapsed_minutes for s in simulate()]
    assert minutes[0] == 0 and minutes == sorted(minutes)
    assert round(minutes[3] - minutes[2], 1) == 10 == round(minutes[6] - minutes[5], 1)


def test_stand_ins_are_labelled_in_the_prose():
    """At the standard level every step that quotes component watts says
    they are illustrative, and the rates name their source."""
    for s in simulate():
        if s.phase in ("boot", "load", "low", "high", "steady", "restore"):
            assert "illustrative" in s.description, s.step
    assert "NVIDIA" in _at("low").description
    assert "interpolation" in _at("high").description
    assert "does not publish" in _at("high").description
    # The live switch is NVIDIA's reboot rule applied to NVIDIA's shipped
    # file, and the copy says it was not observed on hardware.
    assert "NVIDIA's file" in _at("switch").description
    assert "not timed it on a kit" in _at("switch").description
