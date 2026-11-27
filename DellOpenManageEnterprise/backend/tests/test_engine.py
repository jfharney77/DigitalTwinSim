"""Full-trace invariants for the OpenManage Enterprise baseline engine.

House style: assert over the whole ``simulate()`` trace, no HTTP layer. Every
counter is recomputed here from the per-device table the trace carries, so a
counter typed in by hand would fail."""

from __future__ import annotations

from typing import get_args

import pytest
from pydantic import ValidationError

from app.anatomy import ANATOMY
from app.engine import (
    BASELINE,
    BASELINE_INFO,
    COMPONENTS,
    PHASES,
    REBOOT_BASE_MINUTES,
    REBOOT_MINUTES_PER_UPDATE,
    cycle_cost_for_downtime,
    simulate,
)
from app.models import BaselinePhase, BaselineState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = list(PHASES)
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
KIND = {r.id: r.kind for r in ANATOMY.regions}
NEEDS_REBOOT = {c.id: c.needs_host_reboot for c in COMPONENTS}
GROUPS = sorted({d.group for d in simulate()[0].devices})


def _steps(phase: str) -> list[BaselineState]:
    found = [s for s in simulate() if s.phase == phase]
    assert found, phase
    return found


def _one(phase: str) -> BaselineState:
    found = _steps(phase)
    assert len(found) == 1, phase
    return found[0]


def _kinds(state: BaselineState) -> set[str]:
    return {KIND[r] for r in state.active_regions}


def _installed(state: BaselineState) -> dict[tuple[str, str], str]:
    return {(d.id, c.component): c.installed for d in state.devices for c in d.components}


def _console_drift(d) -> list[str]:
    return [c.component for c in d.components
            if c.inventoried is not None and c.inventoried != BASELINE[c.component]]


def _real_drift(d) -> list[str]:
    return [c.component for c in d.components if c.installed != BASELINE[c.component]]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_phases_match_the_model():
    assert PHASE_ORDER == list(get_args(BaselinePhase))
    seen = [s.phase for s in simulate()]
    assert list(dict.fromkeys(seen)) == PHASE_ORDER
    # Every phase is one step except the window, which rolls in two waves.
    for phase in PHASE_ORDER:
        assert len(_steps(phase)) == (2 if phase == "window" else 1), phase


def test_the_fleet_is_six_servers_in_three_groups_of_two():
    for s in simulate():
        assert len(s.devices) == 6, s.step
        assert sorted({d.group for d in s.devices}) == GROUPS
        for g in GROUPS:
            assert sum(d.group == g for d in s.devices) == 2
        for d in s.devices:
            assert KIND[d.host_region] == "server" and KIND[d.idrac_region] == "idrac"
            assert [c.component for c in d.components] == [c.id for c in COMPONENTS]
    assert len(GROUPS) == 3
    assert BASELINE == {c.id: c.baseline_version for c in BASELINE_INFO.components}


# --- every counter is computed from the device table -------------------------


def test_devices_out_of_baseline_is_recomputed_from_inventory_on_every_step():
    """The hero counter is the console's inventory compared with the
    baseline, recomputed here independently. It is None until both exist."""
    for s in simulate():
        inventoried = all(c.inventoried is not None for d in s.devices for c in d.components)
        if not (s.baseline_defined and inventoried):
            assert s.devices_out_of_baseline is None, s.step
            assert s.components_out_of_baseline is None, s.step
            assert all(d.drift == [] for d in s.devices), s.step
            continue
        drift = {d.id: _console_drift(d) for d in s.devices}
        assert s.devices_out_of_baseline == sum(1 for v in drift.values() if v), s.step
        assert s.components_out_of_baseline == sum(len(v) for v in drift.values()), s.step
        for d in s.devices:
            assert d.drift == drift[d.id], (s.step, d.id)


def test_the_other_counters_are_recomputed_too():
    trace = simulate()
    for s in trace:
        assert s.devices_discovered == sum(d.discovered for d in s.devices), s.step
        assert s.devices_inventoried == sum(
            all(c.inventoried is not None for c in d.components) for d in s.devices
        ), s.step
        assert s.servers_serving == sum(d.power == "serving" for d in s.devices), s.step
        assert s.updates_staged == sum(
            c.staged is not None for d in s.devices for c in d.components
        ), s.step
        if s.baseline_defined:
            assert s.devices_actually_drifted == sum(1 for d in s.devices if _real_drift(d)), s.step
        else:
            assert s.devices_actually_drifted is None, s.step
        current = s.devices_inventoried == len(s.devices) and all(
            c.inventoried == c.installed for d in s.devices for c in d.components
        )
        assert s.inventory_current == current, s.step


