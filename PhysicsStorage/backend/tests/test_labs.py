"""Graded labs (docs/LAB_PATTERN.md): the shared invariants plus this app's
own checks — the work metric, the API surface, and the specific physics each
lab's 'aha' depends on staying true."""

from __future__ import annotations

import app.labs as labs_module
import app.presets  # noqa: F401  (registers the Explain prose)
from app.engine import simulate
from app.labs import (
    GAMING_ATTEMPTS,
    LABS,
    LABS_BY_ID,
    REFERENCE_SOLUTIONS,
    grade_scenario,
    measure,
)
from app.leveling import leveled, registry
from app.models import Scenario, SimEvent
from app.presets import EXPLAINS, OLTP, POWERSTORE_2
from app.validation import validate
from twinkit.labs import PASS_FLOOR, Lab, grade
from twinkit.testing import assert_lab_invariants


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


def test_there_are_four_labs_of_rising_difficulty():
    assert [lab.id for lab in LABS] == [
        "size-for-the-survivor", "burst-fits-the-pipe",
        "same-load-fuller-array", "win-the-rebuild-race",
    ]
    assert [lab.difficulty for lab in LABS] == [1, 2, 2, 3]


def test_equations_are_the_explain_entries_verbatim():
    by_id = {e.id: e.equation for e in EXPLAINS}
    for lab in LABS:
        for c in lab.criteria:
            assert c.equation == by_id[c.explain_id], (lab.id, c.id)
        assert lab.objective.equation == by_id[lab.objective.explain_id]


def _metrics(scenario: Scenario) -> dict[str, float]:
    trace, _log, summary = simulate(scenario)
    return measure(scenario, trace, summary, validate(scenario))


def _oltp(k: int):
    return OLTP.model_copy(update={"iops_demand_k": k})


def test_work_is_zero_at_idle_and_scales_with_load():
    idle = _metrics(Scenario(config=POWERSTORE_2, workload=_oltp(0), duration_h=24))
    half = _metrics(Scenario(config=POWERSTORE_2, workload=_oltp(200), duration_h=24))
    full = _metrics(Scenario(config=POWERSTORE_2, workload=_oltp(400), duration_h=24))
    assert idle["workIopsK"] == 0 and idle["minDeliveredIopsK"] == 0
    assert 0 < half["workIopsK"] < full["workIopsK"]


def test_work_cannot_exceed_the_ceiling():
    """Cranking demand past capacity buys nothing: delivered clamps."""
    over = _metrics(Scenario(config=POWERSTORE_2, workload=_oltp(4000), duration_h=24))
    assert over["workIopsK"] == 800


def test_an_array_that_lost_data_stops_earning_work():
    lost = Scenario.model_validate(LABS_BY_ID["win-the-rebuild-race"].start)
    m = _metrics(lost)
    assert m["dataSurvived"] == 0
    assert m["minDeliveredIopsK"] == 0
    # 160k for 30 of 73 hours, nothing after.
    assert m["workIopsK"] < 80


def test_every_metric_a_lab_names_is_measured():
    m = _metrics(Scenario(duration_h=6))
    for lab in LABS:
        for c in lab.criteria:
            assert c.metric in m, (lab.id, c.id, c.metric)
        assert lab.objective.metric in m


def test_lab_one_turns_on_the_burst_landing_on_the_survivor():
    """Four appliances at 280k pass; at 300k the ONLY failing line is the knee,
    and it fails in the burst on the halved ceiling (82.5%), not before."""
    ref = REFERENCE_SOLUTIONS["size-for-the-survivor"]
    assert grade_scenario("size-for-the-survivor", ref).passed
    greedy = ref.model_copy(update={"workload": _oltp(300)})
    out = grade_scenario("size-for-the-survivor", greedy)
    assert [c.id for c in out.criteria if not c.passed] == ["below-knee"]
    trace, _, _ = simulate(greedy)
    assert trace[23].utilization_pct < 20 and trace[25].utilization_pct < 40
    assert trace[50].utilization_pct == 82.5


