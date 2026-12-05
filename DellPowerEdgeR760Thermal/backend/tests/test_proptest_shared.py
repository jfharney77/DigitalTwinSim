"""Negative cases for ``twinkit/proptest.py``, the shared half of the
property tests (future_enhancements/38).

A check that cannot fail is decoration, so each shared check is shown
failing on a trace built to break it, and each strategy is shown staying
inside (or, for the invalid ones, outside) a toy model's bounds. These live
beside the reference physics app's tests because they exercise only the
shared module and toy models, never this app's engine.
"""

from __future__ import annotations

import json
import math
from typing import Literal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import Field

from twinkit.models import CamelModel
from twinkit.proptest import (
    UnboundedField,
    assert_close,
    assert_finite,
    assert_monotone,
    assert_no_negatives,
    assert_rejected,
    assert_replays_identically,
    assert_tick_clock,
    event_strategy,
    invalid_payloads,
    like,
    model_strategy,
    property_settings,
    regression_params,
    save_regression,
    scenarios,
)


class Dials(CamelModel):
    load_pct: int = Field(0, ge=0, le=100)
    supply_c: float = Field(20, ge=8, le=45)
    ratio: float = Field(1.0, gt=0, lt=2)
    mode: Literal["quiet", "loud"] = "quiet"
    armed: bool = False


class Loose(CamelModel):
    tier_w: int = 250              # no bounds: a rule elsewhere validates it
    dials: Dials = Dials()


class Event(CamelModel):
    at_s: int = Field(ge=0)
    action: Literal["set-load", "trip"]
    value: float | None = None


class Toy(CamelModel):
    config: Loose = Loose()
    duration_s: int = Field(60, ge=10, le=7200)
    events: list[Event] = Field(default_factory=list)


class State(CamelModel):
    t: int
    watts: float
    margin_c: float = 0.0
    total: float = 0.0
    parts: dict[str, float] = Field(default_factory=dict)


ACTIONS = {"set-load": {"value": like(Dials, "load_pct").map(float)}, "trip": {}}
DOMAIN = {"Loose.tier_w": st.sampled_from([125, 250, 350])}
TOYS = scenarios(
    Toy, duration="duration_s", max_ticks=50, event_model=Event, at="at_s",
    actions=ACTIONS, overrides=DOMAIN,
)
WILD_TOYS = scenarios(
    Toy, duration="duration_s", max_ticks=50, event_model=Event, at="at_s", wild=True,
)


# --- strategies -------------------------------------------------------------

@property_settings()
@given(model_strategy(Dials))
def test_a_derived_strategy_stays_inside_the_models_bounds(d):
    assert 0 <= d.load_pct <= 100
    assert 8 <= d.supply_c <= 45
    assert 0 < d.ratio < 2, "gt and lt are open bounds"
    assert d.mode in ("quiet", "loud")


def test_an_unbounded_field_must_be_given_a_domain():
    with pytest.raises(UnboundedField, match="Loose.tier_w"):
        model_strategy(Loose)
    model_strategy(Loose, overrides=DOMAIN)  # with a domain it builds


@property_settings()
@given(TOYS)
def test_scenarios_cap_the_duration_and_keep_overrides_and_event_ranges(toy):
    assert 10 <= toy.duration_s <= 50
    assert toy.config.tier_w in (125, 250, 350)
    for e in toy.events:
        assert 0 <= e.at_s <= toy.duration_s + 1
        if e.action == "set-load":
            assert e.value is not None and 0 <= e.value <= 100
        else:
            assert e.value is None


def drawn(strategy, n: int = 300) -> list:
    """What one derandomised run of ``n`` examples draws."""
    out = []

    @property_settings(n)
    @given(strategy)
    def collect(example):
        out.append(example)

    collect()
    return out


def test_events_land_on_the_first_tick_the_last_tick_and_past_the_end():
    offsets = {
        ("first" if e.at_s == 0 else e.at_s - toy.duration_s)
        for toy in drawn(TOYS) for e in toy.events
    }
    assert {"first", 0, 1} <= offsets, "an edge tick no event ever lands on"
    assert any(isinstance(o, int) and o < -1 for o in offsets), "nothing mid-run"


