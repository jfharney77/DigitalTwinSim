"""Full-trace invariants for the BlueField-3 engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

A note on the hero counters. The trace is authored data, so "the counter is
zero" would prove nothing if the zero were typed in. Neither is.

``hostCoresSpentOnInfrastructure`` is recomputed here from the task ledger and
from the anatomy's geometry (which side of the link the region is drawn on),
independently of the engine's own zone table. The same function is then run
over the NIC-mode placement of the same tasks and must give a non-zero answer.

``policyChangesFromHost`` is recomputed here from the attempt ledger. The
attempts are real records, six of them, and their outcomes come from one
function of the card's mode. The same six are then adjudicated under the mode
the card ships in, and under NIC mode, and must give non-zero answers, so the
zero is a property of the mode and not of the function.
"""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    CVE_VIRTIO_NET,
    DPU_ARM_CORES,
    FIXED_VIRTIO_NET_GA,
    FIXED_VIRTIO_NET_LTS,
    FLOW_PACKETS,
    FORBIDDEN_FLOWS,
    FORBIDDEN_PACKETS,
    HOST_CORES,
    HOST_PRIVILEGES,
    HOST_SIDE,
    BOOT_LABEL,
    LOCKDOWN_LABEL,
    LONGEST_LABEL,
    POWER_CYCLE_LABEL,
    POWER_CYCLE_MS,
    MANAGEMENT_CHANNELS,
    POLICY_RULES,
    QUARANTINED_PACKETS,
    QUARANTINE_RULES,
    SIGNATURE_LABEL,
    ZONES,
    adjudicate,
    attempts_under,
    host_cores_spent_on_infrastructure,
    mode_rows,
    policy_changes,
    simulate,
    state_reads,
    tasks_under,
)
from app.leveling import LEVELS, leveled
from app.models import InfraTask
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "dpuboot", "lockdown", "program", "handover", "firstpacket",
    "fastpath", "compromise", "quarantine", "limits", "aftermath",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
LINK = BY_ID["pcie-link"]
HOST_KINDS = {"workload", "hostos", "hostcpu", "hostmemory"}


def _host_side_by_drawing(region_id: str) -> bool:
    """The tenant's, decided from the drawing: a host-kind region drawn left
    of the link."""
    r = BY_ID[region_id]
    return r.kind in HOST_KINDS and r.x + r.w < LINK.x


def _right_of_link(region_id: str) -> bool:
    return BY_ID[region_id].x > LINK.x + LINK.w


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_trace_is_fourteen_steps():
    """Thirteen until 5 December 2026 (DCI-020), when the power cycle NVIDIA
    requires after the restriction became a step of its own."""
    assert len(simulate()) == 14


# --- hero counter one: where the infrastructure runs ------------------------


def test_no_host_core_is_ever_spent_on_infrastructure():
    """Recomputed from the task ledger and the geometry."""
    for s in simulate():
        recomputed = sum(t.cores for t in s.tasks if _host_side_by_drawing(t.region_id))
        assert recomputed == 0, s.step
        assert s.host_cores_spent_on_infrastructure == recomputed, s.step


def test_the_engines_zone_table_agrees_with_the_drawing():
    for rid in ZONES:
        assert (rid in HOST_SIDE) == _host_side_by_drawing(rid), rid
        if ZONES[rid] in {"dpu", "outside"}:
            assert _right_of_link(rid), rid


def test_the_core_counter_is_not_vacuous():
    """Put a task on the host's processors and the same function counts it."""
    on_host = [InfraTask(id="x", label="x", region_id="host-cpu", cores=3)]
    assert host_cores_spent_on_infrastructure(on_host) == 3
    on_dpu = [InfraTask(id="x", label="x", region_id="dpu-os", cores=3)]
    assert host_cores_spent_on_infrastructure(on_dpu) == 0
    in_pipeline = [InfraTask(id="x", label="x", region_id="hw-pipeline", cores=0)]
    assert host_cores_spent_on_infrastructure(in_pipeline) == 0