def test_lab_two_turns_on_sync_being_infeasible_and_async_being_a_pipe():
    ref = REFERENCE_SOLUTIONS["burst-fits-the-pipe"]
    assert grade_scenario("burst-fits-the-pipe", ref).passed
    # Sync at the reference demand fails on latency alone: physics, not sizing.
    sync = ref.model_copy(update={
        "config": ref.config.model_copy(update={"srdf": "sync", "units": 8})})
    out = grade_scenario("burst-fits-the-pipe", sync)
    assert [c.id for c in out.criteria if not c.passed] == ["p99"]
    # Async one slider step higher fails on RPO alone.
    hot = ref.model_copy(update={"workload": _oltp(380)})
    out = grade_scenario("burst-fits-the-pipe", hot)
    assert [c.id for c in out.criteria if not c.passed] == ["rpo"]


def test_lab_three_turns_on_the_inversion():
    """Same raw capacity, different shape: thin nodes win the race, fat nodes
    lose the data. Brute force (sixty fat nodes) survives but earns no
    objective marks."""
    ref = REFERENCE_SOLUTIONS["win-the-rebuild-race"]
    good = grade_scenario("win-the-rebuild-race", ref)
    assert good.passed and good.metrics["rebuildHours"] <= 7
    start = Scenario.model_validate(LABS_BY_ID["win-the-rebuild-race"].start)
    assert start.config.units * start.config.drives_per_unit * start.config.drive_tb \
        > ref.config.units * ref.config.drives_per_unit * ref.config.drive_tb
    assert not grade_scenario("win-the-rebuild-race", start).metrics["dataSurvived"]
    brute = start.model_copy(update={
        "config": start.config.model_copy(update={"units": 60})})
    out = grade_scenario("win-the-rebuild-race", brute)
    assert out.passed and out.score == PASS_FLOOR


def test_the_second_failure_must_really_race_the_rebuild():
    ref = REFERENCE_SOLUTIONS["win-the-rebuild-race"]
    late = ref.model_copy(update={"events": [
        SimEvent(at_h=24, action="fail-node"), SimEvent(at_h=31, action="fail-drive")]})
    out = grade_scenario("win-the-rebuild-race", late)
    assert [c.id for c in out.criteria if not c.passed] == ["second-failure"]


def test_score_agrees_with_passed():
    for lab in LABS:
        for scenario in [REFERENCE_SOLUTIONS[lab.id], *GAMING_ATTEMPTS[lab.id].values()]:
            r = grade_scenario(lab.id, scenario)
            assert (r.score >= PASS_FLOOR) == r.passed


def test_grading_a_lab_needs_only_data():
    """The static-hosting contract: a Lab round-tripped through JSON plus a
    metrics dict is everything grade() needs."""
    for lab in LABS:
        rebuilt = Lab.model_validate(lab.model_dump(by_alias=True))
        m = _metrics(REFERENCE_SOLUTIONS[lab.id])
        assert grade(rebuilt, m).model_dump() == grade(lab, m).model_dump()


def test_lab_prose_is_levelled_end_to_end():
    for lab in LABS:
        novice, expert = leveled(lab, 1), leveled(lab, 5)
        assert novice.goal.statement != lab.goal.statement != expert.goal.statement
        assert len(novice.hints[0]) > len(expert.hints[0])
        # Numbers do not change with the reading level.
        assert [c.threshold for c in novice.criteria] == [c.threshold for c in lab.criteria]


def test_grading_works_through_the_static_dispatcher():
    """The hosted site grades in the browser: Pyodide calls this dispatcher
    with the same path, query and body the dev server would receive."""
    from twinkit.static_dispatch import dispatch

    from app.main import app

    ref = REFERENCE_SOLUTIONS["burst-fits-the-pipe"]
    status, out = dispatch(app, "POST", "/api/labs/burst-fits-the-pipe/grade",
                           {"level": "1"}, ref.model_dump(by_alias=True))
    assert status == 200 and out["passed"] and out["score"] >= PASS_FLOOR
    status, _ = dispatch(app, "POST", "/api/labs/nope/grade", {},
                         ref.model_dump(by_alias=True))
    assert status == 404
    status, listing = dispatch(app, "GET", "/api/labs", {"level": "5"})
    assert status == 200 and [x["id"] for x in listing] == [lab.id for lab in LABS]


