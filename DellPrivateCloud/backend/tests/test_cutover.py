"""DCI-329: the switch step's zero, computed from a cutover plan."""

from __future__ import annotations

import ast
import itertools
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from twinkit.static_dispatch import dispatch
from twinkit.testing import assert_engine_is_pure

from app import cutover as co
from app.cutover import Service, Vm
from app.engine import simulate
from app.main import app

client = TestClient(app)
ENGINE = Path(__file__).resolve().parents[1] / "app" / "engine.py"


def random_services(rng: random.Random, n: int = 8) -> list[Service]:
    out = []
    for i in range(n):
        k = rng.choice((1, 1, 2, 2, 2, 3, 4))
        out.append(
            Service(
                name=f"s{i}",
                code=f"s{i}",
                instances=[Vm(id=f"s{i}-{j}", delta_gb=rng.randint(0, 30)) for j in range(k)],
            )
        )
    return out


# --- The worked tranche ------------------------------------------------------


def test_the_tranche_is_forty_machines_in_pairs_triplets_and_singletons():
    sizes = [len(s.instances) for s in co.TRANCHE]
    assert (sizes.count(2), sizes.count(3), sizes.count(1)) == (14, 3, 3)
    assert sum(sizes) == 40
    ids = [vm.id for s in co.TRANCHE for vm in s.instances]
    assert len(ids) == len(set(ids))


def test_the_example_waves_makespans_and_total():
    p = co.PLAN
    assert [w.vms for w in p.waves] == [17, 17, 6]
    assert [w.cutover_minutes for w in p.waves] == [159, 150, 78]
    assert [w.makespan_min for w in p.waves] == [44, 40, 25]
    assert p.total_min == 109
    assert p.fits_one_window and p.windows == 1 and p.method == "cliques"


def test_service_downtime_is_zero_and_the_singletons_take_43_minutes():
    assert co.service_downtime_s(co.PLAN) == 0
    assert co.planned_restart_s(co.PLAN) == 2580
    singles = sorted(s.minutes for s in co.PLAN.slots if s.instances == 1)
    assert singles == [8, 10, 25]
    # All three land in the third wave, the shortest.
    assert {s.wave for s in co.PLAN.slots if s.instances == 1} == {3}


def test_the_naive_batches_hold_whole_services():
    n = co.naive_plan()
    assert [w.vms for w in n.waves] == [20, 20]
    # The catalog spec counted the first batch (10). The second batch holds
    # the other seven whole, so it is every multi-instance service: 17.
    assert co.services_whole_in_one_wave(n) == [10, 7]
    assert not co.is_valid(n)
    assert co.service_downtime_s(n) > 0
    assert co.service_downtime_s(n) == 3720


def test_the_naive_outcome_depends_on_list_order():
    # Same machines, same batches, another order of the list: another number.
    seen = set()
    for seed in range(12):
        order = list(co.TRANCHE)
        random.Random(seed).shuffle(order)
        seen.add(co.service_downtime_s(co.naive_plan(order)))
    assert len(seen) > 3


# --- The planner's properties -------------------------------------------------


@pytest.mark.parametrize("seed", range(40))
def test_no_wave_holds_two_instances_and_the_wave_count_is_the_largest_service(seed):
    rng = random.Random(seed)
    services = random_services(rng, rng.randint(1, 12))
    lanes = rng.randint(1, 6)
    p = co.plan(services, lanes=lanes)
    assert co.is_valid(p)
    largest = max(len(s.instances) for s in services)
    assert len(p.waves) == largest
    assert co.service_downtime_s(p) == 0
    assert len(p.slots) == sum(len(s.instances) for s in services)
    # No lane runs two cutovers at once, and waves do not overlap.
    for a, b in itertools.combinations(p.slots, 2):
        if a.wave == b.wave and a.lane == b.lane:
            assert a.end_min <= b.start_min or b.end_min <= a.start_min
        if a.wave < b.wave:
            assert a.end_min <= b.start_min
    for w in p.waves:
        assert w.makespan_min >= w.lower_bound_min - 1e-9


def _best_makespan(minutes: list[float], lanes: int) -> float:
    best = float("inf")
    for assign in itertools.product(range(lanes), repeat=len(minutes)):
        load = [0.0] * lanes
        for m, lane in zip(minutes, assign):
            load[lane] += m
        best = min(best, max(load))
    return best


@pytest.mark.parametrize("seed", range(30))
def test_lpt_is_within_four_thirds_of_the_best_makespan(seed):
    rng = random.Random(seed)
    lanes = rng.randint(2, 3)
    minutes = [float(rng.randint(5, 40)) for _ in range(rng.randint(1, 8))]
    assert co.lpt_makespan(minutes, lanes) <= 4 / 3 * _best_makespan(minutes, lanes) + 1e-9


def test_downtime_is_counted_when_two_instances_are_forced_together():
    pair = [Service(name="db", code="db", instances=[Vm(id="db-1", delta_gb=5), Vm(id="db-2", delta_gb=1)])]
    # Both in one wave, on two lanes: they start together.
    forced = co.schedule(pair, {"db-1": 0, "db-2": 0}, lanes=2)
    assert co.service_downtime_by_code(forced) == {"db": 6.0}
    assert co.service_downtime_s(forced) == 360
    # Same wave, one lane: one after the other, so no common down time.
    serial = co.schedule(pair, {"db-1": 0, "db-2": 0}, lanes=1)
    assert co.service_downtime_s(serial) == 0
    assert not co.is_valid(serial)   # still not a plan anyone should accept


