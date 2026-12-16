"""The R470 rule check: Dell's tables transcribed, the rules applied in
order, and the trace's invariants."""

from __future__ import annotations

import hashlib
import json

import pytest

import app.engine
import app.matrix
from app.anatomy import ANATOMY
from app.airflow import allowed_w, crossing, K
from app.engine import Config, simulate, validate
from app.matrix import CAGES, CPU, CPUS, MATRICES, in_table, table_fan
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_matrix_sourced,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=("default", "two-cages", "350w", "ambient", "gaps"), anatomy=ANATOMY)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)


def test_deterministic():
    assert_deterministic(simulate)


def test_engine_and_tables_are_pure():
    assert_engine_is_pure(app.engine)
    assert_engine_is_pure(app.matrix)


def test_every_matrix_is_sourced():
    for m in MATRICES.values():
        assert_matrix_sourced(m)


# -- the transcription ------------------------------------------------------

def test_table_3_has_23_rows_and_the_configurator_24():
    assert len(CPUS) == 24 and sum(in_table(c.model) for c in CPUS) == 23
    assert not in_table("6503P")


def test_table_3_spot_cells():
    """Cells as printed (the manual's page, read 2026-12-10)."""
    assert [table_fan("6766E", c.id) for c in CAGES] == ["std", "std", "std", "fan:hpr-silver", "std"]
    assert {table_fan("6787P", c.id) for c in CAGES} == {"fan:hpr-silver"}
    assert {table_fan("6731P", c.id) for c in CAGES} == {"std"}


def test_every_processor_over_250_w_needs_hpr_everywhere():
    """A regularity of the printed table, checked rather than assumed."""
    for c in CPUS:
        if in_table(c.model) and c.tdp_w > 250:
            assert {table_fan(c.model, g.id) for g in CAGES} == {"fan:hpr-silver"}, c.model


def test_std_everywhere_at_or_below_225_w():
    for c in CPUS:
        if in_table(c.model) and c.tdp_w <= 225:
            assert {table_fan(c.model, g.id) for g in CAGES} == {"std"}, c.model


# -- the rules --------------------------------------------------------------

@pytest.mark.parametrize("cfg,status,rule", [
    (Config("6730P", "e3s-8"), "supported", "fan"),
    (Config("6730P", "sff-10"), "not_supported", "fan"),
    (Config("6730P", "sff-10", fan="hpr-silver"), "supported", "heatsink"),
    (Config("6787P", "e3s-8"), "not_supported", "heatsink"),
    (Config("6787P", "e3s-8", heatsink="remote"), "not_supported", "fan"),
    (Config("6787P", "e3s-8", fan="hpr-silver", heatsink="remote"), "supported", "none"),
    (Config("6780E", "e3s-8", fan="hpr-silver", heatsink="remote"), "supported", "none"),
    (Config("6780E", "e3s-8", fan="hpr-silver"), "not_supported", "heatsink"),
    (Config("6730P", "e3s-8", fan="hpr-silver", ambient="A3"), "not_supported", "ambient"),
    (Config("6521P", "e3s-8", ambient="A3"), "supported", "ambient"),
    (Config("6521P", "sff-10", ambient="A3"), "not_supported", "ambient"),
    (Config("6517P", "sff-10", ambient="A3"), "not_supported", "ambient"),
    (Config("6505P", "lff-4", ambient="A4"), "supported", "ambient"),
    (Config("6731P", "sff-10"), "unknown", "tables-disagree"),
    (Config("6503P", "e3s-8"), "unknown", "not-listed"),
])
def test_rules(cfg, status, rule):
    v = validate(cfg)
    assert (v.status, v.rule) == (status, rule), v


def test_headroom_is_limit_minus_tdp():
    for s in simulate():
        v = s.verdict
        if v.limit_w:
            assert v.headroom_w == v.limit_w - v.tdp_w
        else:
            assert v.headroom_w == 0


def _sweep():
    for c in CPUS:
        for g in CAGES:
            for fan in ("std", "hpr-silver"):
                for hs in ("extended", "remote"):
                    for amb in ("A2", "A3", "A4"):
                        yield (c.model, g.id, fan, hs, amb)


def test_a_rule_that_refuses_always_has_a_table():
    for base in _sweep():
        for dimm in (64, 128):
            for gpu in (False, True):
                for psus in (1, 2):
                    v = validate(Config(*base, dimm, gpu, psus))
                    assert v.table and v.reason
                    if v.status == "not_supported":
                        assert v.rule in {"heatsink", "fan", "ambient", "memory", "gpu", "psu"}
                    if v.limit_w:
                        assert v.headroom_w == v.limit_w - v.tdp_w
                    else:
                        assert v.headroom_w == 0


# -- the warm-room conditions -------------------------------------------------