def test_the_infrastructure_is_real_and_is_running_somewhere():
    """Zero on the host is only interesting if the work exists: once the
    host is up, six tasks run, three of them on Arm cores."""
    trace = simulate()
    for s in trace:
        for t in s.tasks:
            assert t.region_id in BY_ID and _right_of_link(t.region_id), (s.step, t.id)
        ids = [t.id for t in s.tasks]
        assert len(ids) == len(set(ids)), s.step
        assert s.dpu_arm_cores_busy == sum(t.cores for t in s.tasks)
        assert s.dpu_arm_cores_busy <= DPU_ARM_CORES == 16
    for s in trace:
        if s.host_powered:
            assert len(s.tasks) == 6, s.step
            assert s.dpu_arm_cores_busy == 5, s.step
            assert {t.region_id for t in s.tasks} == {"dpu-os", "hw-pipeline"}


def test_tasks_only_run_once_the_dpu_is_up_and_never_shrink():
    counts = [len(s.tasks) for s in simulate()]
    assert counts == sorted(counts)
    for s in simulate():
        if not s.dpu_up:
            assert s.tasks == [], s.step
    assert counts[0] == 0 and counts[-1] == 6


def test_every_host_core_is_the_tenants():
    """The exact arithmetic: tenant cores + infrastructure cores on the host
    = the host's cores, whenever the host is on."""
    for s in simulate():
        assert s.host_cores == HOST_CORES == 64
        if s.host_powered:
            assert s.host_cores_for_tenant + s.host_cores_spent_on_infrastructure == HOST_CORES
            assert s.host_cores_for_tenant == 64
        else:
            assert s.host_cores_for_tenant == 0


def test_the_same_tasks_in_nic_mode_land_on_host_cores():
    """The counterfactual half: same tasks, same core counts, the Arm cores
    inactive, so the software has only the host to run on."""
    dpu = tasks_under("zero-trust")
    nic = tasks_under("nic")
    assert [(t.id, t.cores) for t in dpu] == [(t.id, t.cores) for t in nic]
    assert host_cores_spent_on_infrastructure(dpu) == 0
    assert host_cores_spent_on_infrastructure(nic) == 5 > 0
    # hardware tasks stay in the pipeline either way: a plain adapter
    # offloads them too, and the twin does not pretend otherwise.
    assert {t.id for t in nic if t.region_id == "hw-pipeline"} == {
        "overlay", "firewall", "encryption",
    }
    assert sum(t.cores for t in dpu) == 5


# --- hero counter two: who can change the policy -----------------------------


def test_six_attempts_are_made_and_none_changes_the_policy():
    """Recomputed from the attempt ledger, step by step."""
    made = changed = read = 0
    for s in simulate():
        for a in s.attempts:
            made += 1
            assert a.outcome in {"refused", "dropped"}, (s.step, a.id)
            assert a.outcome == adjudicate(s.dpu_mode, a.channel)
            if a.effect == "change" and a.outcome in {"allowed", "forwarded"}:
                changed += 1
            if a.effect == "read" and a.outcome == "allowed":
                read += 1
        assert s.host_attempts_total == made, s.step
        assert s.policy_changes_from_host == changed == 0, s.step
        assert s.host_reads_of_dpu_state == read == 0, s.step
    assert made == 6
    ids = [a.id for s in simulate() for a in s.attempts]
    assert len(ids) == len(set(ids)) == 6


def test_the_attempts_cover_every_channel_nvidia_lists_and_the_data_path():
    channels = [a.channel for s in simulate() for a in s.attempts]
    assert set(channels) == {*MANAGEMENT_CHANNELS, "traffic"}
    assert set(MANAGEMENT_CHANNELS) == {
        "rshim", "fw-flash", "port-owner", "counters", "tracer",
    }


def test_attempts_are_only_made_by_a_hostile_host_in_zero_trust_mode():
    for s in simulate():
        if s.attempts:
            assert s.host_hostile and s.tenant_has_root and s.host_powered, s.step
            assert s.dpu_mode == "zero-trust" and s.phase == "compromise", s.step


