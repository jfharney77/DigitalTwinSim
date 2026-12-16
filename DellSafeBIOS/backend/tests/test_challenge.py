"""TI-089: the design comparison for a replayed or recomputed measurement."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.challenge as challenge_module
from app.anatomy import ANATOMY
from app.challenge import (
    CHALLENGES,
    CLEAN_COPY,
    FRESH_NONCE,
    REACH_REGION_IDS,
    SAVED_HASH,
    cloud_verdict_none,
    cloud_verdict_nonce,
    cloud_verdict_rooted,
    compare_challenges,
    hardware_report,
    measure_with_nonce,
)
from app.engine import DEVICE_SIDE, REFERENCE, measure, released_image, tampered_image
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)


def _designs():
    return {d.id: d for d in compare_challenges().designs}


def test_no_challenge_passes_a_saved_hash():
    design = _designs()["none"]
    (row,) = design.outcomes
    assert (row.attacker, row.verdict, row.differing_bytes) == (SAVED_HASH, "pass", 54)
    assert design.false_passes == 1
    assert cloud_verdict_none(measure(tampered_image())) == "fail"  # an honest agent


def test_a_nonce_stops_the_saved_value_and_not_the_clean_copy():
    design = _designs()["nonce"]
    by = {o.attacker: o for o in design.outcomes}
    assert by[SAVED_HASH].verdict == "fail"
    assert by[CLEAN_COPY].verdict == "pass"
    assert design.false_passes == 1
    assert cloud_verdict_nonce(REFERENCE, FRESH_NONCE) == "fail"
    honest = measure_with_nonce(FRESH_NONCE, tampered_image())
    assert cloud_verdict_nonce(honest, FRESH_NONCE) == "fail"


def test_hardware_rooted_fails_both_attackers():
    design = _designs()["rooted"]
    assert [(o.attacker, o.verdict) for o in design.outcomes] == [
        (SAVED_HASH, "fail"), (CLEAN_COPY, "fail"),
    ]
    assert design.false_passes == 0
    # The check is not simply refusing everything.
    assert cloud_verdict_rooted(hardware_report(FRESH_NONCE, released_image()), FRESH_NONCE) == "pass"
    assert cloud_verdict_rooted(hardware_report(FRESH_NONCE, tampered_image()), FRESH_NONCE) == "fail"


def test_no_row_is_decided_on_the_host():
    rows = [o for d in compare_challenges().designs for o in d.outcomes]
    assert rows and all(o.verdicts_decided_on_host == 0 for o in rows)
    assert all(o.differing_bytes == 54 for o in rows)


def test_the_copy_claims_no_exploit_and_states_the_assumption():
    answer = compare_challenges()
    assert answer.title == "What the twin cannot confirm"
    assert answer.assumption.startswith("Assume an attacker")
    assert "No exploit is known or claimed" in answer.assumption
    assert "not a claim about SafeBIOS" in _designs()["rooted"].summary


def test_the_reach_is_on_the_device():
    ids = {r.id for r in ANATOMY.regions}
    assert set(REACH_REGION_IDS) <= ids & DEVICE_SIDE
    assert "dtd-agent" in REACH_REGION_IDS


def test_the_module_is_pure():
    assert_engine_is_pure(challenge_module)


def test_the_endpoint():
    everything = client.get("/api/challenge").json()
    assert [d["id"] for d in everything["designs"]] == list(CHALLENGES)
    for c in CHALLENGES:
        one = client.get(f"/api/challenge?challenge={c}").json()
        assert [d["id"] for d in one["designs"]] == [c]
    assert client.get("/api/challenge?challenge=nope").status_code == 404
    with pytest.raises(KeyError):
        compare_challenges("nope")
