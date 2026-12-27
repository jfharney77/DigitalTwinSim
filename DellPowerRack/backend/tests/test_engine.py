"""Full-trace invariants for the PowerRack delivery engine: assert over the
whole simulate() trace, no HTTP layer."""

from __future__ import annotations

from app.anatomy import ANATOMY, CONNECTIONS, INTERNAL, RACKS, SITE, SWITCH_TBPS, SWITCHES_PER_RACK
from app.engine import LOCATION, PHASES, SCHEDULE, connection_ledger, simulate, switching_tbps
from app.models import SITE_KINDS, DeliveryState
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "order", "integrate", "burnin", "ship", "position",
    "power", "coolant", "uplinks", "verify", "online",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
BY_ID = {r.id: r for r in ANATOMY.regions}
CONN = {c.id: c for c in CONNECTIONS}


def _first(trace: list[DeliveryState], phase: str) -> int:
    return next(i for i, s in enumerate(trace) if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert PHASES == PHASE_ORDER
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_no_in_rack_connection_is_ever_made_on_site():
    """The one idea: the hero counter is zero on every step."""
    for s in simulate():
        assert s.in_rack_connections_made_on_site == 0, f"step {s.step} ({s.phase})"


def test_the_hero_counter_is_counted_not_asserted():
    """The zero comes from the schedule. Recount it independently from each
    state's own list of made connections, then show the ledger is not a
    constant: move the in-rack work to a site phase (assembling on site)
    and the same function reports all 70."""
    seen: set[str] = set()
    for s in simulate():
        new = [cid for cid in s.made_connections if cid not in seen]
        seen.update(new)
        if s.location == "site":
            assert all(CONN[cid].scope == "site" for cid in new), f"step {s.step}"
    on_site_build = dict(SCHEDULE)
    on_site_build["position"] = SCHEDULE["integrate"]
    on_site_build["integrate"] = []
    _, at_factory, on_site, in_rack = connection_ledger(on_site_build, "online")
    assert in_rack == len(INTERNAL) == 70
    assert at_factory == 0 and on_site == len(CONNECTIONS)


def test_the_ledger_closes_on_every_step():
    """made = at factory + on site, the made list has no duplicates, and at
    the end every connection in the drawing has been made exactly once."""
    trace = simulate()
    for s in trace:
        assert len(s.made_connections) == len(set(s.made_connections))
        assert len(s.made_connections) == s.connections_made_at_factory + s.connections_made_on_site
        assert s.site_connections_remaining == len(SITE) - s.connections_made_on_site
    assert set(trace[-1].made_connections) == set(CONN)
    assert trace[-1].connections_made_at_factory == len(INTERNAL) == 70
    assert trace[-1].connections_made_on_site == len(SITE) == 8
    assert trace[-1].site_connections_remaining == 0


def test_every_connection_is_scheduled_exactly_once():
    scheduled = [c.id for phase in PHASES for c in SCHEDULE[phase]]
    assert sorted(scheduled) == sorted(CONN)


def test_every_internal_connection_is_made_at_the_factory():
    """All 70 are made in the integrate phase, which is a factory phase,
    and they exist before the end-to-end test that exercises them."""
    assert LOCATION["integrate"] == "factory"
    assert {c.id for c in SCHEDULE["integrate"]} == {c.id for c in INTERNAL}
    trace = simulate()
    assert _first(trace, "integrate") < _first(trace, "burnin")
    assert trace[_first(trace, "burnin")].connections_made_at_factory == len(INTERNAL)


def test_the_sites_work_is_only_dock_landings():
    """What the site makes: three power, two coolant, three data, each from
    a site service to a dock, each in its own phase."""
    for phase, medium, count in (("power", "power", 3), ("coolant", "coolant", 2), ("uplinks", "data", 3)):
        made = SCHEDULE[phase]
        assert len(made) == count, phase
        for c in made:
            assert c.medium == medium and c.scope == "site"
            assert BY_ID[c.source].kind in SITE_KINDS and BY_ID[c.target].kind == "dock"
        assert LOCATION[phase] == "site"
    for phase in PHASES:
        if phase not in ("integrate", "power", "coolant", "uplinks"):
            assert SCHEDULE[phase] == [], phase


def test_counters_never_run_backwards():
    trace = simulate()
    for name in ("connections_made_at_factory", "connections_made_on_site",
                 "racks_validated", "racks_online", "site_hours", "switching_tbps"):
        values = [getattr(s, name) for s in trace]
        assert values == sorted(values), name


def test_the_factory_test_is_the_longest_stage():
    """The end-to-end test at the factory is the unique longest stage: the
    cost of integration did not vanish, it sits here."""
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    assert trace[_first(trace, "burnin")].cycle_cost == max_cost
    assert sum(1 for s in trace if s.cycle_cost == max_cost) == 1


def test_the_factory_stages_outlast_the_whole_site_visit():
    """The honest comparison: integration and test take longer than
    everything the site does, in ticks and in illustrative hours."""
    trace = simulate()
    factory = sum(s.cycle_cost for s in trace if s.phase in ("integrate", "burnin"))
    site = max(s.cycle_cost for s in trace if s.location == "site")
    assert factory > site
    factory_hours = trace[_first(trace, "burnin")].elapsed_hours
    assert factory_hours > 10 * trace[-1].site_hours


def test_racks_are_validated_before_they_ship():
    trace = simulate()
    burnin, ship = _first(trace, "burnin"), _first(trace, "ship")
    assert burnin < ship
    for i, s in enumerate(trace):
        assert s.racks_validated == (len(RACKS) if i >= burnin else 0), f"step {s.step}"
        assert s.racks_validated in (0, 3)


def test_location_follows_the_phase():
    trace = simulate()
    for s in trace:
        assert s.location == LOCATION[s.phase]
    order = ["factory", "transit", "site"]
    seq = [order.index(s.location) for s in trace]
    assert seq == sorted(seq) and set(seq) == {0, 1, 2}
    assert trace[_first(trace, "ship")].active_regions == []


def test_the_site_clock_starts_at_delivery_and_ends_at_dells_claim():
    """site_hours is zero until the racks are on site, strictly rises there,
    tracks the main clock, and ends at six and a half hours, Dell's claim."""
    trace = simulate()
    delivered = trace[_first(trace, "ship")].elapsed_hours
    prev = 0.0
    for s in trace:
        if s.location != "site":
            assert s.site_hours == 0
        else:
            assert s.site_hours > prev
            assert abs(s.elapsed_hours - delivered - s.site_hours) < 1e-9
            prev = s.site_hours
    assert trace[-1].site_hours == 6.5


def test_coolant_is_connected_before_any_rack_runs():
    """Liquid before silicon, kept from the XE9712 and XE8812 twins: racks
    come online only after the coolant landings, and only after the recheck."""
    trace = simulate()
    coolant, verify, online = (_first(trace, p) for p in ("coolant", "verify", "online"))
    assert coolant < verify < online
    for i, s in enumerate(trace):
        assert s.racks_online == (len(RACKS) if i >= online else 0), f"step {s.step}"
        if s.racks_online:
            assert s.site_connections_remaining == 0
            assert s.racks_validated == len(RACKS)


def test_power_lands_before_the_rack_controllers_wake():
    """No rack controller is lit on site before the power landings exist."""
    trace = simulate()
    ircs = {r.id for r in ANATOMY.regions if r.kind == "management"}
    power = trace[_first(trace, "power")]
    assert ircs <= set(power.active_regions)
    assert {c.id for c in SCHEDULE["power"]} <= set(power.made_connections)


def test_each_landing_step_lights_its_service_and_its_docks():
    trace = simulate()
    for phase, service in (("power", "site-power"), ("coolant", "facility-water"), ("uplinks", "site-network")):
        s = trace[_first(trace, phase)]
        assert service in s.active_regions
        assert {c.target for c in SCHEDULE[phase]} <= set(s.active_regions), phase


def test_switching_capacity_is_the_eight_switches_once_online():
    """Zero until the racks are online, then eight switches' worth: more
    than Dell's 800 Tb/s, by the twin's per-switch figure."""
    trace = simulate()
    for s in trace:
        assert s.switching_tbps == switching_tbps(s.racks_online)
        assert (s.switching_tbps > 0) == (s.racks_online > 0)
    assert trace[-1].switching_tbps == round(SWITCHES_PER_RACK * SWITCH_TBPS, 1) == 819.2
    assert trace[-1].switching_tbps > 800


def test_the_signature_step_is_online():
    trace = simulate()
    last = trace[-1]
    assert last.phase == "online"
    assert last.label == "Online: workloads running, nothing cabled inside a rack on site"
    assert last.in_rack_connections_made_on_site == 0 and last.connections_made_on_site == 8


def test_camel_case_wire_format():
    data = simulate()[-1].model_dump(by_alias=True)
    for key in ("inRackConnectionsMadeOnSite", "connectionsMadeAtFactory", "switchingTbps",
                "siteHours", "elapsedHours", "madeConnections", "racksOnline", "cycleCost"):
        assert key in data, key
