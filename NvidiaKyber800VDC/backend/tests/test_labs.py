"""Graded labs (docs/LAB_PATTERN.md, future_enhancements/27): the shared
invariants, the reader's-scenario trace behind ``POST /api/powerpath``, and
the arithmetic each lab's lesson depends on staying true."""

from __future__ import annotations

import itertools

from fastapi.testclient import TestClient

import app.labs as labs_module
import app.presets as presets_module
from app.anatomy import ANATOMY
from app.engine import (
    RATED_BUSBAR_WATTS,
    STAGES_800,
    busbar_amps,
    busbar_copper_kg,
    ledger,
    points_spent,
    scenario_ledger,
    scenario_stages,
    scenario_summary,
    simulate,
    simulate_scenario,
)
from app.labs import (
    GAMING_ATTEMPTS,
    LABS,
    REFERENCE_SOLUTIONS,
    grade_scenario,
    measure,
)
from app.leveling import registry
from app.main import app as api
from app.models import Scenario
from app.presets import EXPLAINS
from twinkit.labs import PASS_FLOOR, Lab, grade
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_lab_invariants,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

CLIENT = TestClient(api)
PHASE_ORDER = [
    "off", "grid", "rectify", "protect", "busway", "rack", "stepdown",
    "load", "steady",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

GRID = [
    Scenario(
        bus_volts=v, busbar_watts=w, rectifier_permille=r,
        busway_permille=b, dcdc_permille=d, vrm_permille=m,
    )
    for v, w, (r, b), (d, m) in itertools.product(
        (48, 54, 333, 800), (0, 1, 299_999, 1_000_000),
        ((950, 980), (985, 995), (995, 999)),
        ((950, 880), (975, 920), (990, 950)),
    )
]


def _metrics(sc: Scenario) -> dict[str, float]:
    return measure(sc, simulate_scenario(sc), scenario_summary(sc))


def _failed(lab_id: str, sc: Scenario) -> list[str]:
    return [c.id for c in grade_scenario(lab_id, sc).criteria if not c.passed]


# --- the shared invariants ---------------------------------------------------


def test_lab_invariants():
    assert_lab_invariants(
        LABS,
        grade_scenario,
        REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS],
        registry=registry(),
        parse_start=Scenario.model_validate,
        gaming_attempts=GAMING_ATTEMPTS,
        module=labs_module,
    )


def test_there_are_three_labs_of_rising_difficulty():
    assert [lab.difficulty for lab in LABS] == [1, 2, 3]


def test_equations_are_the_explain_entries_verbatim():
    by_id = {e.id: e.equation for e in EXPLAINS}
    for lab in LABS:
        for c in lab.criteria:
            assert c.equation == by_id[c.explain_id], (lab.id, c.id)
        assert lab.objective.equation == by_id[lab.objective.explain_id]


def test_the_presets_module_is_pure():
    assert_engine_is_pure(presets_module)


def test_every_lab_has_a_zero_load_gaming_attempt():
    for lab in LABS:
        assert "zero load" in GAMING_ATTEMPTS[lab.id], lab.id


def test_every_metric_a_lab_names_is_measured():
    m = _metrics(Scenario())
    for lab in LABS:
        for c in lab.criteria:
            assert c.metric in m, (lab.id, c.id, c.metric)
        assert lab.objective.metric in m


# --- the reader's-scenario trace ---------------------------------------------


def test_the_default_scenario_is_the_energisation_trace():
    """``Scenario()`` runs the same ledger on the same path: every number
    of every step agrees with ``simulate()``; only the words differ."""
    assert scenario_stages(Scenario())[2] == STAGES_800[2]
    for happy, run in zip(simulate(), simulate_scenario(Scenario()), strict=True):
        a, b = happy.model_dump(), run.model_dump()
        for key in a:
            if key not in ("label", "description"):
                assert a[key] == b[key], (happy.phase, key)


def test_scenario_traces_hold_the_trace_invariants():
    assert_trace_invariants(simulate_scenario(Scenario()), PROFILE)
    assert_deterministic(lambda: simulate_scenario(Scenario(bus_volts=54)))
    for sc in GRID:
        assert_trace_invariants(simulate_scenario(sc), PROFILE)


def test_the_ledger_closes_exactly_for_every_scenario():
    for sc in GRID:
        for s in simulate_scenario(sc):
            assert s.grid_watts == s.delivered_watts + s.loss_watts, sc
            rows = scenario_ledger(sc, s.busbar_watts)
            assert rows[0].in_watts == s.grid_watts
            assert rows[-1].out_watts == s.delivered_watts
            for row, nxt in zip(rows, rows[1:]):
                assert row.in_watts == row.out_watts + row.loss_watts
                assert row.out_watts == nxt.in_watts
        assert scenario_summary(sc).ledger_gap_watts == 0
        assert _metrics(sc)["ledgerGapWatts"] == 0


