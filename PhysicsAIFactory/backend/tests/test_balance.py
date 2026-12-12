"""The balancer (DCI-009): acceptance checks from the spec, the checkpoint
arithmetic against hand calculations and a brute-force scan, limiting
cases, and the HTTP edge. MODEL.md holds the derivation these test."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

import app.balance as balance_module
import app.balance_copy as copy_module
from app.balance import (
    INTERVAL_RANGE_MIN,
    MIN_GAIN,
    balance,
    best_whole_minute,
    checkpoint_write_h,
    cluster_mtbf_h,
    expected_waste,
    measure,
    refined_interval_min,
    with_knobs,
)
from app.balance_copy import narrate
from app.engine import simulate
from app.labs import LABS
from app.main import app
from app.models import (
    BalanceBudget,
    ComputeBlock,
    DataBlock,
    FabricBlock,
    FacilityBlock,
    FactoryConfig,
    ResilienceBlock,
    Scenario,
    TrainingJob,
)
from app.presets import FACTORY, FRONTIER_LLM, MEGA, MOE, PILOT, STARVED, VISION
from app.validation import optimal_checkpoint_min, validate
from twinkit.testing import assert_engine_is_pure

CONFIGS = {"pilot": PILOT, "factory": FACTORY, "starved": STARVED, "mega": MEGA}
JOBS = {"frontier-llm": FRONTIER_LLM, "moe": MOE, "vision": VISION}
# Sixteen racks behind a megawatt: the build cannot run flat out.
OVER_POWER = FACTORY.model_copy(update={
    "compute": ComputeBlock(racks=16),
    "data": DataBlock(storage_gbps=1728),
    "facility": FacilityBlock(mw_budget=1.0),
})
OVERSUBSCRIBED = FACTORY.model_copy(update={
    "fabric": FabricBlock(oversubscription=2.5),
    "resilience": ResilienceBlock(checkpoint_interval_min=480),
})

_CACHE: dict = {}


def run(config_id: str, job_id: str):
    key = (config_id, job_id)
    if key not in _CACHE:
        _CACHE[key] = balance(CONFIGS[config_id], JOBS[job_id])
    return _CACHE[key]


PAIRS = [(c, j) for c in CONFIGS for j in JOBS]


# --- Purity and determinism ----------------------------------------------------

def test_the_balancer_and_its_copy_are_pure():
    assert_engine_is_pure(balance_module)
    assert_engine_is_pure(copy_module)


def test_the_same_request_gives_the_same_result():
    a = balance(STARVED, FRONTIER_LLM)
    b = balance(STARVED, FRONTIER_LLM)
    assert a.model_dump() == b.model_dump()
    assert narrate(a, 1).model_dump() == narrate(b, 1).model_dump()


def test_the_balancer_does_not_change_what_it_was_given():
    before = STARVED.model_dump()
    balance(STARVED, FRONTIER_LLM, budget=BalanceBudget(mw=2.0))
    assert STARVED.model_dump() == before


# --- The spec's acceptance checks ------------------------------------------------

@pytest.mark.parametrize("config_id,job_id", PAIRS)
def test_the_result_passes_validation_and_never_exceeds_the_budget(config_id, job_id):
    r = run(config_id, job_id)
    assert r.status in ("balanced", "already-balanced")
    scenario = Scenario(config=r.final_config, job=JOBS[job_id], duration_h=720)
    assert all(v.level != "error" for v in validate(scenario))
    trace, _, summary = simulate(scenario)
    budget = r.final_config.facility.mw_budget
    assert budget == CONFIGS[config_id].facility.mw_budget
    assert summary.power_capped_hours == 0
    assert max(s.facility_mw for s in trace) <= budget + 5e-4
    assert r.final.feasible
    # The model's own field bounds still hold on what is handed back.
    FactoryConfig.model_validate(r.final_config.model_dump())


def test_from_the_starved_preset_the_first_step_raises_storage():
    r = run("starved", "frontier-llm")
    first = r.steps[0]
    assert first.knob == "storage" and first.direction == "up"
    assert first.constraint == "data"
    assert first.after.storage_gbps > first.before.storage_gbps == 400
    assert first.metrics.idle_data_pct < first.metrics_before.idle_data_pct
    # The starved GPUs end up fed.
    assert r.start.idle_data_pct > 70 and r.final.idle_data_pct == 0
    demand = r.final_knobs.racks * 72 * FRONTIER_LLM.data_gbps_per_gpu
    assert demand <= r.final_knobs.storage_gbps < demand + 2 * 108


@pytest.mark.parametrize("config_id,job_id", PAIRS)
def test_idle_is_no_worse_and_no_single_knob_neighbour_is_better(config_id, job_id):
    r = run(config_id, job_id)
    assert r.final.idle_data_pct <= r.start.idle_data_pct
    assert r.final.tokens_b >= r.start.tokens_b * (1 - 0.01)  # the checkpoint step, see below
    assert r.locally_optimal
    one_step = [a for a in r.neighbours if a.size == "one-increment"]
    assert {(a.knob, a.direction) for a in one_step} == {
        (k, d) for k in ("storage", "fabric", "racks") for d in ("up", "down")
    }
    assert not any(a.verdict in ("better", "taken") for a in r.neighbours)
    # Re-derive every neighbour independently of the search's own cache and
    # check the claim itself: none keeps the tokens, stays feasible and saves
    # MIN_GAIN.
    job = JOBS[job_id]
    for a in r.neighbours:
        if a.knobs is None:
            continue
        m = measure(with_knobs(r.final_config, a.knobs), job, 720)
        assert m.usd_per_mtok == pytest.approx(a.usd_per_mtok)
        better = (
            m.feasible
            and m.tokens_b >= r.final.tokens_b
            and m.idle_data_pct <= r.final.idle_data_pct + 0.05
            and m.usd_per_mtok <= r.final.usd_per_mtok * (1 - MIN_GAIN)
        )
        assert not better, (a.knob, a.direction, a.size)


@pytest.mark.parametrize("config_id,job_id", PAIRS)
def test_the_checkpoint_interval_lands_within_20_percent_of_young_daly(config_id, job_id):
    r = run(config_id, job_id)
    seed = optimal_checkpoint_min(
        Scenario(config=r.final_config, job=JOBS[job_id], duration_h=720))
    chosen = r.final_knobs.checkpoint_interval_min
    assert r.checkpoint.young_daly_min == pytest.approx(seed, abs=1e-3)
    assert r.checkpoint.chosen_min == chosen
    if r.checkpoint.bound is None:
        assert abs(chosen - seed) <= 0.2 * seed
        assert r.checkpoint.within_20_pct
    else:
        # The one preset pair where the optimum (about 4 min: 64 racks, the
        # vision job) is under the model's 5-minute floor. The balancer stops
        # at the floor and says so instead of claiming the band.
        assert (config_id, job_id) == ("mega", "vision")
        assert r.checkpoint.bound == "min" and chosen == 5 and seed < 5
        assert r.checkpoint.within_20_pct == (abs(chosen - seed) <= 0.2 * seed)
        assert "5" in narrate(r, 3).checkpoint.note and "clips" in narrate(r, 3).checkpoint.note
    assert r.checkpoint.waste_chosen_pct <= r.checkpoint.waste_start_pct + 1e-9


def test_every_trace_scored_step_keeps_the_tokens_and_cuts_the_cost():
    for config, job in [(STARVED, FRONTIER_LLM), (OVERSUBSCRIBED, FRONTIER_LLM),
                        (OVER_POWER, FRONTIER_LLM), (FACTORY, VISION)]:
        r = balance(config, job)
        for s in r.steps:
            assert s.before == (r.start_knobs if s.index == 0 else r.steps[s.index - 1].after)
            changed = [f for f in ("racks", "storage_gbps", "oversubscription",
                                   "checkpoint_interval_min")
                       if getattr(s.before, f) != getattr(s.after, f)]
            assert len(changed) == 1, "a step moves one knob"
            if s.knob == "checkpoint" or s.forced:
                continue
            assert s.metrics.tokens_b >= s.metrics_before.tokens_b
            assert s.gain_pct >= 100 * MIN_GAIN - 1e-9
            assert [a.verdict for a in s.alternatives].count("taken") == 1


# --- The answer moves: fabric, power ------------------------------------------------

def test_an_oversubscribed_fabric_is_named_and_brought_to_one_to_one():
    r = balance(OVERSUBSCRIBED, FRONTIER_LLM)
    fabric_steps = [s for s in r.steps if s.knob == "fabric"]
    assert [s.after.oversubscription for s in fabric_steps] == [2.0, 1.5, 1.0]
    assert all(s.constraint == "fabric" for s in fabric_steps)
    assert r.steps[-1].knob == "checkpoint" and r.steps[-1].constraint == "failures"
    # 480 min against an optimum near half an hour: here the trace itself
    # shows the checkpoint step paying (rollbacks of whole hours are visible).
    assert r.steps[-1].gain_pct > 1.0


def test_over_the_power_budget_racks_are_shed_until_the_build_fits():
    r = balance(OVER_POWER, FRONTIER_LLM)
    assert not r.start.feasible and r.start.power_capped_hours > 0
    assert r.status == "balanced" and r.final.feasible
    assert r.final_knobs.racks < 16
    assert r.steps[0].knob == "racks" and r.steps[0].constraint == "power"
    # Since the cap acts through the clock (DCI-084) a capped rack still
    # earns tokens, so shedding one is taken only to fit the budget (forced)
    # and is paid for in tokens; what it buys is a lower $/Mtok.
    rack_steps = [s for s in r.steps if s.knob == "racks"]
    assert all(s.forced for s in rack_steps)
    assert all(s.metrics.tokens_b < s.metrics_before.tokens_b for s in rack_steps)
    assert all(s.metrics.usd_per_mtok < s.metrics_before.usd_per_mtok for s in rack_steps)
    assert r.final.usd_per_mtok < r.start.usd_per_mtok
    assert r.final.power_capped_hours == 0
    # The figures MODEL.md quotes.
    assert (round(r.start.tokens_b, 1), round(r.final.tokens_b, 1)) == (379.9, 266.5)
    assert (round(r.start.usd_per_mtok, 2), round(r.final.usd_per_mtok, 2)) == (2.73, 2.26)


def test_under_the_linear_cap_shedding_capped_racks_loses_no_tokens():
    """The pre-DCI-084 assertions, which still hold when the build asks for
    the linear cap: capped GPUs drew idle watts and earned nothing for them."""
    linear = OVER_POWER.model_copy(update={
        "facility": FacilityBlock(mw_budget=1.0, cap_mode="utilization")})
    r = balance(linear, FRONTIER_LLM)
    assert not r.start.feasible and r.start.power_capped_hours > 0
    assert r.status == "balanced" and r.final.feasible
    assert r.final_knobs.racks < 16
    assert r.steps[0].knob == "racks" and r.steps[0].constraint == "power"
    assert r.steps[0].metrics.tokens_b >= r.steps[0].metrics_before.tokens_b
    assert r.final.tokens_b > r.start.tokens_b
    assert r.final.power_capped_hours == 0


def test_a_tighter_budget_argument_overrides_the_builds_own():
    loose = balance(FACTORY, FRONTIER_LLM)
    tight = balance(FACTORY, FRONTIER_LLM, budget=BalanceBudget(mw=0.6))
    assert loose.final_knobs.racks == 8
    assert tight.final_config.facility.mw_budget == 0.6
    assert tight.final_knobs.racks < 8 and tight.final.peak_facility_mw <= 0.6 + 5e-4


def test_when_one_rack_cannot_be_powered_nothing_is_returned():
    r = balance(PILOT, FRONTIER_LLM, budget=BalanceBudget(mw=0.1))
    assert r.status == "no-feasible-build"
    assert r.final_config is None and r.final is None and r.final_knobs is None
    assert not r.locally_optimal
    assert "0.1 MW" in narrate(r, 3).headline


def test_a_run_too_short_to_train_is_said_so():
    r = balance(FACTORY, FRONTIER_LLM, duration_h=48)
    assert r.status == "no-training-hours" and r.steps == []


def test_a_balanced_result_is_a_fixed_point():
    r = run("starved", "frontier-llm")
    again = balance(r.final_config, FRONTIER_LLM)
    assert again.status == "already-balanced"
    assert again.steps == [] and again.final_knobs == r.final_knobs


def test_the_cost_target_is_reported_not_chased():
    base = run("factory", "frontier-llm")
    cost = base.final.usd_per_mtok
    met = balance(FACTORY, FRONTIER_LLM, budget=BalanceBudget(usd_per_mtok=cost * 1.1))
    missed = balance(FACTORY, FRONTIER_LLM, budget=BalanceBudget(usd_per_mtok=cost * 0.5))
    assert base.cost_target_met is None
    assert met.cost_target_met is True and missed.cost_target_met is False
    assert met.final_knobs == missed.final_knobs == base.final_knobs
    assert "not met" in narrate(missed, 3).notes[0]


def test_an_unknown_objective_is_refused():
    with pytest.raises(ValueError):
        balance(FACTORY, FRONTIER_LLM, objective="most-gpus")


# --- Checkpoint arithmetic: hand calculations and limits --------------------------

def test_the_default_factory_by_hand():
    # 576 GPUs x 10 GB over 1,200 GB/s = 4.8 s per write; 50,000 h / 576 =
    # 86.8 h between failures. Young/Daly: sqrt(2 x 4.8 s x 86.8 h) = 28.87 min.
    t = checkpoint_write_h(FACTORY, FRONTIER_LLM)
    m = cluster_mtbf_h(FACTORY)
    assert t * 3600 == pytest.approx(4.8)
    assert m == pytest.approx(86.8056, abs=1e-4)
    seed = math.sqrt(2 * 4.8 / 3600 * 86.8056) * 60
    assert seed == pytest.approx(28.868, abs=1e-3)
    assert optimal_checkpoint_min(Scenario(config=FACTORY, job=FRONTIER_LLM)) == pytest.approx(seed, abs=1e-3)
    # The refinement subtracts the write time: 28.868 - 0.08 = 28.788 min.
    assert refined_interval_min(t, m) == pytest.approx(seed - 4.8 / 60, abs=1e-3)
    assert best_whole_minute(t, m) == (29, None)
    # Waste at 29 min: 4.8/(1740+4.8) + (1744.8 s)/(2 x 312,500 s) = 0.554%.
    assert expected_waste(29, t, m) == pytest.approx(4.8 / 1744.8 + 1744.8 / (2 * 312500), rel=1e-9)
    assert 100 * expected_waste(29, t, m) == pytest.approx(0.5543, abs=1e-4)


@pytest.mark.parametrize("t_s,mtbf_h", [
    (4.8, 86.8), (0.5, 3000.0), (267.0, 43.4), (40.0, 10.9), (3600.0, 100.0),
    (2.0, 0.5), (20000.0, 30.0),
])
def test_the_chosen_minute_is_the_brute_force_minimum(t_s, mtbf_h):
    t = t_s / 3600
    lo, hi = INTERVAL_RANGE_MIN
    brute = min(range(lo, hi + 1), key=lambda i: expected_waste(i, t, mtbf_h))
    chosen, bound = best_whole_minute(t, mtbf_h)
    assert expected_waste(chosen, t, mtbf_h) == pytest.approx(
        expected_waste(brute, t, mtbf_h), rel=1e-12)
    assert abs(chosen - brute) <= 1  # a flat minimum can tie two minutes
    exact = refined_interval_min(t, mtbf_h)
    assert bound == ("min" if exact < lo else "max" if exact > hi else None)


def test_the_waste_function_has_its_minimum_where_the_derivative_vanishes():
    t, m = 60 / 3600, 50.0
    exact = refined_interval_min(t, m)
    here = expected_waste(exact, t, m)
    assert expected_waste(exact * 0.9, t, m) > here < expected_waste(exact * 1.1, t, m)
    # At the minimum the two terms are equal: writing costs what rework costs.
    period_h = exact / 60 + t
    assert t / period_h == pytest.approx(period_h / (2 * m), rel=1e-9)
    # And the minimum value is sqrt(2t/M).
    assert here == pytest.approx(math.sqrt(2 * t / m), rel=1e-9)


def test_limits_of_the_checkpoint_arithmetic():
    m = 100.0
    # A free checkpoint: save constantly (the range floor).
    assert best_whole_minute(1e-12, m) == (5, "min")
    # No failures to speak of: save almost never (the range ceiling).
    assert best_whole_minute(60 / 3600, 1e9) == (1440, "max")
    # Slower storage or fewer failures both lengthen the interval.
    assert refined_interval_min(20 / 3600, m) > refined_interval_min(10 / 3600, m)
    assert refined_interval_min(10 / 3600, 2 * m) > refined_interval_min(10 / 3600, m)
    # The refinement tends to the Young/Daly seed as the write gets short.
    for t_s, tol in [(1.0, 0.01), (0.01, 0.001)]:
        t = t_s / 3600
        seed = math.sqrt(2 * t * m) * 60
        assert abs(refined_interval_min(t, m) - seed) / seed < tol
    # And it leaves the 20% band exactly when a write exceeds 8% of the MTBF.
    for share, inside in [(0.07, True), (0.09, False)]:
        t = share * m
        seed = math.sqrt(2 * t * m) * 60
        assert (abs(refined_interval_min(t, m) - seed) <= 0.2 * seed) is inside


def test_the_engine_agrees_with_the_waste_function_where_its_tick_can_see():
    """Above an hour the engine's rollbacks are whole hours and visible, so
    the trace must prefer the interval the arithmetic prefers. A long run and
    a short MTBF give enough failures for the comparison to mean something."""
    job = TrainingJob(state_gb_per_gpu=400)
    cfg = FACTORY.model_copy(update={
        "data": DataBlock(storage_gbps=900),
        "resilience": ResilienceBlock(gpu_mtbf_h=4000),
    })
    t, m = checkpoint_write_h(cfg, job), cluster_mtbf_h(cfg)
    def tokens(interval):
        c = cfg.model_copy(update={"resilience": cfg.resilience.model_copy(
            update={"checkpoint_interval_min": interval})})
        return simulate(Scenario(config=c, job=job, duration_h=2000))[2].tokens_total_b
    near, far = 120, 1200
    assert expected_waste(near, t, m) < expected_waste(far, t, m)
    assert tokens(near) > tokens(far)
    # The measured loss between the two is the size the arithmetic predicts.
    predicted = expected_waste(far, t, m) - expected_waste(near, t, m)
    measured = 1 - tokens(far) / tokens(near)
    assert measured == pytest.approx(predicted, abs=0.5 * predicted)


# --- Reading levels and the HTTP edge ----------------------------------------------

def test_the_narration_follows_the_reading_level():
    for config, job in [(STARVED, FRONTIER_LLM), (OVERSUBSCRIBED, FRONTIER_LLM),
                        (OVER_POWER, FRONTIER_LLM), (FACTORY, FRONTIER_LLM)]:
        r = balance(config, job, budget=BalanceBudget(usd_per_mtok=1.0))
        by = {level: narrate(r, level) for level in (1, 2, 3, 4, 5)}
        assert by[1].model_dump() == by[2].model_dump()
        assert by[4].model_dump() == by[5].model_dump()
        texts = lambda n: [n.headline, n.checkpoint.note, *n.notes, *[s.narration for s in n.steps]]
        for novice, standard, expert in zip(texts(by[1]), texts(by[3]), texts(by[5])):
            assert novice and standard and expert
            assert novice != standard != expert
            assert len(novice) > len(expert), (novice, expert)
            # House prose rule for new copy.
            assert "—" not in novice + standard + expert
        # Numbers do not change with the level.
        strip = lambda n: n.model_dump(exclude={"headline": True, "notes": True,
            "checkpoint": {"note"}, "steps": {"__all__": {"narration"}}})
        assert strip(by[1]) == strip(by[3]) == strip(by[5])
        # Each step's sentence names its constraint in plain words.
        words = {"data": "data", "fabric": "network", "power": "power", "failures": "sav"}
        for s in by[1].steps:
            assert words[s.constraint] in s.narration.lower(), s.narration


def test_the_api_balances_and_rejects_a_scenario_shaped_body():
    client = TestClient(app)
    body = {"config": STARVED.model_dump(by_alias=True),
            "job": FRONTIER_LLM.model_dump(by_alias=True), "durationH": 720}
    r = client.post("/api/balance?level=1", json=body)
    assert r.status_code == 200
    out = r.json()
    assert out["status"] == "balanced" and out["label"] == "best found"
    assert out["steps"][0]["knob"] == "storage"
    assert out["finalConfig"]["data"]["storageGbps"] == out["finalKnobs"]["storageGbps"]
    assert out["headline"] == narrate(run("starved", "frontier-llm"), 1).headline
    # A Scenario carries events; the balancer takes none and says so with a 422.
    assert client.post("/api/balance", json={**body, "events": []}).status_code == 422
    assert client.post("/api/balance", json={**body, "objective": "x"}).status_code == 422
    assert client.post("/api/balance", json={**body, "budget": {"mw": 0}}).status_code == 422


def test_the_balancer_answers_through_the_static_dispatcher():
    from twinkit.static_dispatch import dispatch

    body = {"config": FACTORY.model_dump(by_alias=True), "durationH": 480}
    status, out = dispatch(app, "POST", "/api/balance", {"level": "5"}, body)
    assert status == 200
    expected = narrate(balance(FACTORY, FRONTIER_LLM, duration_h=480), 5)
    assert out == expected.model_dump(by_alias=True, mode="json")


def test_the_labs_listing_does_not_carry_the_balancer():
    """The balancer would hand out lab 2's answer, so the UI hides it while a
    lab is open (App.tsx). The lab payload itself must not point at it."""
    client = TestClient(app)
    assert "balance" not in client.get("/api/labs").text.lower()
    assert {lab.id for lab in LABS} == {
        "feed-the-worst-day", "spend-the-megawatt", "checkpoint-the-giant"}