def test_the_same_attempts_succeed_in_the_mode_the_card_ships_in():
    """The adversarial counterfactual. Without the lockdown step, three of
    the five management attempts change the policy and two read state."""
    shipped = attempts_under("dpu")
    assert len(shipped) == 6
    assert policy_changes(shipped) == 3
    assert state_reads(shipped) == 2
    by_id = {a.id: a for a in shipped}
    assert by_id["push-dpu-image"].outcome == "allowed"
    assert by_id["flash-firmware"].outcome == "allowed"
    assert by_id["take-port-ownership"].outcome == "allowed"
    # the policy is still on the card at the moment the traffic is sent
    assert by_id["forbidden-traffic"].outcome == "dropped"
    restricted = attempts_under("zero-trust")
    assert policy_changes(restricted) == 0 and state_reads(restricted) == 0


def test_the_lockdown_step_is_what_makes_the_difference():
    """Adjudicate the trace's own attempts against the mode of the step just
    before lockdown: the answer is not zero."""
    trace = simulate()
    command, lock = [s for s in trace if s.phase == "lockdown"]
    # The command sets the restriction; the power cycle puts it in force.
    assert command.label == LOCKDOWN_LABEL and command.dpu_mode == "dpu"
    assert lock.label == POWER_CYCLE_LABEL and lock.step == command.step + 1
    before = trace[lock.step - 1]
    assert before.dpu_mode == "dpu" and lock.dpu_mode == "zero-trust"
    assert policy_changes(attempts_under(before.dpu_mode)) == 3
    assert policy_changes(attempts_under(lock.dpu_mode)) == 0
    assert HOST_PRIVILEGES["zero-trust"] == frozenset()
    assert HOST_PRIVILEGES["dpu"] == frozenset(MANAGEMENT_CHANNELS)
    # ...and it is taken before the host ever has power.
    first_power = next(s for s in trace if s.host_powered)
    assert lock.step < first_power.step
    assert all(s.dpu_mode == "zero-trust" for s in trace[lock.step:])


def test_the_mode_table_runs_the_same_counts_under_all_three_modes():
    rows = {r.id: r for r in mode_rows()}
    assert list(rows) == ["zero-trust", "dpu", "nic"]
    zt, dpu, nic = rows["zero-trust"], rows["dpu"], rows["nic"]
    assert all(r.attempts_made == 6 for r in rows.values())
    assert (zt.host_cores_spent_on_infrastructure, zt.policy_changes_from_host,
            zt.host_reads_of_dpu_state) == (0, 0, 0)
    assert (dpu.host_cores_spent_on_infrastructure, dpu.policy_changes_from_host,
            dpu.host_reads_of_dpu_state) == (0, 3, 2)
    assert (nic.host_cores_spent_on_infrastructure, nic.policy_changes_from_host,
            nic.host_reads_of_dpu_state) == (5, 4, 2)
    assert nic.arm_cores == "inactive"
    for r in rows.values():
        assert "NVIDIA" in r.basis
    # the trace's last step agrees with its own row
    last = simulate()[-1]
    assert last.policy_changes_from_host == zt.policy_changes_from_host
    assert last.host_cores_spent_on_infrastructure == zt.host_cores_spent_on_infrastructure


def test_the_policy_version_is_a_ledger_of_who_changed_it():
    """version = changes from the operator + changes from the host, and the
    second term is zero, so every version is the operator's."""
    trace = simulate()
    for s in trace:
        assert s.policy_version == s.policy_changes_from_operator + s.policy_changes_from_host
    assert [s.policy_version for s in trace] == [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2]
    assert trace[5].policy_rules == POLICY_RULES and trace[11].policy_rules == QUARANTINE_RULES
    # the rules do not move during the attack
    attack = [s for s in trace if s.phase == "compromise"]
    assert len(attack) == 2
    assert {(s.policy_version, s.policy_rules) for s in attack} == {(1, POLICY_RULES)}
    assert (trace[attack[0].step - 1].policy_version, trace[attack[0].step - 1].policy_rules) == (1, POLICY_RULES)


# --- the order of bring-up ---------------------------------------------------


def test_the_dpu_boots_first_and_independently():
    """Up, restricted and programmed before the host has power, and no
    host-side region or link is lit on any step before the handover."""
    trace = simulate()
    up = next(s for s in trace if s.dpu_up)
    programmed = next(s for s in trace if s.policy_version == 1)
    power = next(s for s in trace if s.host_powered)
    assert up.step < programmed.step < power.step
    assert power.phase == "handover"
    for s in trace[:power.step]:
        assert not s.host_powered and not s.tenant_has_root
        for rid in s.active_regions:
            assert _right_of_link(rid), (s.step, rid)
    assert not trace[0].dpu_up and trace[0].dpu_mode == "off"