def test_the_structural_counters_do_not_depend_on_the_inputs():
    for sc in GRID:
        for s in simulate_scenario(sc):
            assert (s.conversion_stages, s.in_rack_ac_dc_conversions) == (3, 0)
            assert (s.cf_conversion_stages, s.cf_in_rack_ac_dc_conversions) == (5, 1)


def test_scenario_prose_carries_no_number():
    """Prose is keyed to the phase: the same words must be true whatever
    was configured, so a description may not quote a figure."""
    a = simulate_scenario(Scenario())
    b = simulate_scenario(Scenario(bus_volts=54, busbar_watts=5, vrm_permille=950))
    assert [(s.label, s.description) for s in a] == [(s.label, s.description) for s in b]
    shown = {s.description for s in a}
    for variants in registry().values():
        if variants[3] in shown:
            for text in variants.values():
                clean = text.replace("I²R", "")
                assert not any(ch.isdigit() for ch in clean), text
    for s in a:
        assert not any(ch.isdigit() for ch in s.label), s.label


# --- work -----------------------------------------------------------------------


def test_work_is_zero_at_idle_and_scales_with_the_load():
    idle = _metrics(Scenario(busbar_watts=0))
    assert idle["deliveredKw"] == 0 and idle["gridKw"] == 0
    half, full = _metrics(Scenario(busbar_watts=500_000)), _metrics(Scenario())
    assert 0 < half["deliveredKw"] < full["deliveredKw"]


def test_points_count_only_what_was_added():
    assert points_spent(Scenario()) == 0
    assert points_spent(Scenario(vrm_permille=930, rectifier_permille=950)) == 10
    m = _metrics(Scenario(rectifier_permille=990, dcdc_permille=980, vrm_permille=921))
    assert (m["pointsSpent"], m["upstreamPoints"], m["downstreamPoints"]) == (11, 5, 6)


# --- each lab's lesson stays true in the engine ------------------------------


def test_lab_one_turns_on_current_and_copper_falling_with_voltage():
    lab = "fewer-amps-less-copper"
    assert busbar_amps(RATED_BUSBAR_WATTS, 800) * 800 == busbar_amps(RATED_BUSBAR_WATTS, 54) * 54
    assert busbar_copper_kg(54) > 14 * busbar_copper_kg(800)
    # Part load lowers the current and saves no copper.
    light = _metrics(Scenario(bus_volts=54, busbar_watts=100_000))
    assert light["busbarAmps"] < 2000 and light["copperKg"] == _metrics(Scenario(bus_volts=54))["copperKg"]
    just, ref = grade_scenario(lab, Scenario(bus_volts=500)), grade_scenario(lab, REFERENCE_SOLUTIONS[lab])
    assert just.passed and just.score < ref.score == 100
    assert _failed(lab, Scenario(bus_volts=800, vrm_permille=930)) == ["points-budget"]


def test_lab_two_turns_on_the_megawatt_being_pinned_at_the_busbar():
    lab = "spend-the-points"
    base = scenario_summary(Scenario())
    up = scenario_summary(Scenario(rectifier_permille=995, busway_permille=999))
    down = scenario_summary(Scenario(dcdc_permille=985, vrm_permille=925))
    # Upstream points move the grid draw only; downstream points move delivered only.
    assert up.delivered_watts == base.delivered_watts and up.grid_watts < base.grid_watts
    assert down.grid_watts == base.grid_watts and down.delivered_watts > base.delivered_watts
    # A point is worth more on the less efficient of the two downstream stages.
    on_vrm = scenario_summary(Scenario(vrm_permille=930)).delivered_watts
    on_dcdc = scenario_summary(Scenario(dcdc_permille=985)).delivered_watts
    assert on_vrm > on_dcdc
    assert _failed(lab, Scenario(dcdc_permille=985)) == ["work"]
    floor_only = grade_scenario(lab, Scenario(vrm_permille=935))
    assert floor_only.passed and floor_only.score == PASS_FLOOR
    assert grade_scenario(lab, REFERENCE_SOLUTIONS[lab]).score == 100


