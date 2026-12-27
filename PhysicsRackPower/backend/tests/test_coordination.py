"""DCI-389: which breaker opens on a short.

The closed forms are recomputed here with plain arithmetic. Copper is the
annealed figure read for this work (0.0172 ohm mm2/m), not the spec's 0.0175,
so the faults are 588 A and 472 A where the spec wrote 587 and 469.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import coordination as co
from app.engine import simulate
from app.main import app as api
from app.models import FeedBreaker, Scenario, SimEvent
from app.presets import BALANCED, GUIDED_SCENARIOS, HEAVY_PHASE
from app.validation import validate
from twinkit.testing import assert_engine_is_pure

C16, C32, D32, C63, D63 = (co.Device(c, a) for c, a in
                           (("C", 16), ("C", 32), ("D", 32), ("C", 63), ("D", 63)))


def run(feed: FeedBreaker | None, at: int = 20, slot: int = 0, duration: int = 60, **cfg):
    config = BALANCED.model_copy(update={"feed_breaker": feed, **cfg})
    return simulate(Scenario(config=config, duration_s=duration,
                             events=[SimEvent(at_s=at, action="short", index=slot)]))


def test_the_module_is_pure():
    assert_engine_is_pure(co)


def test_bands_are_the_standards():
    assert co.BANDS == {"B": (3, 5), "C": (5, 10), "D": (10, 20)}
    assert co.band_amps(C16) == (80, 160)
    assert co.band_amps(D63) == (630, 1260)
    with pytest.raises(ValueError):
        co.band("K")


def test_fault_current_from_the_loop():
    # 3 m of 2.5 mm2 out and back: 2 x 3 x 0.0172 / 2.5 = 0.04128 ohm.
    assert co.cable_ohm(3, 2.5) == pytest.approx(0.04128)
    assert co.fault_current(230, 0.35, 3, 2.5) == pytest.approx(230 / 0.39128)
    assert round(co.fault_current(230, 0.35, 3, 2.5)) == 588
    assert co.cable_ohm(10, 2.5) == pytest.approx(0.1376)
    assert round(co.fault_current(230, 0.35, 10, 2.5)) == 472
    # A longer or thinner cord, or a weaker source, means a smaller fault.
    assert co.fault_current(230, 0.35, 10, 2.5) < co.fault_current(230, 0.35, 3, 2.5)
    assert co.fault_current(230, 0.35, 3, 1.5) < co.fault_current(230, 0.35, 3, 2.5)
    assert co.fault_current(230, 0.5, 3, 2.5) < co.fault_current(230, 0.35, 3, 2.5)


def test_trip_levels_at_the_band_edges():
    assert co.trip(C16, 79.9) == "no"
    assert co.trip(C16, 80) == "may"
    assert co.trip(C16, 159.9) == "may"
    assert co.trip(C16, 160) == "sure"


def test_selectivity_limits():
    assert co.selectivity_limit(C32) == 160
    assert co.selectivity_limit(D32) == 320
    assert co.selectivity_limit(D63) == 630
    assert co.selectivity_limit(C63) == 315
    # C16 under C32 is selective only when the whole loop is 1.44 ohm or more.
    assert co.source_ohm_for_limit(230, C32) == pytest.approx(1.4375)


@pytest.mark.parametrize("up,length,selective,feed_trip", [
    (C32, 3, False, "sure"),     # 588 A against 160 to 320 A
    (C32, 10, False, "sure"),    # 472 A
    (D32, 3, False, "may"),      # 588 A inside 320 to 640 A: worse case
    (D63, 3, True, "no"),        # 588 A below 630 A
    (C63, 3, False, "may"),      # 588 A inside 315 to 630 A
])
def test_the_worked_cases(up, length, selective, feed_trip):
    i_f = co.fault_current(230, 0.35, length, 2.5)
    o = co.outcome(C16, up, i_f)
    assert (o.selective, o.feed_trip, o.branch_trip) == (selective, feed_trip, "sure")
    assert o.feed_opens is (not selective)
    assert o.worst_case is (feed_trip == "may")


def test_a_weak_source_is_selective_under_c32():
    i_f = 230 / 1.45
    o = co.outcome(C16, C32, i_f)
    assert o.selective and o.feed_trip == "no" and o.branch_trip == "may"
    assert not co.outcome(C16, C32, 230 / 1.43).selective


def test_d63_margin_is_about_42_amps():
    assert 630 - co.fault_current(230, 0.35, 3, 2.5) == pytest.approx(42.2, abs=0.1)


def test_a_feed_no_larger_than_the_branch_is_never_selective():
    o = co.outcome(co.Device("C", 32), C32, 100)
    assert not o.selective and o.feed_opens and o.worst_case


def test_short_under_c32_takes_the_whole_pdu():
    trace, log, summary = run(FeedBreaker(curve="C", amps=32))
    assert trace[19].pdu_input_w == 2000 and trace[20].pdu_input_w == 0
    assert trace[19].fault_amps is None and trace[20].fault_amps == 587.8
    s = trace[20]
    assert (s.branch_trip, s.feed_trip, s.selective, s.feed_open) == ("sure", "sure", False, ["A"])
    assert s.tripped_phases == ["A"] and s.fault_slot == 0
    c = summary.coordination
    assert c.limit_amps == 160 and c.feed_opened and not c.worst_case_played
    assert any("All three phases" in e.message for e in log)
    # The rack is still powered; it is the PDU that is dark.
    assert trace[-1].rack_powered and trace[-1].region_watts["pdu-b"] == 0


def test_short_under_d63_takes_one_phase():
    trace, log, summary = run(FeedBreaker(curve="D", amps=63))
    # Phase A carried 700 W of the 2,000 W.
    assert trace[20].pdu_input_w == 1300 and trace[-1].pdu_input_w == 1300
    s = trace[20]
    assert (s.branch_trip, s.feed_trip, s.selective, s.feed_open) == ("sure", "no", True, [])
    assert s.phase_b_w == trace[19].phase_b_w and s.phase_c_w == trace[19].phase_c_w
    assert summary.coordination.selective and summary.coordination.limit_amps == 630


def test_a_maybe_is_played_as_the_worse_case_and_flagged():
    trace, log, summary = run(FeedBreaker(curve="D", amps=32))
    c = summary.coordination
    assert c.feed_trip == "may" and c.feed_opened and c.worst_case_played
    assert trace[20].pdu_input_w == 0
    assert any("may trip" in e.message and "worse case is played" in e.message for e in log)


def test_without_a_feed_breaker_only_the_branch_answers():
    trace, _, summary = run(None)
    s = trace[20]
    assert s.branch_trip == "sure" and s.feed_trip is None and s.selective is None
    assert s.feed_open is None and s.pdu_input_w == 1300
    assert summary.coordination.feed is None and summary.coordination.shorted


def test_a_fault_below_the_branch_band_waits_for_the_thermal_release():
    trace, log, summary = run(FeedBreaker(curve="C", amps=32), source_ohm=2.0,
                              whip_length_m=50, whip_mm2=1.5)
    # 230 / (2 + 2 x 50 x 0.0172 / 1.5) = 73.1 A, under the C16's 80 A.
    assert trace[20].fault_amps == pytest.approx(73.1)
    assert trace[20].branch_trip == "no" and trace[20].tripped_phases == []
    first = next(s.t for s in trace if s.tripped_phases)
    assert 20 < first <= 25
    assert trace[-1].feed_open == [] and trace[-1].pdu_input_w == 1300
    assert any("thermal release" in e.message for e in log)


def test_a_short_on_a_dead_cord_draws_nothing():
    config = BALANCED.model_copy(update={"feed_breaker": FeedBreaker()})
    trace, log, _ = simulate(Scenario(config=config, duration_s=60, events=[
        SimEvent(at_s=10, action="short", index=0),
        SimEvent(at_s=30, action="short", index=3),   # also phase A, already dark
    ]))
    assert any("already dead" in e.message for e in log)
    assert trace[30].fault_slot == 0


def test_power_is_conserved_through_a_short():
    for feed in (None, FeedBreaker(), FeedBreaker(curve="D", amps=63)):
        trace, _, _ = run(feed)
        for s in trace:
            loads = sum(v for k, v in s.region_watts.items() if k.startswith("load-"))
            assert loads == pytest.approx(s.phase_a_w + s.phase_b_w + s.phase_c_w, abs=0.5)
            assert s.pdu_input_w == pytest.approx(loads, abs=0.5)


def test_a_feed_breaker_alone_changes_no_number():
    base = Scenario(config=HEAVY_PHASE, duration_s=300, events=[
        SimEvent(at_s=60, action="utility-fail")])
    with_feed = base.model_copy(update={"config": HEAVY_PHASE.model_copy(
        update={"feed_breaker": FeedBreaker()})})
    a, b = simulate(base)[0], simulate(with_feed)[0]
    for x, y in zip(a, b, strict=True):
        d = y.model_dump()
        assert d.pop("feed_open") == []
        assert d == x.model_dump()


def test_defaults_leave_the_wire():
    body = TestClient(api).get("/api/simulate").json()
    assert "coordination" not in body["summary"]
    assert not {"faultAmps", "branchTrip", "feedTrip", "selective", "feedOpen"} & set(body["trace"][0])
    cfg = Scenario().model_dump(by_alias=True)["config"]
    assert not {"feedBreaker", "branchCurve", "sourceOhm", "whipLengthM", "whipMm2"} & set(cfg)


def test_validation_names_the_limit_and_the_estimates():
    g = {x.id: x for x in GUIDED_SCENARIOS}
    rules = {v.rule_id: v for v in validate(g["short-in-a-cord"].scenario)}
    assert rules["selectivity"].level == "warning"
    assert "selective only below 160 A" in rules["selectivity"].message
    assert "(estimates)" in rules["selectivity"].message
    assert "inverter" in rules["fault-source"].message
    assert "no maker's selectivity table" in rules["selectivity"].source
    rules = {v.rule_id: v for v in validate(g["selective-feed"].scenario)}
    assert rules["selectivity"].level == "ok"
    assert not [v for v in validate(Scenario()) if v.rule_id in ("selectivity", "fault-source")]
    bad = BALANCED.model_copy(update={"feed_breaker": FeedBreaker(amps=45)})
    assert any(v.rule_id == "feed-breaker" and v.level == "error"
               for v in validate(Scenario(config=bad)))


def test_the_guided_scenarios_show_both_outcomes():
    g = {x.id: x for x in GUIDED_SCENARIOS}
    dark = simulate(g["short-in-a-cord"].scenario)
    kept = simulate(g["selective-feed"].scenario)
    assert dark[0][-1].pdu_input_w == 0 and kept[0][-1].pdu_input_w == 1300
    assert dark[2].coordination.fault_amps == kept[2].coordination.fault_amps == 587.8
    # The narration's what-if: 0.32 ohm puts the fault inside the D63's band.
    assert co.trip(D63, co.fault_current(230, 0.32, 3, 2.5)) == "may"


# --- the frontend's saved cases (frontend/test/fixtures/coordination.json) ---

import json
import os
from pathlib import Path

FIXTURE = (Path(__file__).resolve().parents[2]
           / "frontend" / "test" / "fixtures" / "coordination.json")


def _fixture() -> dict:
    cases = {
        "c32": dict(feed=FeedBreaker(curve="C", amps=32)),
        "d63": dict(feed=FeedBreaker(curve="D", amps=63)),
        "d32": dict(feed=FeedBreaker(curve="D", amps=32)),
        "none": dict(feed=None),
        "weak": dict(feed=FeedBreaker(curve="C", amps=32), source_ohm=2.0,
                     whip_length_m=50, whip_mm2=1.5),
    }
    out = {}
    for name, kw in cases.items():
        _, _, summary = run(**kw)
        out[name] = summary.coordination.model_dump(by_alias=True)
    return {"cases": out}


def test_the_saved_cases_are_what_the_engine_emits():
    text = json.dumps(_fixture(), sort_keys=True, separators=(",", ":")) + "\n"
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.write_text(text)
    assert FIXTURE.read_text() == text, (
        "frontend/test/fixtures/coordination.json is stale; rerun with REGEN_FIXTURES=1")