def test_the_drift_is_real_and_not_everywhere():
    """The report has something to find, and something to leave alone."""
    check = _one("check")
    assert check.devices_out_of_baseline == 4
    assert check.components_out_of_baseline == 8
    clean = [d for d in check.devices if not d.drift]
    assert len(clean) == 2 and len({d.group for d in clean}) == 1
    drifted_components = {c for d in check.devices for c in d.drift}
    assert drifted_components == {c.id for c in COMPONENTS}


# --- unplanned reboots: exists to be 0 ---------------------------------------


def test_no_server_reboots_outside_the_window():
    """Recounted from the device table: a host is down only on steps where
    the window is open."""
    for s in simulate():
        down = [d.id for d in s.devices if d.power == "rebooting"]
        if down:
            assert s.window_open and s.phase == "window", (s.step, down)
        assert s.unplanned_reboots == 0, s.step
    outside = sum(
        d.power == "rebooting" for s in simulate() if not s.window_open for d in s.devices
    )
    assert outside == 0


def test_the_window_is_open_only_in_the_window_phase():
    for s in simulate():
        assert s.window_open == (s.phase == "window"), s.step


def test_the_model_refuses_an_unplanned_reboot():
    """The claim is in the type, not only in the data."""
    base = simulate()[6].model_dump()
    with pytest.raises(ValidationError):
        BaselineState(**{**base, "unplanned_reboots": 1})


def test_planned_reboots_are_counted_from_the_table():
    trace = simulate()
    seen = 0
    for s in trace:
        seen += sum(d.power == "rebooting" for d in s.devices)
        assert s.planned_reboots == seen, s.step
    assert trace[-1].planned_reboots == 4


def test_staging_is_what_keeps_the_count_at_zero():
    """At the stage step updates that need a host restart are on the servers
    and not applied: the installed version is unchanged, the new one waits in
    the job queue, and every host is serving."""
    before, stage = _one("check"), _one("stage")
    old = _installed(before)
    assert stage.updates_staged > 0
    assert stage.servers_serving == 6
    for d in stage.devices:
        for c in d.components:
            if NEEDS_REBOOT[c.component]:
                assert c.installed == old[(d.id, c.component)], (d.id, c.component)
                if c.component in next(x for x in before.devices if x.id == d.id).drift:
                    assert c.staged == BASELINE[c.component], (d.id, c.component)
            else:
                assert c.staged is None, "nothing that needs no reboot waits for one"


def test_idrac_firmware_applies_without_a_host_reboot():
    """The management controller restarts itself; the host does not."""
    before, stage = _one("check"), _one("stage")
    changed = [
        d for d, b in zip(stage.devices, before.devices)
        if _installed_of(d, "idrac") != _installed_of(b, "idrac")
    ]
    assert len(changed) == 1
    d = changed[0]
    assert d.bmc_restarting and d.power == "serving"
    assert _installed_of(d, "idrac") == BASELINE["idrac"]
    for s in simulate():
        for x in s.devices:
            if x.bmc_restarting:
                assert s.phase == "stage" and x.power == "serving"


def _installed_of(device, component: str) -> str:
    return next(c.installed for c in device.components if c.component == component)


# --- nothing is written before the report exists -----------------------------


def test_nothing_is_written_to_a_server_before_the_compliance_report_exists():
    trace = simulate()
    first_report = next(s.step for s in trace if s.report_status != "none")
    assert trace[first_report].phase == "check"
    start = _installed(trace[0])
    for s in trace[: first_report + 1]:
        assert s.packages_written == 0, s.step
        assert s.updates_staged == 0, s.step
        assert _installed(s) == start, s.step
    assert trace[first_report + 1].packages_written > 0


def test_the_report_is_computed_from_stored_inventory_and_touches_no_server():
    check = _one("check")
    assert not ({"idrac", "server"} & _kinds(check))
    assert {"inventory", "baseline", "report", "console"} <= _kinds(check)
    assert check.report_status == "drift"


