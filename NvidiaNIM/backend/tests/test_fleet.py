"""The fleet cold start (DCI-264): the table, the crossovers and the limits."""

from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

import app.engine as engine
import app.fleet as fleet_module
from app.fleet import FleetInputs, crossover, direct, fleet, shared_cache
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(api)

# hosts: ready direct, ready cached at 1 Gb/s; the same at 25 Gb/s.
# 24 s is 240 Gb over the 10 Gb/s uplink; 39 s is 4 fixed + 35 load.
TABLE = {
    1: (279, 303, 63, 72.6),
    4: (279, 303, 135, 87),
    8: (279, 303, 231, 111),
    16: (423, 303, 423, 159),
    32: (807, 303, 807, 255),
    64: (1575, 447, 1575, 447),
}


@pytest.mark.parametrize("hosts", TABLE)
def test_the_table(hosts):
    slow, fast = FleetInputs(hosts), FleetInputs(hosts, host_link_gbps=25)
    got = (direct(slow), shared_cache(slow), direct(fast), shared_cache(fast))
    assert tuple(p.ready_s for p in got) == pytest.approx(TABLE[hosts])
    assert [p.registry_gb for p in got] == [30 * hosts, 30, 30 * hosts, 30]


def test_the_uplink_starts_to_bind_after_ten_hosts():
    assert {direct(FleetInputs(n)).download_s for n in range(1, 11)} == {240}
    assert direct(FleetInputs(11)).download_s == 264
    assert direct(FleetInputs(16)).download_s == 384
    assert {shared_cache(FleetInputs(n)).download_s for n in range(1, 41)} == {264}
    assert shared_cache(FleetInputs(41)).download_s > 264


def test_the_crossovers_and_the_tie_below_the_first():
    assert crossover(FleetInputs()) == 12
    assert direct(FleetInputs(11)).ready_s == shared_cache(FleetInputs(11)).ready_s
    assert crossover(FleetInputs(host_link_gbps=25)) == 2


def test_a_cache_no_faster_than_the_uplink_never_wins():
    assert crossover(FleetInputs(cache_gbps=10)) is None


def test_a_registry_cap_per_client_delays_the_crossover():
    """The cap slows the one fill too, so it does not help the cache."""
    assert crossover(FleetInputs(registry_client_gbps=0.5)) == 31


def test_one_host_is_the_traces_own_first_start():
    ready = next(s for s in engine.simulate() if s.phase == "ready")
    one = direct(FleetInputs(1))
    assert one.ready_s == ready.seconds_to_ready == 279
    assert one.download_s == engine.download_seconds(30)


def test_the_load_time_is_the_engines(monkeypatch):
    before = direct(FleetInputs()).ready_s
    monkeypatch.setattr(engine, "BACKEND_INIT_SECONDS", 50.0)
    assert direct(FleetInputs()).ready_s == before + 30


def test_more_hosts_never_finish_sooner():
    rows = fleet(FleetInputs()).sweep
    assert [r.hosts for r in rows] == list(range(1, 65))
    for a, b in zip(rows, rows[1:]):
        assert a.direct.ready_s <= b.direct.ready_s
        assert a.shared_cache.ready_s <= b.shared_cache.ready_s


def test_bad_inputs_are_refused():
    for change in ({"hosts": 0}, {"uplink_gbps": 0}, {"registry_client_gbps": 0}):
        with pytest.raises(ValueError):
            replace(FleetInputs(), **change)
    assert CLIENT.get("/api/fleet?hosts=0").status_code == 422
    assert CLIENT.get("/api/fleet?uplinkGbps=0").status_code == 422


def test_the_endpoint():
    got = CLIENT.get("/api/fleet").json()
    assert got["selected"]["hosts"] == 16 and got["crossoverHosts"] == 12
    assert got["selected"]["direct"] == {
        "downloadS": 384, "readyS": 423, "registryGb": 480,
    }
    fast = CLIENT.get("/api/fleet?hosts=2&hostLinkGbps=25&level=1").json()
    assert fast["crossoverHosts"] == 2 and fast["selected"]["hosts"] == 2
    assert fast["explanation"] != got["explanation"]


def test_purity():
    assert_engine_is_pure(fleet_module)
