"""DCI-306: what each slot holds, each sled's own addresses, and the fixture
the frontend's address-card tests read.

Rewrite the fixture with ``WRITE_FIXTURES=1 pytest DellPowerEdgeMX7000``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import addresses as addresses_module
from app import engine, swap
from app.addresses import factory, profile_on_sled, reserved, roles, tags_in
from app.anatomy import ANATOMY
from app.engine import (
    ORIGINAL_TAGS,
    REPLACED_SLOT,
    REPLACEMENT_TAG,
    SLOTS,
    TEST_BY_SWAPPING,
    factory_identities,
    pool_identities,
    presented_identities,
    simulate,
)
from app.main import app
from app.swap import BASELINE, SCENARIOS

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "addresses.json"
TRACES = {BASELINE: simulate(), TEST_BY_SWAPPING: simulate(TEST_BY_SWAPPING)}


def test_the_module_is_pure():
    assert_engine_is_pure(addresses_module)


def test_reserved_is_the_pool_and_every_presented_list_equals_it():
    assert reserved() == [pool_identities(s) for s in SLOTS]
    assert roles() == ["vmac", "vmac", "vwwpn", "vwwpn"]
    for trace in TRACES.values():
        for state in trace:
            for s in SLOTS:
                shown = state.slot_identities[s - 1]
                assert shown in ([], reserved()[s - 1]), (state.step, s)


def test_the_addresses_the_spec_quotes():
    assert reserved()[2] == [
        "02:4d:58:00:03:01", "02:4d:58:00:03:02",
        "20:00:02:4d:58:00:03:01", "20:00:02:4d:58:00:03:02",
    ]
    assert factory_identities(REPLACEMENT_TAG) == [
        "f4:02:70:06:46:01", "f4:02:70:06:46:02",
        "20:01:f4:02:70:06:46:01", "20:01:f4:02:70:06:46:02",
    ]


def test_factory_covers_every_seated_tag_and_no_two_share_an_address():
    tags = tags_in(list(TRACES.values()))
    assert tags == sorted([*ORIGINAL_TAGS.values(), REPLACEMENT_TAG])
    table = factory(list(TRACES.values()))
    flat = [a for tag in tags for a in table[tag]]
    assert len(flat) == len(set(flat)) == 4 * len(tags)
    assert not set(flat) & {a for slot in reserved() for a in slot}


def test_profile_on_sled_is_the_engines_own_flag():
    """Rebuilt from each script's ``deployed`` column, and checked by feeding
    it back through the engine's ``presented_identities``."""
    beats = engine._script()
    for state, beat in zip(TRACES[BASELINE], beats):
        want = [True] * len(SLOTS)
        want[REPLACED_SLOT - 1] = beat["deployed"]
        assert profile_on_sled(state) == want, state.step
    for state, beat in zip(TRACES[TEST_BY_SWAPPING], swap._script()):
        want = [True] * len(SLOTS)
        want[2], want[3] = beat["s3"][2], beat["s4"][2]
        assert profile_on_sled(state) == want, state.step
    for trace in TRACES.values():
        for state in trace:
            on = profile_on_sled(state)
            again = [
                presented_identities(s, state.slot_states[s - 1], state.sled_tags[s - 1], on[s - 1])
                for s in SLOTS
            ]
            assert again == state.slot_identities, state.step


def test_the_replacement_waits_three_steps_for_the_profile():
    waiting = [
        s.step for s in TRACES[BASELINE]
        if s.sled_tags[2] is not None and not profile_on_sled(s)[2]
    ]
    assert waiting == [3, 4, 5]
    assert all(s.sled_tags[2] == REPLACEMENT_TAG for s in TRACES[BASELINE][3:])
    for s in TRACES[BASELINE]:
        assert [profile_on_sled(s)[i] for i in (0, 1, 3)] == [True, True, True]


def test_the_route_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/addresses").json()
    assert body["reserved"] == reserved()
    assert body["factory"][REPLACEMENT_TAG] == factory_identities(REPLACEMENT_TAG)
    assert list(body["profileOnSled"]) == [sc.id for sc in SCENARIOS]
    assert [len(v) for v in body["profileOnSled"].values()] == [len(t) for t in TRACES.values()]
    assert body["illustrative"] is True
    replace = client.get("/api/replace").json()
    assert set(replace) == {"trace", "viz", "introTitle", "intro"}
    assert "profileOnSled" not in replace["trace"][0]


def test_the_card_fixture_is_the_engines():
    fields = {"step", "phase", "slot_states", "sled_tags", "slot_identities"}
    want = {
        "addresses": TestClient(app).get("/api/addresses").json(),
        "traces": {
            sid: [s.model_dump(by_alias=True, include=fields) for s in trace]
            for sid, trace in TRACES.items()
        },
        "regions": [r.model_dump(by_alias=True, include={"id", "kind", "x", "y", "w", "h"})
                    for r in ANATOMY.regions],
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