def test_the_operators_changes_arrive_on_the_out_of_band_path():
    """Each step that changes the policy lights the operator, the
    out-of-band port and the DPU's OS; the first lights nothing of the
    host's, and the second arrives while the host is hostile."""
    trace = simulate()
    changes = [b for a, b in zip(trace, trace[1:])
               if b.policy_changes_from_operator > a.policy_changes_from_operator]
    assert [s.phase for s in changes] == ["program", "quarantine"]
    for s in changes:
        assert {"operator-control", "oob-port", "dpu-os", "hw-pipeline"} <= set(s.active_regions)
    assert not set(changes[0].active_regions) & HOST_SIDE
    assert changes[1].host_hostile and changes[1].quarantined
    assert [s.quarantined for s in trace] == [False] * 11 + [True] * 3


def test_the_host_is_handed_over_with_the_boot_volume_served_by_the_dpu():
    s = next(x for x in simulate() if x.phase == "handover")
    assert s.tenant_has_root and not s.host_hostile
    assert {"platform-bmc", "pcie-link", "emulated-devices", "dpu-os"} <= set(s.active_regions)
    storage = next(t for t in s.tasks if t.id == "storage-emulation")
    assert storage.region_id == "dpu-os"
    assert "SNAP" in s.description and "representative" in s.description


# --- the packet ledger ---------------------------------------------------------


def test_every_packet_is_accounted_for_exactly():
    """sent = forwarded + dropped = via Arm + in hardware, on every step,
    recomputed from the batches."""
    sent = fwd = drop = arm = hw = 0
    for s in simulate():
        for b in s.batches:
            sent += b.count
            fwd += b.count if b.verdict == "forward" else 0
            drop += b.count if b.verdict == "drop" else 0
            arm += b.count if b.path == "arm" else 0
            hw += b.count if b.path == "hardware" else 0
        assert s.packets_from_host == sent, s.step
        assert s.packets_forwarded == fwd and s.packets_dropped == drop, s.step
        assert s.packets_via_arm == arm and s.packets_in_hardware == hw, s.step
        assert s.packets_from_host == s.packets_forwarded + s.packets_dropped
        assert s.packets_from_host == s.packets_via_arm + s.packets_in_hardware
    last = simulate()[-1]
    assert last.packets_from_host == 1 + FLOW_PACKETS + FORBIDDEN_PACKETS + QUARANTINED_PACKETS == 1_007_001
    assert last.packets_forwarded == 1 + FLOW_PACKETS == 1_000_001
    assert last.packets_dropped == FORBIDDEN_PACKETS + QUARANTINED_PACKETS == 7_000
    assert last.packets_via_arm == 1 + FORBIDDEN_FLOWS == 51


def test_no_packet_moves_before_the_host_is_up():
    for s in simulate():
        if not s.host_powered:
            assert s.batches == [] and s.packets_from_host == 0


def test_the_first_packet_goes_to_the_arm_cores_and_the_rest_do_not():
    trace = simulate()
    first = next(s for s in trace if s.phase == "firstpacket")
    fast = next(s for s in trace if s.phase == "fastpath")
    assert [(b.count, b.path, b.verdict) for b in first.batches] == [(1, "arm", "forward")]
    assert "arm-cores" in first.active_regions and "hw-pipeline" in first.active_regions
    assert first.flows_offloaded == 1 and trace[first.step - 1].flows_offloaded == 0
    assert [(b.count, b.path, b.verdict) for b in fast.batches] == [
        (FLOW_PACKETS, "hardware", "forward")]
    assert "arm-cores" not in fast.active_regions and "dpu-os" not in fast.active_regions
    assert "hw-pipeline" in fast.active_regions and "network-ports" in fast.active_regions


def test_every_packet_from_the_host_lights_the_pipeline():
    """The geometry's claim, in the trace: no step with packets skips it."""
    for s in simulate():
        if s.batches:
            assert {"pcie-link", "emulated-devices", "hw-pipeline"} <= set(s.active_regions), s.step