def test_the_baseline_needs_a_catalog_and_the_report_needs_both_and_an_inventory():
    trace = simulate()
    first = lambda pred: next(s.step for s in trace if pred(s))  # noqa: E731
    inv = first(lambda s: s.devices_inventoried == 6)
    cat = first(lambda s: s.catalog_chosen)
    base = first(lambda s: s.baseline_defined)
    rep = first(lambda s: s.report_status != "none")
    assert first(lambda s: s.devices_discovered == 6) < inv < base
    assert cat < base < rep
    for s in trace:
        if s.baseline_defined:
            assert s.catalog_chosen, s.step
        if s.devices_inventoried:
            assert s.devices_discovered == 6, s.step


def test_only_what_the_report_named_is_written():
    """The packages sent are exactly the drifted components the report
    listed: one each, none for a server that was already compliant."""
    check, stage = _one("check"), _one("stage")
    assert stage.packages_written == check.components_out_of_baseline
    assert simulate()[-1].packages_written == stage.packages_written


def test_compliant_servers_are_never_touched():
    check = _one("check")
    clean = {d.id for d in check.devices if not d.drift}
    clean_regions = {
        r for d in check.devices if d.id in clean for r in (d.host_region, d.idrac_region)
    }
    start = _installed(simulate()[0])
    for s in simulate():
        for d in s.devices:
            if d.id in clean:
                assert d.power == "serving" and not d.bmc_restarting, s.step
                assert d.downtime_minutes == 0
                assert all(c.staged is None for c in d.components)
                assert all(c.installed == start[(d.id, c.component)] for c in d.components)
        if s.phase in ("stage", "window"):
            assert not (clean_regions & set(s.active_regions)), s.step


# --- the window --------------------------------------------------------------


def test_the_window_applies_exactly_what_was_staged():
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        for b, d in zip(prev.devices, s.devices):
            if d.power != "rebooting":
                # A host that did not restart applied nothing that needs one.
                for cb, c in zip(b.components, d.components):
                    if NEEDS_REBOOT[c.component]:
                        assert c.installed == cb.installed, (s.step, d.id)
                continue
            queued = {c.component: c.staged for c in b.components if c.staged}
            assert queued, f"{d.id} rebooted with nothing staged"
            for cb, c in zip(b.components, d.components):
                want = queued.get(c.component, cb.installed)
                assert c.installed == want, (s.step, d.id, c.component)
                assert c.staged is None


def test_drift_closes_on_the_servers_at_the_window_and_nowhere_else():
    """The twin's own view of the metal: reboot-bound drift falls only on
    window steps, and reaches zero on the last one."""
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        if prev.devices_actually_drifted is None:
            continue
        if s.devices_actually_drifted < prev.devices_actually_drifted:
            assert s.phase == "window", s.step
    last_window = _steps("window")[-1]
    assert last_window.devices_actually_drifted == 0
    assert last_window.updates_staged == 0
    assert _steps("window")[0].devices_actually_drifted > 0


def test_no_group_is_ever_entirely_down():
    """The reboots roll: one server of a pair at a time, so every group keeps
    serving through its own maintenance."""
    for s in simulate():
        for g in GROUPS:
            assert any(d.group == g and d.power == "serving" for d in s.devices), (s.step, g)
    for s in _steps("window"):
        down = [d for d in s.devices if d.power == "rebooting"]
        assert down and len({d.group for d in down}) == len(down), s.step


def test_each_server_reboots_at_most_once():
    downs: dict[str, int] = {}
    for s in simulate():
        for d in s.devices:
            downs[d.id] = downs.get(d.id, 0) + (d.power == "rebooting")
    assert sorted(downs.values()) == [0, 0, 1, 1, 1, 1]


