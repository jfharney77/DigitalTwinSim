"""The two board replacements (app/scenarios.py) and the route that serves them."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

from app import scenarios
from app.anatomy import ANATOMY
from app.engine import simulate, unverified_host_watts
from app.main import app as api
from app.scenarios import HPM_REPLACED, SCM_REPLACED, SIMULATE

COMMON = ["fault", "standby-only", "pull", "fit", "scm", "verify", "inventory"]
PHASES = {HPM_REPLACED: [*COMMON, "os"], SCM_REPLACED: [*COMMON, "restore", "os"]}
client = TestClient(api)


@pytest.mark.parametrize("sid", list(SIMULATE))
def test_trace_invariants(sid):
    assert_trace_invariants(SIMULATE[sid](), TraceProfile(phases=PHASES[sid], anatomy=ANATOMY))
    assert_deterministic(SIMULATE[sid])


def test_scenarios_are_pure():
    assert_engine_is_pure(scenarios)


@pytest.mark.parametrize("sid", list(SIMULATE))
def test_no_unverified_host_watt_and_the_ledger_closes(sid):
    for s in SIMULATE[sid]():
        assert s.unverified_host_watts == unverified_host_watts(s.host_watts, s.firmware_verified)
        assert s.unverified_host_watts == 0, s.step
        assert s.power_watts == s.scm_watts + s.host_watts + s.peripheral_watts
        if not s.ac_present:
            assert s.power_watts == 0 and not s.active_regions, s.step


def test_hpm_repair_keeps_the_management_card_lit_and_the_firmware_with_it():
    trace = SIMULATE[HPM_REPLACED]()
    for s in trace:
        if s.ac_present:
            assert "dc-scm" in s.active_regions, s.step
            assert s.scm_watts > 0, s.step
        stays = {c.item: c.stays_with for c in s.carried}
        assert stays["BIOS image"] == "server"
        assert stays["Management firmware (iDRAC10)"] == "server"


def test_the_card_is_never_powered_while_its_board_is_out():
    """The DC-SCM draws through the HPM, so iDRAC10 cannot log with it out."""
    for s in SIMULATE[HPM_REPLACED]():
        if "hpm-stem" in s.removed_regions:
            assert s.scm_watts == 0 and not s.ac_present


def test_new_board_is_verified_before_it_draws():
    for sid in SIMULATE:
        trace = SIMULATE[sid]()
        fit = next(i for i, s in enumerate(trace) if s.phase == "fit")
        verified = next(i for i in range(fit, len(trace)) if trace[i].phase == "verify")
        for s in trace[: verified + 1]:
            assert s.host_watts == 0, (sid, s.step)
        assert not any(s.firmware_verified for s in trace[fit:verified])


def test_the_two_repairs_move_different_parts():
    removed = {
        sid: set().union(*(s.removed_regions for s in SIMULATE[sid]()))
        for sid in SIMULATE
    }
    assert "hpm-stem" in removed[HPM_REPLACED]
    assert "dc-scm" in removed[SCM_REPLACED]
    assert "hpm-stem" not in removed[SCM_REPLACED]


@pytest.mark.parametrize("sid", list(SIMULATE))
def test_every_sourced_row_names_its_url_and_unknown_rows_name_none(sid):
    for c in SIMULATE[sid]()[0].carried:
        if c.basis == "sourced":
            assert c.source in scenarios.SOURCE_NAMES, c.item
            assert c.stays_with != "unknown", c.item
        else:
            assert c.source is None and c.stays_with == "unknown", c.item


@pytest.mark.parametrize("sid", list(SIMULATE))
def test_route_serves_each_repair(sid):
    for level in (1, 3, 5):
        body = client.get(f"/api/poweron?scenario={sid}&level={level}").json()
        assert body["scenario"] == sid
        assert len(body["trace"]) == len(SIMULATE[sid]())
        assert body["trace"][0]["carried"][0]["staysWith"]
        assert_viz(body, tolerance=0)


def test_default_route_is_unchanged_and_unknown_ids_404():
    plain = client.get("/api/poweron").json()
    assert plain == client.get("/api/poweron?scenario=power-on").json()
    assert "carried" not in plain["trace"][0] and "scenario" not in plain
    assert len(plain["trace"]) == len(simulate())
    assert client.get("/api/poweron?scenario=nope").status_code == 404
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == ["power-on", HPM_REPLACED, SCM_REPLACED]
