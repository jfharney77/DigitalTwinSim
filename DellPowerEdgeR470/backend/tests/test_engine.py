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


def test_a_rule_that_refuses_always_has_a_table():
    for c in CPUS:
        for g in CAGES:
            for fan in ("std", "hpr-silver"):
                for hs in ("extended", "remote"):
                    for amb in ("A2", "A3", "A4"):
                        v = validate(Config(c.model, g.id, fan, hs, amb))
                        assert v.table and v.reason
                        if v.status == "not_supported":
                            assert v.rule in {"heatsink", "fan", "ambient"}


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


PINNED = "d468c7cee93d37f654037cd1d7ffe01d34fd4f679bf59bd27e5b1d5caba6e901"


def test_pinned_digest():
    digest = hashlib.sha256(
        json.dumps([s.model_dump(mode="json") for s in simulate()], sort_keys=True).encode()
    ).hexdigest()
    if PINNED is None:
        print(digest)
    assert PINNED is None or digest == PINNED