@pytest.mark.parametrize("field, value, rule", [
    ("dimm_gb", 128, "memory"), ("dimm_gb", 256, "memory"), ("gpu", True, "gpu"), ("psus", 1, "psu"),
])
@pytest.mark.parametrize("ambient", ["A3", "A4"])
def test_each_warm_room_condition_refuses_and_names_its_rule(ambient, field, value, rule):
    ok = Config("6505P", "e3s-8", ambient=ambient)
    assert validate(ok).status == "supported"
    v = validate(ok._replace(**{field: value}))
    assert (v.status, v.rule, v.limit_w, v.headroom_w) == ("not_supported", rule, 0, 0)
    assert v.table == f"R470 ISM, Thermal air restrictions: ASHRAE {ambient} (summarised read)"
    assert v.conditions == []


def test_the_processor_limit_is_named_before_the_conditions():
    v = validate(Config("6730P", "e3s-8", "hpr-silver", ambient="A3", dimm_gb=256, gpu=True, psus=1))
    assert v.rule == "ambient"


def test_the_three_fields_change_no_verdict_at_35_c():
    for base in _sweep():
        if base[4] != "A2":
            continue
        a = validate(Config(*base))
        for extra in ((256, False, 2), (64, True, 2), (64, False, 1), (256, True, 1)):
            b = validate(Config(*base, *extra))
            assert (a.status, a.rule, a.limit_w) == (b.status, b.rule, b.limit_w)
            assert b.conditions == []


def test_adding_a_condition_never_turns_a_refusal_into_support():
    for base in _sweep():
        if validate(Config(*base)).status != "supported":
            for extra in ((128, False, 2), (64, True, 2), (64, False, 1)):
                assert validate(Config(*base, *extra)).status != "supported"


def test_no_warm_supported_reason_claims_every_rule_without_listing_them():
    for base in _sweep():
        v = validate(Config(*base))
        if base[4] != "A2" and v.status == "supported":
            assert len(v.conditions) == 3 and all(c in v.reason for c in v.conditions)
            assert "read through a summary" in v.reason
            assert ("BOSS-N1" in v.reason) == (base[4] == "A4")


def test_a_gpu_at_35_c_is_not_said_to_be_judged():
    assert "non-GPU" in validate(Config("6505P", "e3s-8", gpu=True)).reason


@pytest.mark.parametrize("extra", [{"psus": 0}, {"psus": 3}, {"dimm_gb": 0}])
def test_impossible_memory_or_supply_is_refused(extra):
    with pytest.raises(ValueError):
        validate(Config("6505P", "e3s-8", **extra))


def test_hpr_and_remote_never_make_a_supported_build_worse():
    """Upgrading the fan or heat sink never turns supported into not."""
    for c in CPUS:
        for g in CAGES:
            for amb in ("A2", "A3", "A4"):
                base = validate(Config(c.model, g.id, "std", "extended", amb)).status
                if base == "supported":
                    for fan, hs in (("hpr-silver", "extended"), ("std", "remote"), ("hpr-silver", "remote")):
                        assert validate(Config(c.model, g.id, fan, hs, amb)).status == "supported"


def test_bad_configuration_is_refused():
    with pytest.raises(ValueError):
        validate(Config("6730P", "nope"))


# -- the illustrative airflow ------------------------------------------------

def test_airflow_fit_reproduces_both_notes_and_never_decides():
    assert allowed_w("e3s-8") == pytest.approx(250.0)
    assert allowed_w("sff-10") == pytest.approx(225.0)
    assert K["sff-10"] > K["e3s-8"] and crossing(K["sff-10"]) < crossing(K["e3s-8"])
    assert allowed_w("lff-4") == 0.0


# -- the trace --------------------------------------------------------------

def test_signature_step_only_the_cage_changes():
    t = simulate()
    a, b = t[1], t[2]
    assert (a.cpu, a.fan, a.heatsink, a.ambient) == (b.cpu, b.fan, b.heatsink, b.ambient)
    assert (a.cage, b.cage) == ("e3s-8", "sff-10")
    assert (a.verdict.headroom_w, b.verdict.headroom_w) == (0, -25)


PINNED = "46c0266d6fe2eb84fa61e91ba18aabbb0fad91b296066165e3a8e1f156b60efa"


def test_pinned_digest():
    digest = hashlib.sha256(
        json.dumps([s.model_dump(mode="json") for s in simulate()], sort_keys=True).encode()
    ).hexdigest()
    if PINNED is None:
        print(digest)
    assert PINNED is None or digest == PINNED


# -- the API ------------------------------------------------------------------

def test_both_validate_routes_take_the_warm_room_fields():
    from fastapi.testclient import TestClient

    from app.main import app as api

    client = TestClient(api)
    got = client.get("/api/validate?cpu=6521P&ambient=A3&dimm_gb=256").json()
    assert (got["status"], got["rule"]) == ("not_supported", "memory")
    for body, rule in (({"gpu": True}, "gpu"), ({"psus": 1}, "psu"), ({"dimmGb": 128}, "memory")):
        v = client.post("/api/validate", json={"cpu": "6521P", "ambient": "A3", **body}).json()
        assert (v["status"], v["rule"]) == ("not_supported", rule)
    assert client.post("/api/validate", json={"psus": 3}).status_code == 422
    assert client.post("/api/validate", json={"ambient": "A9"}).status_code == 422
    options = client.get("/api/options").json()
    assert len(options["cpus"]) == 24 and len(options["cages"]) == 5 and 128 in options["dimmGb"]
