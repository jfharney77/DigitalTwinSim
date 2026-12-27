"""The retirement planner (app/retire.py): what each action takes off the
laptop, over the trace's final ledger."""

from __future__ import annotations

import ast
import inspect
from itertools import combinations

import pytest
from fastapi.testclient import TestClient

from app import retire
from app.engine import simulate
from app.leveling import LEVELS, leveled, registry
from app.main import app
from app.retire import ACTIONS, FACTORY_HOLDING, apply, parse_actions

ALL = list(ACTIONS)
SUBSETS = [list(c) for n in range(len(ALL) + 1) for c in combinations(ALL, n)]


def ids(holdings) -> set[str]:
    return {h.id for h in holdings}


def test_with_no_action_the_ledger_is_the_traces_last_step():
    r = apply([])
    assert r.remaining == r.start == simulate()[-1].holdings


def test_reimage_and_erase_leave_the_template_and_the_keys():
    left = ids(apply(["reimage", "erase"]).remaining)
    assert {"template", "device-keys", "hello-private-key"} <= left
    assert left.isdisjoint({"object-handle", "session-token"})


def test_the_hello_key_goes_only_with_a_tpm_clear():
    for chosen in SUBSETS:
        assert ("hello-private-key" in ids(apply(chosen).remaining)) == ("tpm-clear" not in chosen)


def test_the_template_goes_only_with_a_controlvault_clear():
    for chosen in SUBSETS:
        assert ("template" in ids(apply(chosen).remaining)) == ("cv-clear" not in chosen)


def test_all_actions_leave_only_the_factory_device_keys():
    r = apply(ALL)
    assert ids(r.remaining) == {FACTORY_HOLDING}
    assert r.user_credential_bytes == 0 and r.session_bytes_remaining == 0
    assert r.factory_key_bytes == r.credential_bytes_remaining > 0
    assert r.kept[0].removable_by == []
    assert "one-time-programmable" in r.kept[0].reason


def test_every_holding_is_removable_or_listed_as_not_removable():
    for h in apply([]).start:
        by = [a for a in ALL if (h.id, h.region_id) in retire.removes(a)]
        if h.id == FACTORY_HOLDING:
            assert by == []
        else:
            assert by, h.id
    assert [k.holding_id for k in apply([]).kept if not k.removable_by] == [FACTORY_HOLDING]


def test_no_action_is_counted_as_removing_an_implant():
    """Talos: an implant could ignore new firmware updates."""
    implant = apply(ALL).implant
    assert implant.removable_by == []
    assert "ignore new firmware updates" in implant.note
    assert "5.15.10.14" in implant.fixed_versions and "6.2.26.36" in implant.fixed_versions


def test_the_byte_counts_are_the_sums_of_what_remains():
    for chosen in SUBSETS:
        r = apply(chosen)
        assert r.credential_bytes_remaining == sum(
            h.size_bytes for h in r.remaining if h.klass == "credential")
        assert r.session_bytes_remaining == sum(
            h.size_bytes for h in r.remaining if h.klass == "session")
        assert r.credential_bytes_on_host == 0
        assert ids(r.remaining) == {k.holding_id for k in r.kept}


def test_more_actions_never_put_anything_back():
    for chosen in SUBSETS:
        for extra in ALL:
            assert ids(apply([*chosen, extra]).remaining) <= ids(apply(chosen).remaining)


def test_the_uncertain_clear_says_it_is_uncertain():
    [effect] = ACTIONS["cv-clear"].removes
    assert effect.state == "excerpt"


def test_the_suggested_order_covers_every_action_and_puts_os_steps_first():
    steps = [s.action_id for s in apply([]).order if s.action_id]
    assert steps == ALL
    assert steps.index("tpm-clear") < steps.index("erase")
    assert "not Dell guidance" in apply([]).order_note


def test_actions_parse_in_the_planners_order():
    assert parse_actions("reimage, erase,reimage") == ["erase", "reimage"]
    assert parse_actions("") == []


def test_the_module_is_pure():
    tree = ast.parse(inspect.getsource(retire))
    imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    imported |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert imported <= {"__future__", "engine", "leveling", "models"}


def test_the_route_and_that_it_leaves_the_trace_alone():
    client = TestClient(app)
    before = client.get("/api/signin").content
    body = client.get("/api/retire?actions=reimage,erase").json()
    assert body["applied"] == ["erase", "reimage"]
    assert "template" in {h["id"] for h in body["remaining"]}
    assert client.get("/api/retire?actions=shred").status_code == 404
    after = client.get("/api/signin").content
    assert before == after
    assert all(s["credentialBytesOnHost"] == 0 for s in client.get("/api/signin").json()["trace"])


def test_the_planner_reads_differently_at_each_end():
    r = apply([])
    texts = {level: leveled(r, level) for level in LEVELS}
    assert len(texts[1].intro) > len(texts[3].intro) != len(texts[5].intro)
    assert len(texts[1].intro) > len(texts[5].intro)
    assert leveled(r, 3).model_dump() == r.model_dump()
    assert r.intro in registry()
