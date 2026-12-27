"""Full-trace invariants for the Secure Connect Gateway engine: assert over
the whole simulate() trace, no HTTP layer. The test names state the claims."""

from __future__ import annotations

import copy

from app.anatomy import ANATOMY
from app.engine import (
    FLOWS,
    STANDING_FLOWS,
    ZONE_OF,
    _steps,
    connection_ledger,
    direction,
    run,
    simulate,
)
from app.models import Flow
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "watch", "alert", "forward", "case", "dispatch",
    "request", "policy", "tunnel", "session", "closed",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
CUSTOMER = ("site", "gateway")
SESSION_FLOWS = {"session-out", "engineer-to-gas", "relay-to-device"}


def _first(phase: str) -> int:
    return next(s.step for s in simulate() if s.phase == phase)


def _by_label(fragment: str):
    (s,) = [s for s in simulate() if fragment in s.label]
    return s


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_dell_never_opens_a_connection_in():
    """The one idea: inboundConnectionsFromDell is zero on every step, and
    so is the cumulative count of inbound firewall ports."""
    for s in simulate():
        assert s.inbound_connections_from_dell == 0, f"step {s.step} ({s.phase})"
        assert s.inbound_firewall_ports_opened == 0, f"step {s.step} ({s.phase})"


def test_things_demonstrably_cross_the_firewall():
    """Zero inbound proves nothing unless the firewall is in use. It is: an
    outbound connection is open on every step, megabytes leave, and at the
    session two are open at once."""
    trace = simulate()
    for s in trace:
        assert s.outbound_connections_open >= 1, s.step
    assert trace[-1].telemetry_sent_mb > 10
    assert trace[-1].alerts_forwarded == 1
    assert _by_label("Session —").outbound_connections_open == 2


def test_the_ledger_is_recomputed_from_the_map():
    """Each step's counts are recomputed here from the anatomy's own flows
    and zones, without the engine's helper."""
    zone = {r.id: r.zone for r in ANATOMY.regions}
    flows = {f.id: f for f in ANATOMY.flows}
    for s in simulate():
        outbound = inbound = 0
        for fid in s.active_flows:
            f = flows[fid]
            if zone[f.source] in CUSTOMER and zone[f.target] == "dell":
                outbound += 1
            if zone[f.source] == "dell" and zone[f.target] in CUSTOMER:
                inbound += 1
        assert s.outbound_connections_open == outbound, s.step
        assert s.inbound_connections_from_dell == inbound, s.step


def test_a_flow_drawn_the_other_way_would_move_the_counter():
    """The zero is not a copy. Reverse the session tunnel, so the relay
    dials the gateway, and the ledger counts it as inbound."""
    reversed_tunnel = Flow(id="session-out", source="gas", target="gw-remote",
                           port=443, protocol="WebSocket", label="reversed")
    assert direction(reversed_tunnel) == "inbound"
    assert len(connection_ledger([reversed_tunnel])["inbound"]) == 1
    doctored = dict(FLOWS, **{"session-out": reversed_tunnel})
    trace = run(_steps(), flows=doctored)
    live = [s for s in trace if "session-out" in s.active_flows]
    assert live and all(s.inbound_connections_from_dell == 1 for s in live)
    assert trace[-1].inbound_firewall_ports_opened == 1


def test_flow_directions_follow_from_zones():
    assert direction(FLOWS["telemetry-out"]) == "outbound"
    assert direction(FLOWS["mqtt-out"]) == "outbound"
    assert direction(FLOWS["session-out"]) == "outbound"
    assert direction(FLOWS["alert-in"]) == "internal"
    assert direction(FLOWS["engineer-to-gas"]) == "internal"
    assert set(ZONE_OF.values()) == {"site", "gateway", "boundary", "dell"}


def test_every_active_flow_is_on_the_map():
    for s in simulate():
        assert len(s.active_flows) == len(set(s.active_flows)), s.step
        for fid in s.active_flows:
            assert fid in FLOWS, (s.step, fid)


def test_the_subscription_is_held_on_every_step():
    """The gateway's MQTT connection is what lets Dell leave a message, so
    it is open throughout, and it was opened by the gateway."""
    assert STANDING_FLOWS == ["mqtt-out"]
    assert FLOWS["mqtt-out"].port == 8443
    for s in simulate():
        assert "mqtt-out" in s.active_flows, s.step


def test_the_gateway_uses_two_outbound_ports_and_no_others():
    trace = simulate()
    assert trace[-1].outbound_ports_used == [443, 8443]
    for a, b in zip(trace, trace[1:]):
        assert set(a.outbound_ports_used) <= set(b.outbound_ports_used)


def test_no_session_opens_without_the_customers_approval():
    """The second counter: zero on every step, and approvals never lag
    openings."""
    for s in simulate():
        assert s.sessions_without_policy_approval == 0, s.step
        assert s.sessions_opened <= s.sessions_approved <= s.sessions_requested, s.step


