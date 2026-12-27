"""SRDF/Metro failure outcomes (TI-133): the six-case table and the counters."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

import app.metro as metro
from app.leveling import leveled
from app.main import app
from app.usecases import USE_CASES

# failure, arbiter -> preferred, other, service
TABLE = {
    ("link", "bias"): ("serving", "stopped", "up"),
    ("preferred-site", "bias"): ("destroyed", "stopped", "stopped"),
    ("other-site", "bias"): ("serving", "destroyed", "up"),
    ("link", "witness"): ("serving", "stopped", "up"),
    ("preferred-site", "witness"): ("destroyed", "serving", "up"),
    ("other-site", "witness"): ("serving", "destroyed", "up"),
}


def test_metro_is_pure():
    assert_engine_is_pure(metro)


@pytest.mark.parametrize("case", sorted(TABLE))
def test_the_six_outcomes(case):
    last = metro.steps_for(*case)[-1]
    assert (last.preferred, last.other, last.service) == TABLE[case]


def test_the_table_is_every_combination():
    assert set(TABLE) == {(f, a) for f in metro.FAILURES for a in metro.ARBITERS}
    served = metro.study("link", "bias").outcomes
    assert {(o.failure, o.arbiter): (o.preferred, o.other, o.service)
            for o in served} == TABLE


def test_exactly_one_case_ends_with_both_sides_stopped():
    dark = [c for c in TABLE if metro.steps_for(*c)[-1].service == "stopped"]
    assert dark == [("preferred-site", "bias")]


@pytest.mark.parametrize("case", sorted(TABLE))
def test_no_real_case_diverges_or_loses_a_write(case):
    for state in metro.steps_for(*case):
        assert state.acked_writes_divergent == 0
        assert state.rpo_writes_lost == 0
        assert not (state.preferred_serving and state.other_serving and state.step)
        assert (state.service == "up") == (
            state.preferred_serving or state.other_serving
        )


def test_the_counterfactual_diverges_more_each_step():
    values = [s.acked_writes_divergent for s in metro.both_keep_writing()]
    assert values[0] == 0
    assert values == sorted(set(values))
    assert all(
        s.preferred_serving and s.other_serving for s in metro.both_keep_writing()
    )


def test_unknown_values_are_refused():
    with pytest.raises(ValueError):
        metro.decide("fire", "bias")
    with pytest.raises(ValueError):
        metro.decide("link", "coin-toss")
    client = TestClient(app)
    assert client.get("/api/metro?failure=fire").status_code == 404
    assert client.get("/api/metro?arbiter=coin-toss").status_code == 404


def test_endpoint_is_levelled():
    client = TestClient(app)
    one = client.get("/api/metro?failure=preferred-site&level=1").json()
    five = client.get("/api/metro?failure=preferred-site&level=5").json()
    for a, b in zip(one["steps"], five["steps"]):
        for field in ("description", "ruling"):
            assert len(a[field]) > len(b[field]) or a[field] == b[field] == ""
        assert a["ackedWritesDivergent"] == b["ackedWritesDivergent"] == 0
    built = metro.study("preferred-site", "bias")
    assert leveled(built, 3).model_dump() == built.model_dump()


def test_the_use_case_buys_a_witness():
    uc = next(u for u in USE_CASES if u.id == "mission-critical-metro")
    assert any(i.option_id == "sw-metro-witness" for i in uc.config)
    assert "third failure domain" in uc.narrative[1]
