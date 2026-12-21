"""DCI-321: each device's rung, address and directory, phase by phase."""

from __future__ import annotations

from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import logins as lg
from app.engine import DEVICES, HOSTS, PROBE, TARGETS, simulate, visible_targets
from app.main import app


def by_device(phase):
    return {d.device: d for d in lg.rungs_for(phase)}


def test_the_module_is_pure():
    assert_engine_is_pure(lg)


def test_the_phase_list_is_the_traces():
    assert [s.phase for s in simulate()] == lg.PHASES


def test_every_host_climbs_one_rung_at_a_time():
    for h in HOSTS:
        assert [by_device(p)[h].rung for p in lg.PHASES] == [0, 0, 0, 1, 2, 3, 4, 4, 4, 4, 4, 4]
    for t in TARGETS:
        assert [by_device(p)[t].rung for p in lg.PHASES] == [0, 0, 0, 1, 2, 3, 3, 3, 3, 3, 3, 3]


def test_the_rungs_add_up_to_the_traces_counters():
    for state in simulate():
        devices = lg.rungs_for(state.phase)
        assert sum(d.rung >= 1 for d in devices) == state.devices_logged_in
        assert sum(d.rung >= 2 for d in devices) == state.names_registered
        hosts = [d for d in devices if d.kind == "host"]
        targets = [d for d in devices if d.kind == "storage"]
        assert sum(d.sessions for d in hosts) == state.port_logins
        assert sum(d.sessions for d in targets) == state.port_logins
        # The refused target on the ladder is the trace's refused path.
        refused = [[d.device, t] for d in devices for t in d.refused]
        if state.blocked_path:
            assert refused == [state.blocked_path]


def test_a_directory_is_what_the_name_server_returns():
    for phase in lg.PHASES:
        zoned_yet = lg.PHASES.index(phase) >= lg.PHASES.index("zoning")
        for h in HOSTS:
            assert by_device(phase)[h].sees == (visible_targets(h) if zoned_yet else [])
    at = by_device("zoning")
    assert at["host-h1"].sees == ["stor-s1"]
    assert at["host-h2"].sees == ["stor-s2"]
    assert at["host-h3"].sees == ["stor-s2"]
    # The PowerMax port is on no card but h1's.
    assert [h for h in HOSTS if "stor-s1" in at[h].sees] == ["host-h1"]


def test_the_probe_is_refused_from_the_probe_on_and_only_for_its_sender():
    start = lg.PHASES.index("probe")
    for i, phase in enumerate(lg.PHASES):
        for d in lg.rungs_for(phase):
            want = [PROBE[1]] if i >= start and d.device == PROBE[0] else []
            assert d.refused == want
    # What it aimed at is not in its directory.
    probe = by_device("probe")[PROBE[0]]
    assert not set(probe.refused) & set(probe.sees)
    assert simulate()[start].frames_outside_zone == 0


def test_targets_count_the_hosts_logged_in_to_them():
    assert [by_device("zoning")[t].sessions for t in TARGETS] == [0, 0]
    assert [by_device("plogi")[t].sessions for t in TARGETS] == [1, 2]


def test_addresses_appear_at_flogi_and_never_before_and_are_unique():
    for phase in ("off", "boot", "link"):
        assert all(d.fcid is None for d in lg.rungs_for(phase))
    for phase in lg.PHASES[3:]:
        fcids = [d.fcid for d in lg.rungs_for(phase)]
        assert None not in fcids and len(set(fcids)) == len(DEVICES)
    assert [lg.fcid(d) for d in DEVICES] == [
        "01 00 00", "01 01 00", "01 02 00", "01 30 00", "01 31 00",
    ]


def test_route():
    client = TestClient(app)
    body = client.get("/api/rungs").json()
    assert body["rungNames"] == ["address", "registered", "zoned", "session"]
    assert [p["phase"] for p in body["phases"]] == lg.PHASES
    h3 = next(d for d in body["phases"][8]["devices"] if d["device"] == "host-h3")
    assert h3 == {
        "device": "host-h3", "kind": "host", "rung": 4, "fcid": "01 02 00",
        "sees": ["stor-s2"], "refused": ["stor-s1"], "sessions": 1,
    }
    assert "illustration" in body["addressNote"]
    notes = [client.get(f"/api/rungs?level={n}").json()["addressNote"] for n in range(1, 6)]
    assert len(set(notes)) == 5 and len(notes[0]) > len(notes[4])


def test_the_fabric_answer_carries_no_rungs():
    assert "deviceRungs" not in TestClient(app).get("/api/fabric").json()["trace"][0]
