"""The encrypted-drive scenarios (TI-009): reaching the laptop is half the
repair, because removing an update from WinRE asks for the recovery key."""

from __future__ import annotations

import json
import re

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.encrypted_steps import ESCROWED, NO_KEY, check_script
from app.engine import simulate
from app.fleet import FleetShares, build_fleet, plan
from app.main import app as api
from app.models import FleetRequest
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

client = TestClient(api)

PHASES = {
    ESCROWED: ["working", "failure", "off", "connect", "poweron", "consent",
               "unlock", "repair", "reboot", "handback"],
    NO_KEY: ["working", "failure", "off", "connect", "poweron", "consent",
             "unlock", "handback"],
}


@pytest.mark.parametrize("scenario", [ESCROWED, NO_KEY])
def test_trace_invariants(scenario):
    trace = simulate(scenario=scenario)
    assert_trace_invariants(trace, TraceProfile(phases=PHASES[scenario], anatomy=ANATOMY))
    assert_deterministic(lambda: simulate(scenario=scenario))
    assert [s.phase for s in trace if s.phase == "unlock"] == ["unlock"]


def test_the_plain_repair_says_nothing_about_the_drive():
    body = client.get("/api/repair").json()
    for s in body["trace"]:
        assert "driveLocked" not in s and "recoveryKeySource" not in s
    assert "unlock" not in [s["phase"] for s in body["trace"]]


def test_escrowed_key_unlocks_and_the_repair_goes_on():
    trace = simulate(scenario=ESCROWED)
    unlock = next(s for s in trace if s.phase == "unlock")
    assert unlock.kvm_session_open and unlock.os_hops_on_path == 0
    assert not unlock.drive_locked and unlock.recovery_key_source == "directory"
    assert trace[unlock.step - 1].drive_locked
    assert trace[unlock.step + 1].phase == "repair"
    assert all(s.devices_shipped == 0 for s in trace)
    assert trace[-1].elapsed_minutes == simulate()[-1].elapsed_minutes + 3


def test_no_update_is_removed_from_a_locked_drive():
    for scenario in (ESCROWED, NO_KEY):
        for s in simulate(scenario=scenario):
            assert not (s.phase == "repair" and s.drive_locked)
    with pytest.raises(ValueError, match="locked"):
        check_script([dict(phase="repair", removes_update=True, locked=True)])


def test_no_key_ships_a_laptop_that_is_still_reachable():
    trace = simulate(scenario=NO_KEY)
    last = trace[-1]
    assert last.devices_shipped == 1 and last.out_of_band_reachable
    assert last.drive_locked and last.recovery_key_source == "none"
    assert all(s.drive_locked for s in trace[2:])
    # It is the key, not the channel, that fails: the first shipped step is
    # the prompt, and IT is connected on it.
    first = next(s for s in trace if s.devices_shipped)
    assert first.phase == "unlock" and first.channel == "out-of-band"
    assert "repair" not in [s.phase for s in trace]


def test_no_real_key_is_shown_at_any_level():
    for scenario in (ESCROWED, NO_KEY):
        for level in (1, 2, 3, 4, 5):
            text = json.dumps(client.get(f"/api/repair?scenario={scenario}&level={level}").json())
            assert not re.search(r"\d{6}-\d{6}", text)


def test_the_endpoints():
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [ESCROWED, NO_KEY]
    for s in listed:
        for level in (1, 3, 5):
            r = client.get(f"/api/repair?scenario={s['id']}&level={level}")
            assert r.status_code == 200 and r.json()["introTitle"]
    assert client.get("/api/repair?scenario=nope").status_code == 404
    assert client.get(
        f"/api/repair?scenario={NO_KEY}&model=pb14250&config=pb14250_so_27"
    ).status_code == 404


def test_every_level_reads_differently_at_the_new_steps():
    for scenario in (ESCROWED, NO_KEY):
        texts = []
        for level in (1, 3, 5):
            trace = client.get(f"/api/repair?scenario={scenario}&level={level}").json()["trace"]
            texts.append(next(s for s in trace if s["phase"] == "unlock")["description"])
        assert len(set(texts)) == 3 and len(texts[0]) > len(texts[2])


# -- the fleet ---------------------------------------------------------------

def test_full_escrow_is_the_plan_that_did_not_ask():
    rows = build_fleet(FleetRequest()).rows
    assert FleetRequest().key_escrowed == 1.0
    assert [(r.rescued, r.shipped, r.reachable_no_key) for r in rows] == [
        (918, 1082, 0), (1454, 546, 0),
    ]


def test_nine_in_ten_keys_rescue_nine_in_ten():
    rows = build_fleet(FleetRequest(key_escrowed=0.9)).rows
    assert [r.rescued for r in rows] == [826, 1309]  # 90% of 918 and of 1453.5
    assert [r.reachable_no_key for r in rows] == [92, 145]
    assert [r.reachable for r in rows] == [918, 1454]
    assert all(r.rescued + r.shipped == 2000 for r in rows)


def test_the_deadline_cap_applies_after_the_keys():
    p = plan(2000, FleetShares(0.90, 0.85, 0.0, 0.60), 20, deadline_h=16, key_escrowed=0.9)
    assert (p.rescued, p.reachable_no_key) == (500, 92)
    assert plan(2000, FleetShares(0.90, 0.85, 0.0, 0.60), 20, key_escrowed=0.0).rescued == 0


def test_the_takeaway_counts_the_keyless():
    body = client.post("/api/fleet", json={"keyEscrowed": 0.9}).json()
    assert "92 laptops IT can reach still ship" in body["takeaway"]
    assert "lack of it" not in client.get("/api/fleet").json()["takeaway"]
    assert client.post("/api/fleet", json={"keyEscrowed": 1.2}).status_code == 422