def test_every_action_must_be_covered():
    with pytest.raises(ValueError, match="missing \\['trip'\\]"):
        event_strategy(Event, at="at_s", horizon=10, actions={"set-load": {}})
    with pytest.raises(ValueError, match="unknown \\['melt'\\]"):
        event_strategy(
            Event, at="at_s", horizon=10, actions={**ACTIONS, "melt": {}},
        )


def test_a_wild_draw_reaches_zero_negatives_and_untyped_event_payloads():
    toys = drawn(WILD_TOYS)
    tiers = [t.config.tier_w for t in toys]
    assert 0 in tiers, "a wild draw never tries zero"
    assert any(t < -1000 for t in tiers), "a wild draw never goes far negative"
    assert any(
        e.action == "trip" and e.value is not None and e.value < 0
        for t in toys for e in t.events
    ), "a wild event never carries a payload its action does not read"


@property_settings()
@given(WILD_TOYS)
def test_a_wild_draw_still_honours_the_bounds_the_model_has(toy):
    assert 0 <= toy.config.dials.load_pct <= 100
    assert 10 <= toy.duration_s <= 50


def test_the_profile_is_reproducible():
    def collect():
        seen = []

        @property_settings(50)
        @given(TOYS)
        def prop(toy):
            seen.append(toy.model_dump_json())

        prop()
        return seen

    first, second = collect(), collect()
    assert first == second, "two runs generated different scenarios"
    assert len(set(first)) > 25, "the strategy barely varies"


# --- invalid payloads -------------------------------------------------------

@property_settings()
@given(invalid_payloads(Toy, TOYS))
def test_every_invalid_payload_is_refused_by_the_model(case):
    payload, label = case
    assert_rejected(Toy, payload, label)


def test_invalid_payloads_break_bounds_literals_types_and_events():
    labels = [label for _payload, label in drawn(invalid_payloads(Toy, TOYS))]
    for kind in (
        "below the minimum", "above the maximum", "outside the Literal",
        "non-number", "non-boolean", "fractional", "where an object belongs",
        "where a list belongs", "events.0.", "(null)",
    ):
        assert any(kind in label for label in labels), f"never broke: {kind}"


def test_assert_rejected_fails_when_the_model_accepts():
    with pytest.raises(AssertionError, match="accepted an invalid scenario"):
        assert_rejected(Toy, Toy().model_dump(by_alias=True), "nothing broken")


def test_assert_rejected_fails_on_a_crash_that_is_not_a_validation_error():
    class Crashes:
        @staticmethod
        def model_validate(payload):
            raise ZeroDivisionError("boom")

    with pytest.raises(AssertionError, match="ZeroDivisionError"):
        assert_rejected(Crashes, {}, "crash")


# --- per-tick checks --------------------------------------------------------

def trace(*watts: float, **extra) -> list[State]:
    return [State(t=i, watts=w, **extra) for i, w in enumerate(watts)]


def test_no_negatives_passes_a_clean_trace_and_fails_a_negative_one():
    assert_no_negatives(trace(1.0, 0.0, 2.0), clock="t")
    with pytest.raises(AssertionError, match="t=1: watts = -0.1 is negative"):
        assert_no_negatives(trace(1.0, -0.1), clock="t")


def test_no_negatives_looks_inside_dict_valued_fields():
    bad = [State(t=0, watts=1.0, parts={"fan": -2.0})]
    with pytest.raises(AssertionError, match="parts\\['fan'\\]"):
        assert_no_negatives(bad, clock="t")


def test_signed_fields_are_exempt_from_the_sign_but_not_from_finiteness():
    cold = [State(t=0, watts=1.0, margin_c=-3.0)]
    with pytest.raises(AssertionError, match="margin_c"):
        assert_no_negatives(cold, clock="t")
    assert_no_negatives(cold, clock="t", signed=("margin_c",))
    nan = [State(t=0, watts=1.0, margin_c=math.nan)]
    with pytest.raises(AssertionError, match="margin_c is nan"):
        assert_no_negatives(nan, clock="t", signed=("margin_c",))
    with pytest.raises(AssertionError, match="margin_c is nan"):
        assert_finite(nan, clock="t")