def test_forbidden_traffic_is_all_dropped_and_none_reaches_the_ports():
    trace = simulate()
    s = next(x for x in trace if any(a.channel == "traffic" for a in x.attempts))
    assert sum(b.count for b in s.batches) == FORBIDDEN_PACKETS
    assert all(b.verdict == "drop" for b in s.batches)
    assert [(b.count, b.path) for b in s.batches] == [
        (FORBIDDEN_FLOWS, "arm"), (FORBIDDEN_PACKETS - FORBIDDEN_FLOWS, "hardware")]
    assert "network-ports" not in s.active_regions
    assert "datacenter-network" not in s.active_regions
    assert s.packets_forwarded == trace[s.step - 1].packets_forwarded
    assert s.flows_offloaded == 1 + FORBIDDEN_FLOWS
    q = next(x for x in trace if x.phase == "quarantine")
    assert all(b.verdict == "drop" and b.path == "hardware" for b in q.batches)
    assert "network-ports" not in q.active_regions


# --- the signature step --------------------------------------------------------


def test_the_host_is_owned_and_the_policy_holds():
    """The signature step: five management attempts, every lit region on
    the host's side or at the card's host-facing edge, the policy where it
    was, and nothing of the DPU's own computer lit."""
    trace = simulate()
    s = next(x for x in trace if x.label == SIGNATURE_LABEL)
    assert s.phase == "compromise" and s.host_hostile and s.tenant_has_root
    assert [a.channel for a in s.attempts] == list(MANAGEMENT_CHANNELS)
    assert all(a.outcome == "refused" for a in s.attempts)
    assert s.host_attempts_total == 5 and s.policy_changes_from_host == 0
    lit = set(s.active_regions)
    assert HOST_SIDE <= lit
    assert lit - HOST_SIDE == {"pcie-link", "emulated-devices"}
    assert not lit & {"dpu-os", "hw-pipeline", "arm-cores", "dpu-memory", "dpu-bmc"}
    prev = trace[s.step - 1]
    assert (s.policy_version, s.policy_rules) == (prev.policy_version, prev.policy_rules)
    assert s.batches == []


def test_hostility_is_never_undone_and_starts_after_the_fast_path():
    flags = [s.host_hostile for s in simulate()]
    first = flags.index(True)
    assert all(flags[first:]) and not any(flags[:first])
    assert simulate()[first - 1].phase == "fastpath"


# --- the honest cost ------------------------------------------------------------