def test_overlapping_constraints_fall_back_to_dsatur_and_stay_valid():
    for seed in range(25):
        rng = random.Random(seed)
        services = random_services(rng, 7)
        ids = [vm.id for s in services for vm in s.instances]
        conflicts = [tuple(rng.sample(ids, 2)) for _ in range(rng.randint(1, 10))]
        p = co.plan(services, conflicts=conflicts)
        assert p.method == "dsatur"
        assert co.is_valid(p, conflicts)
        assert co.service_downtime_s(p) == 0
        assert len(p.waves) >= max(len(s.instances) for s in services)
    # The spec's case: an application VM that must not share a wave with its
    # database. Two pairs need two waves alone; the extra edge still fits.
    app_, db = (
        Service(name="app", code="app", instances=[Vm(id="app-1", delta_gb=1), Vm(id="app-2", delta_gb=1)]),
        Service(name="db", code="db", instances=[Vm(id="db-1", delta_gb=9), Vm(id="db-2", delta_gb=9)]),
    )
    p = co.plan([app_, db], conflicts=[("app-1", "db-1")])
    wave = {s.vm: s.wave for s in p.slots}
    assert wave["app-1"] != wave["db-1"] and len(p.waves) == 2
    with pytest.raises(ValueError):
        co.plan([app_, db], conflicts=[("app-1", "nope")])


def test_a_plan_longer_than_the_window_splits_at_wave_boundaries():
    p = co.plan(window_min=70)
    assert [w.window for w in p.waves] == [1, 2, 2]
    assert p.windows == 2 and not p.fits_one_window and p.every_wave_fits_a_window
    tight = co.plan(window_min=30)
    assert not tight.every_wave_fits_a_window
    one_lane = co.plan(lanes=1)
    assert one_lane.total_min == 159 + 150 + 78 and not one_lane.fits_one_window


# --- The trace ---------------------------------------------------------------


def test_the_engine_does_not_type_the_zero_at_or_after_the_switch():
    tree = ast.parse(ENGINE.read_text(encoding="utf-8"))
    checked = 0
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "CloudState"):
            continue
        kw = {k.arg: k.value for k in node.keywords}
        if kw["phase"].value in ("switch", "mixed"):
            value = kw["workload_downtime_seconds"]
            assert isinstance(value, ast.Name) and value.id == "SERVICE_DOWNTIME_SECONDS", (
                f"{kw['phase'].value}: workload_downtime_seconds is typed by hand"
            )
            checked += 1
    assert checked == 2


def test_the_counter_is_the_plans_figure():
    assert co.SERVICE_DOWNTIME_SECONDS == co.service_downtime_s(co.plan())
    for s in simulate():
        if s.phase in ("switch", "mixed"):
            assert s.workload_downtime_seconds == co.SERVICE_DOWNTIME_SECONDS == 0


def test_the_cutovers_fit_inside_the_switch_step():
    trace = simulate()
    switch = next(s for s in trace if s.phase == "switch")
    before = trace[switch.step - 1]
    assert switch.elapsed_minutes - before.elapsed_minutes == 300
    assert co.PLAN.total_min < 300
    assert co.CUTOVER_RESPONSE.vms < switch.workloads


# --- The route ---------------------------------------------------------------


def test_the_route_serves_the_plan_and_both_numbers():
    body = client.get("/api/cutover").json()
    assert (body["vms"], body["services"]) == (40, 20)
    assert (body["pairs"], body["triplets"], body["singletons"]) == (14, 3, 3)
    assert body["serviceDowntimeSeconds"] == 0
    assert body["plannedRestartSeconds"] == 2580
    assert [r["minutes"] for r in body["plannedRestarts"]] == [25, 10, 8]
    assert body["plannedRestarts"][0]["service"] == "Load balancer"
    assert [w["makespanMin"] for w in body["plan"]["waves"]] == [44, 40, 25]
    assert len(body["plan"]["slots"]) == 40
    naive = body["naive"]
    assert naive["servicesWholePerBatch"] == [10, 7] and naive["servicesWholeTotal"] == 17
    assert naive["serviceDowntimeSeconds"] == 3720 and naive["servicesDark"] == 9
    assert not [k for k in body if "_" in k]
    assert not [k for k in body["plan"]["slots"][0] if "_" in k]


def test_the_words_quote_the_computed_figures_at_every_level():
    seen = set()
    for level in (1, 2, 3, 4, 5):
        body = client.get("/api/cutover", params={"level": level}).json()
        text = body["explanation"]
        seen.add(text)
        assert "109" in text and "43" in text
        assert "estimate" in text.lower()
        assert "10" in body["naiveText"] and "62" in body["naiveText"]
    assert len(seen) == 5


def test_every_assumption_is_listed():
    body = client.get("/api/cutover").json()
    labels = {a["label"] for a in body["assumptions"]}
    assert labels == {
        "Fixed time per cutover", "Final sync", "Cutovers at once",
        "Maintenance window", "Tranche",
    }


def test_cutover_is_pure_and_the_trace_gained_no_field():
    assert_engine_is_pure(co)
    assert "plannedRestart" not in client.get("/api/cloud").text


def test_the_static_dispatcher_answers_the_same_way():
    status, payload = dispatch(app, "GET", "/api/cutover", {})
    assert status == 200 and payload == client.get("/api/cutover").json()


def test_the_frontend_fixture_is_the_served_answer():
    import json

    fixture = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "cutover.json"
    assert json.loads(fixture.read_text(encoding="utf-8")) == client.get("/api/cutover").json(), (
        "regenerate DellPrivateCloud/frontend/test/fixtures/cutover.json from GET /api/cutover"
    )