def test_a_signed_name_the_state_does_not_have_is_an_error():
    with pytest.raises(AssertionError, match="does not have"):
        assert_no_negatives(trace(1.0), clock="t", signed=("typo_c",))


def test_monotone_fails_on_a_counter_that_falls():
    rising = [State(t=i, watts=1.0, total=v) for i, v in enumerate((0, 1, 1, 3))]
    assert_monotone(rising, ["total"], clock="t")
    falling = [State(t=i, watts=1.0, total=v) for i, v in enumerate((0, 2, 1.9))]
    with pytest.raises(AssertionError, match="t=2: total fell from 2.0 to 1.9"):
        assert_monotone(falling, ["total"], clock="t")
    with pytest.raises(AssertionError, match="at least one field"):
        assert_monotone(rising, [], clock="t")


def test_tick_clock_fails_on_a_gap_a_late_start_and_a_short_trace():
    assert_tick_clock(trace(1, 1, 1), clock="t", duration=2)
    with pytest.raises(AssertionError):
        assert_tick_clock(trace(1, 1), clock="t", duration=2)
    gap = [State(t=t, watts=1) for t in (0, 2, 3)]
    with pytest.raises(AssertionError):
        assert_tick_clock(gap, clock="t", duration=3)
    late = [State(t=t, watts=1) for t in (1, 2)]
    with pytest.raises(AssertionError):
        assert_tick_clock(late, clock="t", duration=2)


def test_replay_fails_on_an_engine_that_remembers():
    calls = []

    def remembers(scenario):
        calls.append(1)
        return trace(float(len(calls)))

    with pytest.raises(AssertionError, match="two different answers"):
        assert_replays_identically(remembers, Toy())
    assert assert_replays_identically(lambda s: trace(1.0), Toy()) == trace(1.0)


def test_replay_fails_on_an_engine_that_edits_its_scenario():
    def edits(scenario):
        scenario.config.dials.load_pct += 1
        return trace(float(scenario.config.dials.load_pct))

    toy = Toy()
    with pytest.raises(AssertionError, match="two different answers"):
        assert_replays_identically(edits, toy)


def test_close_fails_past_the_tolerance_and_says_by_how_much():
    assert_close(10.04, 10.0, 0.05, "sum vs total")
    with pytest.raises(AssertionError, match="at 7: sum vs total.*off by \\+0.06"):
        assert_close(10.06, 10.0, 0.05, "sum vs total", at=7)


# --- regression fixtures ----------------------------------------------------

def test_a_saved_regression_comes_back_as_a_parameter(tmp_path):
    test_file = str(tmp_path / "test_properties.py")
    none = regression_params(test_file)
    assert len(none) == 1 and none[0].id == "none-saved"

    save_regression(
        test_file, "still-broken", Toy(duration_s=10), prop="every-tick",
        reason="the sum is off", found="2026-12-05", xfail=True,
    )
    save_regression(
        test_file, "fixed", {"durationS": 12}, prop="accepted-runs",
        reason="crashed once", found="2026-12-05", xfail=False,
    )
    saved = json.loads((tmp_path / "regressions" / "still-broken.json").read_text())
    assert saved["scenario"]["durationS"] == 10, "saved in wire form"

    everything = {p.id: p for p in regression_params(test_file)}
    assert set(everything) == {"still-broken", "fixed"}
    (mark,) = everything["still-broken"].marks
    assert mark.name == "xfail" and mark.kwargs["strict"] is True
    assert mark.kwargs["reason"] == "the sum is off"
    assert not everything["fixed"].marks
    assert Toy.model_validate(everything["fixed"].values[0]).duration_s == 12

    only = regression_params(test_file, "accepted-runs")
    assert [p.id for p in only] == ["fixed"]