def test_the_window_is_the_longest_stage_and_its_cost_is_downtime():
    """The honest cost of the idea: real downtime per server. The dwell on a
    window step is computed from the server-minutes out of service in it."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    assert costs.count(max(costs)) == 1
    assert max(trace, key=lambda s: s.cycle_cost).phase == "window"
    window_costs = [s.cycle_cost for s in trace if s.phase == "window"]
    other_costs = [s.cycle_cost for s in trace if s.phase != "window"]
    assert min(window_costs) > max(other_costs)
    for prev, s in zip(trace, trace[1:]):
        if s.phase != "window":
            continue
        minutes = 0
        for b, d in zip(prev.devices, s.devices):
            if d.power == "rebooting":
                applied = sum(c.staged is not None for c in b.components)
                mine = REBOOT_BASE_MINUTES + REBOOT_MINUTES_PER_UPDATE * applied
                assert d.downtime_minutes - b.downtime_minutes == mine, d.id
                minutes += mine
            else:
                assert d.downtime_minutes == b.downtime_minutes, d.id
        assert minutes > 0
        assert s.cycle_cost == cycle_cost_for_downtime(minutes), s.step


def test_downtime_is_only_ever_the_planned_reboot():
    last = simulate()[-1]
    rebooted = [d for d in last.devices if d.downtime_minutes]
    assert len(rebooted) == last.planned_reboots == 4
    for s in simulate():
        if s.phase != "window":
            assert s.servers_serving == 6, s.step


# --- verify after, do not assume ---------------------------------------------


def test_job_success_is_not_compliance():
    """After the last reboot the servers really are at the baseline, and the
    console's counter has not moved: its inventory is from before the
    change. The report is marked stale, not compliant."""
    s = _steps("window")[-1]
    assert s.devices_actually_drifted == 0
    assert s.devices_out_of_baseline == 4
    assert not s.inventory_current
    assert s.report_status == "stale"


def test_the_counter_reaches_zero_only_when_a_fresh_inventory_proves_it():
    trace = simulate()
    zero = [s.step for s in trace if s.devices_out_of_baseline == 0]
    assert zero and trace[zero[0]].phase == "reinventory"
    assert zero == list(range(zero[0], len(trace)))
    re = _one("reinventory")
    assert re.inventory_current
    assert {d.idrac_region for d in re.devices} <= set(re.active_regions)
    assert "inventory" in _kinds(re)
    # A fresh inventory is evidence, and still not the verdict.
    assert re.report_status == "stale"


def test_compliance_is_declared_only_on_a_current_inventory():
    for s in simulate():
        if s.report_status == "compliant":
            assert s.inventory_current, s.step
            assert s.devices_out_of_baseline == 0 == s.devices_actually_drifted, s.step
            assert s.updates_staged == 0
    last = simulate()[-1]
    assert last.phase == "compliant" and last.report_status == "compliant"
    assert [s.report_status for s in simulate()].count("compliant") == 1


def test_the_report_goes_stale_the_moment_a_server_changes():
    """From the first write onward the report describes servers that no
    longer exist in that state."""
    trace = simulate()
    for prev, s in zip(trace, trace[1:]):
        if prev.report_status == "none" or s.report_status == "compliant":
            continue
        if _installed(s) != _installed(_one("check")):
            assert s.report_status == "stale", s.step


# --- the console is not in the data path -------------------------------------


def test_the_servers_serve_before_the_console_knows_them():
    first = simulate()[0]
    assert first.servers_serving == 6
    assert first.devices_discovered == 0
    assert "console" not in _kinds(first)
    assert _kinds(first) == {"workload"}


def test_every_workload_is_carried_on_every_step():
    workloads = {r.id for r in ANATOMY.regions if r.kind == "workload"}
    for s in simulate():
        assert workloads <= set(s.active_regions), s.step


def test_the_console_reaches_hosts_only_through_their_idracs():
    """A host region lights only while it reboots, and its iDRAC is lit with
    it; the console is on every managed step."""
    for s in simulate():
        for d in s.devices:
            if d.host_region in s.active_regions:
                assert d.power == "rebooting", (s.step, d.id)
                assert d.idrac_region in s.active_regions, (s.step, d.id)
            if d.power == "rebooting":
                assert d.host_region in s.active_regions
    for s in simulate()[1:]:
        assert "console" in _kinds(s), s.step


def test_configuration_compliance_is_not_part_of_this_trace():
    """It is on the map and in the catalog; this trace is a firmware
    baseline's life and does not pretend to exercise it."""
    for s in simulate():
        assert "config" not in _kinds(s), s.step


def test_only_one_catalog_is_chosen():
    s = _one("catalog")
    lit = [r for r in s.active_regions if KIND[r] == "catalog"]
    assert len(lit) == 1
    assert BASELINE_INFO.catalog


def test_illustrative_figures_are_labelled():
    last = simulate()[-1].description
    assert "illustrative" in last