def test_api_serves_labs_and_grades_without_leaking_solutions():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    listing = client.get("/api/labs?level=1")
    assert listing.status_code == 200
    body = listing.json()
    assert [x["id"] for x in body] == [lab.id for lab in LABS]
    assert "reference" not in listing.text.lower()
    for served, lab in zip(body, LABS):
        assert served["start"] != REFERENCE_SOLUTIONS[lab.id].model_dump(by_alias=True)

    ref = REFERENCE_SOLUTIONS["win-the-rebuild-race"].model_dump(by_alias=True)
    graded = client.post("/api/labs/win-the-rebuild-race/grade?level=5", json=ref)
    assert graded.status_code == 200
    out = graded.json()
    assert out["passed"] and out["score"] >= PASS_FLOOR
    assert all("measured" in c and "explainId" in c for c in out["criteria"])

    assert client.post("/api/labs/nope/grade", json=ref).status_code == 404


def test_the_fuller_array_lab_turns_on_fill_moving_the_ceiling():
    """Same demand all run. 50 TB/day ends 84.65% used at 77.9% utilization and
    passes; 51 ends 86.34% used at 80.3%, and the ONLY failing line is the
    knee. Stopping at the 90% or 95% capacity alert fails the same way."""
    lid = "same-load-fuller-array"
    ref = REFERENCE_SOLUTIONS[lid]
    good = grade_scenario(lid, ref)
    assert good.passed and good.score == 100
    assert good.metrics["finalUsedPct"] == 84.65
    assert good.metrics["peakUtilizationPct"] == 77.9
    assert good.metrics["workIopsK"] == good.metrics["minDeliveredIopsK"] == 480

    def with_ingest(tb_day: float) -> Scenario:
        return ref.model_copy(update={
            "workload": ref.workload.model_copy(update={"ingest_tb_day": tb_day})})

    over = grade_scenario(lid, with_ingest(51))
    assert [c.id for c in over.criteria if not c.passed] == ["below-knee"]
    assert over.metrics["finalUsedPct"] == 86.34
    assert over.metrics["peakUtilizationPct"] == 80.3
    for name in ("fill to the 90% alert", "fill to the 95% alert"):
        out = grade_scenario(lid, GAMING_ATTEMPTS[lid][name])
        assert [c.id for c in out.criteria if not c.passed] == ["below-knee"], name
    # A cautious run passes but earns less: the objective is how full you got.
    timid = grade_scenario(lid, with_ingest(40))
    assert timid.passed and PASS_FLOOR < timid.score < 85
    # The load never changed: the start saturates on fill alone.
    start = Scenario.model_validate(LABS_BY_ID[lid].start)
    trace, _, summary = simulate(start)
    assert {s.iops_demand_k for s in trace} == {480.0}
    assert trace[0].utilization_pct < 60 and summary.hours_saturated > 0


def test_the_fuller_array_lab_cannot_be_bought_or_switched_off():
    lid = "same-load-fuller-array"
    expected = {
        "flash model off": ["flash-model"],
        "HDD pool has no flash to model": ["flash-model"],
        "half the flash held back as spare": ["overprovision"],
        "four appliances": ["same-array"],
        "appliances added mid-run": ["same-array"],
        "switch to PowerMax": ["same-array"],
        "all-read workload": ["write-share"],
        "short run": ["full-run"],
    }
    for name, failing in expected.items():
        out = grade_scenario(lid, GAMING_ATTEMPTS[lid][name])
        assert [c.id for c in out.criteria if not c.passed] == failing, name


def test_flash_metrics_are_neutral_when_the_model_is_off():
    m = _metrics(Scenario(config=POWERSTORE_2, workload=_oltp(200), duration_h=24))
    assert m["flashModelApplied"] == 0 and m["peakWriteAmplification"] == 1
    assert m["minCeilingFactor"] == 1 and m["finalWearPct"] == 0
    assert m["overprovisionPct"] == 10 and m["powerstoreAppliances"] == 2