def test_lab_three_cannot_be_passed_at_the_rated_megawatt():
    lab = "a-capped-grid-feed"
    best = Scenario(bus_volts=800, rectifier_permille=995, busway_permille=999)
    # Even every upstream point allowed leaves the megawatt above the cap.
    assert scenario_summary(best).grid_watts > 1_000_000
    assert "grid-cap" in _failed(lab, best.model_copy(update={"vrm_permille": 921}))
    # Turning the rack down to fit, with nothing spent, misses the floor.
    assert _failed(lab, Scenario(bus_volts=800, busbar_watts=980_000)) == ["work"]
    # The copper limit is the voltage's doing, not the load's.
    assert "copper-limit" in _failed(lab, Scenario(bus_volts=400, busbar_watts=980_000, vrm_permille=940))
    assert grade_scenario(lab, REFERENCE_SOLUTIONS[lab]).score == 100


# --- the wire ------------------------------------------------------------------


def test_grading_a_lab_needs_only_data():
    for lab in LABS:
        again = Lab.model_validate_json(lab.model_dump_json(by_alias=True))
        m = _metrics(REFERENCE_SOLUTIONS[lab.id])
        assert grade(again, m).model_dump() == grade(lab, m).model_dump()


def test_the_api_lists_labs_and_grades_them():
    listed = CLIENT.get("/api/labs").json()
    assert [l["id"] for l in listed] == [lab.id for lab in LABS]
    for lab in listed:
        start = CLIENT.post(f"/api/labs/{lab['id']}/grade", json=lab["start"]).json()
        assert start["passed"] is False and start["score"] < PASS_FLOOR
    assert CLIENT.post("/api/labs/nope/grade", json={}).status_code == 404
    assert CLIENT.post(
        "/api/labs/spend-the-points/grade", json={"busVolts": 801}
    ).status_code == 422


def test_no_solution_is_served():
    listed = CLIENT.get("/api/labs").json()
    assert "reference" not in CLIENT.get("/api/labs").text.lower()
    # A lab's start is never its own answer. (Lab two starts on the default
    # path, which is where lab one ends, so the check is per lab.)
    for served, lab in zip(listed, LABS):
        assert served["start"] != REFERENCE_SOLUTIONS[lab.id].model_dump(by_alias=True)
        assert set(served) == {
            "id", "title", "difficulty", "goal", "criteria", "objective", "hints", "start",
        }


def test_lab_prose_changes_with_the_level_and_numbers_do_not():
    by_level = {lv: CLIENT.get(f"/api/labs?level={lv}").json() for lv in (1, 3, 5)}
    for i, lab in enumerate(LABS):
        texts = {by_level[lv][i]["goal"]["statement"] for lv in (1, 3, 5)}
        assert len(texts) == 3, lab.id
        for lv in (1, 5):
            for a, b in zip(by_level[3][i]["criteria"], by_level[lv][i]["criteria"]):
                assert (a["threshold"], a["op"], a["metric"]) == (b["threshold"], b["op"], b["metric"])


def test_post_powerpath_runs_the_readers_scenario():
    start = LABS[0].start
    body = CLIENT.post("/api/powerpath", json=start).json()
    assert body["inputs"] == start
    last = body["trace"][-1]
    assert last["busVolts"] == 54 and last["busbarAmps"] == last["cfBusbarAmps"]
    assert body["summary"]["gridWatts"] == last["gridWatts"] == body["ledger"][0]["inWatts"]
    assert body["ledger"][2]["fromLabel"] == "54 V DC"
    assert body["arithmetic"]["busVolts"] == 54
    labels = [l for c in body["viz"]["charts"] for l in c["labels"]]
    assert "busbar current at 54 V, your path" in labels
    assert not any("800" in l for l in labels)
    assert_viz(body)
    for sc in (Scenario(busbar_watts=0), REFERENCE_SOLUTIONS["a-capped-grid-feed"]):
        assert_viz(CLIENT.post("/api/powerpath", json=sc.model_dump(by_alias=True)).json())
    plain = CLIENT.post("/api/powerpath", json={}).json()
    happy = CLIENT.get("/api/powerpath").json()
    assert plain["ledger"] == happy["ledger"] and plain["cfLedger"] == happy["cfLedger"]
    assert CLIENT.post("/api/powerpath", json={"vrmPermille": 999}).status_code == 422
    novice = CLIENT.post("/api/powerpath?level=1", json={}).json()
    assert novice["trace"][0]["description"] != plain["trace"][0]["description"]


def test_explain_entries_are_served_at_every_level():
    ids = [e.id for e in EXPLAINS]
    for lv in (1, 3, 5):
        assert [e["id"] for e in CLIENT.get(f"/api/explain?level={lv}").json()] == ids