def test_a_session_opened_before_approval_would_be_counted():
    """Not a constant either. Move the approval after the open and the
    counter reads one."""
    steps = copy.deepcopy(_steps())
    for s in steps:
        s["events"] = [e for e in s["events"] if e != "approve"]
    trace = run(steps)
    assert trace[-1].sessions_opened == 1
    assert trace[-1].sessions_without_policy_approval == 1


def test_request_then_approval_then_tunnel_then_session():
    trace = simulate()
    order = [s.session_status for s in trace]
    seen = [x for i, x in enumerate(order) if i == 0 or order[i - 1] != x]
    assert seen == ["none", "requested", "approved", "open", "ended"]
    assert _first("request") < _first("policy") < _first("tunnel") < _first("session")
    approved = next(s.step for s in trace if s.sessions_approved == 1)
    opened = next(s.step for s in trace if s.sessions_opened == 1)
    assert approved < opened


def test_the_tunnel_exists_only_between_approval_and_close():
    """No session flow is active before the approval or after the end."""
    for s in simulate():
        if SESSION_FLOWS & set(s.active_flows):
            assert s.session_status == "open", s.step
            assert s.sessions_approved == 1
            assert s.phase in ("tunnel", "session")
        if s.session_status != "open":
            assert not SESSION_FLOWS & set(s.active_flows), s.step


def test_the_request_arrives_without_any_new_connection_from_dell():
    """At the request step the only firewall crossing is the subscription
    the gateway already held."""
    s = simulate()[_first("request")]
    crossing = [f for f in s.active_flows
                if (ZONE_OF[FLOWS[f].source] in CUSTOMER) != (ZONE_OF[FLOWS[f].target] in CUSTOMER)]
    assert crossing == ["mqtt-out"]
    assert s.sessions_requested == 1 and s.sessions_opened == 0
    assert "broker" in s.active_regions and "gw-comms" in s.active_regions


def test_the_engineer_reaches_a_device_only_through_the_gateways_proxy():
    for s in simulate():
        if "relay-to-device" in s.active_flows:
            assert s.phase == "session"
            assert {"gw-remote", "gas", "engineer"} <= set(s.active_regions)
    assert FLOWS["relay-to-device"].source == "gw-remote"


def test_the_alert_stays_inside_the_site():
    s = simulate()[_first("alert")]
    assert set(s.active_regions) <= {r.id for r in ANATOMY.regions if r.zone in CUSTOMER}
    assert s.alerts_forwarded == 0
    assert simulate()[_first("forward")].alerts_forwarded == 1


def test_case_before_dispatch_and_both_before_any_session():
    trace = simulate()
    case = next(s.step for s in trace if s.case_status == "open")
    part = next(s.step for s in trace if s.part_status == "dispatched")
    assert _first("forward") < case < part < _first("request")
    assert trace[-1].case_status == "closed" and trace[-1].part_status == "installed"


def test_everything_that_crosses_or_decides_is_audited():
    """Audit records never fall, and every session event and every upload
    adds at least one."""
    trace = simulate()
    for raw, a, b in zip(_steps()[1:], trace, trace[1:]):
        assert b.audit_records >= a.audit_records
        if raw["events"] or raw["alerts"] or raw["sent_mb"] > 1:
            assert b.audit_records > a.audit_records, b.step
    assert trace[-1].audit_records >= 7


def test_waiting_for_a_person_is_the_longest_stage():
    """The honest cost. The approval step has the unique largest cycleCost
    and is the only step that adds to the wait."""
    trace = simulate()
    costs = [s.cycle_cost for s in trace]
    longest = max(range(len(costs)), key=costs.__getitem__)
    assert costs.count(max(costs)) == 1
    assert trace[longest].label.startswith("Approval")
    assert trace[longest].phase == "policy"
    waits = [b.approval_wait_minutes - a.approval_wait_minutes
             for a, b in zip(trace, trace[1:])]
    assert [i + 1 for i, w in enumerate(waits) if w > 0] == [longest]
    assert trace[-1].approval_wait_minutes == 18


def test_the_wait_is_inside_the_elapsed_clock():
    trace = simulate()
    i = next(s.step for s in trace if s.approval_wait_minutes > 0)
    assert trace[i].elapsed_minutes - trace[i - 1].elapsed_minutes == 18


def test_the_estate_returns_to_its_resting_connections():
    """After the close the only firewall crossing is the subscription."""
    last = simulate()[-1]
    assert last.outbound_connections_open == 1
    assert last.session_status == "ended"


def test_camel_case_wire_format():
    data = simulate()[0].model_dump(by_alias=True)
    for key in ("activeRegions", "activeFlows", "inboundConnectionsFromDell",
                "inboundFirewallPortsOpened", "outboundConnectionsOpen",
                "outboundPortsUsed", "sessionsRequested", "sessionsApproved",
                "sessionsOpened", "sessionsWithoutPolicyApproval",
                "sessionStatus", "caseStatus", "partStatus", "alertsForwarded",
                "telemetrySentMb", "auditRecords", "approvalWaitMinutes",
                "elapsedMinutes", "cycleCost"):
        assert key in data, key