def test_the_power_cycle_is_the_longest_stage_and_is_the_boot_paid_again():
    """Unique max cycleCost and the longest stretch of time: the power cycle
    NVIDIA requires after the restriction, which the host has to wait for.
    Its duration is not a new figure: it is the twin's two start-up stages
    over again (NVIDIA publishes none)."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(costs)
    assert costs.count(longest) == 1
    s = trace[costs.index(longest)]
    assert s.label == LONGEST_LABEL == POWER_CYCLE_LABEL
    assert s.phase == "lockdown" and not s.host_powered and s.dpu_up
    boot = [x for x in trace if x.phase == "dpuboot"]
    assert boot[-1].label == BOOT_LABEL
    assert s.elapsed_ms - trace[s.step - 1].elapsed_ms == POWER_CYCLE_MS == sum(
        x.elapsed_ms - trace[x.step - 1].elapsed_ms for x in boot
    ) == 240_000
    # the restart relights the card's own computer and nothing of the host's
    assert {"dpu-bmc", "arm-cores", "dpu-os"} <= set(s.active_regions)
    assert not set(s.active_regions) & HOST_SIDE
    assert s.elapsed_ms - trace[s.step - 1].elapsed_ms == max(
        b.elapsed_ms - a.elapsed_ms for a, b in zip(trace, trace[1:])
    )
    for level in LEVELS:
        text = leveled(s, level).description.lower()
        assert "longest" in text, level


# --- limits and labelling --------------------------------------------------------


def test_the_lockdown_step_says_the_restriction_needs_a_restart_at_every_level():
    """NVIDIA: "For the configuration to take effect, Arm and NIC components
    must undergo a reset. Power cycle is recommended." Since DCI-020 the
    trace draws that restart as the next step; the command step still has to
    say at every register that it is not enough alone."""
    s, cycle = [x for x in simulate() if x.phase == "lockdown"]
    for level in LEVELS:
        text = leveled(s, level).description.lower()
        assert "restart" in text or "reset" in text or "power cycle" in text, level
    assert "power cycle" in s.description and "does not draw" not in s.description
    assert "host-trusted" in s.description
    assert "not drawn" not in " ".join(leveled(s, lv).description for lv in LEVELS)
    # the power-cycle step quotes NVIDIA and labels its own duration
    assert "must undergo a reset. Power cycle is recommended." in cycle.description
    for level in LEVELS:
        text = leveled(cycle, level).description
        assert "power" in text.lower(), level
        assert "longest" in text.lower(), level
    for level in (1, 2, 3, 4):
        text = leveled(cycle, level).description
        assert "NVIDIA" in text and ("twin's" in text or "illustrative" in text), level


def test_the_unrestricted_modes_are_labelled_host_trusted_with_the_twins_reading():
    rows = {r.id: r for r in mode_rows()}
    assert "host-trusted" in rows["dpu"].basis and "host-trusted" in rows["nic"].basis
    assert "twin's" in rows["dpu"].basis and "twin's reading" in rows["nic"].basis
    assert "reset" in rows["zero-trust"].basis


def test_the_limits_step_names_the_mode_and_the_cve_at_every_level():
    s = next(x for x in simulate() if x.phase == "limits")
    assert {"dpu-os", "emulated-devices"} <= set(s.active_regions)
    for level in LEVELS:
        text = leveled(s, level).description
        assert "Zero Trust" in text, level
        assert CVE_VIRTIO_NET in text, level


def test_the_limits_step_cites_the_bulletin_and_the_fixed_versions():
    s = next(x for x in simulate() if x.phase == "limits")
    assert "NVIDIA" in s.description and "July 2026" in s.description
    assert FIXED_VIRTIO_NET_GA in s.description
    for v in FIXED_VIRTIO_NET_LTS:
        assert v in s.description, v
    # ...and does not pretend it breaks this trace, or that the counter
    # would notice a broken card.
    assert "not a break of this trace" in s.description
    assert "would still report 0" in s.description
    assert "SuperNIC" in s.description and "NIC mode" in s.description


def test_the_copy_never_says_the_card_cannot_be_broken():
    from app.catalog import CATALOG
    from app.usecases import USE_CASES

    texts = [leveled(ANATOMY, lv).overview for lv in LEVELS]
    texts += [r.description for r in ANATOMY.regions]
    texts += [leveled(s, lv).description for s in simulate() for lv in LEVELS]
    texts += [o.details for c in CATALOG for o in c.options]
    texts += [p for u in USE_CASES for p in u.narrative]
    for t in texts:
        low = t.lower()
        for word in ("unbreakable", "tamper-proof", "impossible", "guarantee"):
            assert word not in low, (word, t[:60])


def test_nvidias_300_core_claim_is_attributed_and_not_used():
    s = next(x for x in simulate() if x.phase == "fastpath")
    assert "300" in s.description and "NVIDIA's claim" in s.description
    for st in simulate():
        assert 300 not in (st.host_cores, st.host_cores_for_tenant, st.dpu_arm_cores_busy)


def test_bluefield_4_is_described_as_announced():
    s = simulate()[-1]
    for level in (1, 2, 3, 4):
        text = leveled(s, level).description
        assert "BlueField-4" in text and "announced" in text.lower(), level
    assert "No notice of general availability" in s.description
    assert "27 November 2026" in s.description and "datasheet" in s.description


def test_illustrative_figures_are_labelled_in_the_copy():
    trace = simulate()
    for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11):
        assert "illustrative" in trace[i].description, i


def test_the_sibling_twins_are_named():
    text = " ".join(s.description for s in simulate())
    text += " ".join(r.description for r in ANATOMY.regions)
    for twin in ("DellSafeID", "DellFortZero", "DellPowerEdgeXE9680",
                 "DellPowerSwitchSN6000", "DellIDRAC"):
        assert twin in text, twin
