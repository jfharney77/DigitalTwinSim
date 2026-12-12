"""DCI-074: the spares kit. Poisson arithmetic, the spec's worked table, and
the planner's degraded costs checked against the engine's own runs."""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app import spares
from app.constants import value as C
from app.engine import effective_psu_w, simulate
from app.main import app
from app.models import Environment, Scenario, ServerConfig, SimEvent
from app.presets import CELL_SITE, EXPLAINS, FULL, GUIDED_SCENARIOS, RAN
from app.spares import (
    MAX_SPARES,
    K,
    SPARES_CONSTANTS,
    Conditions,
    SparesCosts,
    SparesSite,
    best_kit,
    degraded_part_days,
    demand,
    expected_short,
    kit_cost,
    plan,
    poisson_pmf,
    poisson_tail,
    settled,
    wear_multiplier,
)
from twinkit.testing import assert_engine_is_pure

MUS = [0.0, 1e-6, 0.03, 0.0888, 0.444, 1.0, 2.0, 3.7, 9.5, 25.0]


def scenario(**env) -> Scenario:
    cfg = env.pop("config", CELL_SITE)
    wl = env.pop("workload", RAN)
    return Scenario(config=cfg, workload=wl, environment=Environment(**env))


def fan(p):
    return next(x for x in p.parts if x.part == "fan")


def part(p, name):
    return next(x for x in p.parts if x.part == name)


def test_the_module_is_pure():
    assert_engine_is_pure(spares)


# --- Poisson arithmetic -----------------------------------------------------

@pytest.mark.parametrize("mu", MUS)
def test_the_tail_against_a_direct_sum(mu):
    for s in range(0, 9):
        direct = sum(math.exp(-mu) * mu ** k / math.factorial(k) for k in range(s + 1, s + 120))
        assert poisson_tail(mu, s) == pytest.approx(direct, rel=1e-9, abs=1e-15)


@pytest.mark.parametrize("mu", MUS)
def test_the_tail_against_the_recurrence(mu):
    """No factorials: p0 = e^-mu, p(k+1) = p(k) * mu / (k+1), and the tail is
    one minus the running sum."""
    p, below = math.exp(-mu), 0.0
    for s in range(0, 9):
        below += p
        assert poisson_tail(mu, s) == pytest.approx(1.0 - below, abs=1e-12)
        assert poisson_pmf(mu, s) == pytest.approx(p, rel=1e-9, abs=1e-300)
        p = p * mu / (s + 1)


@pytest.mark.parametrize("mu", MUS)
def test_expected_short_against_a_direct_sum(mu):
    for s in range(0, 7):
        direct = sum((k - s) * poisson_pmf(mu, k) for k in range(s + 1, s + 150))
        assert expected_short(mu, s) == pytest.approx(direct, rel=1e-9, abs=1e-15)
    assert expected_short(mu, 0) == pytest.approx(mu, rel=1e-9)


@pytest.mark.parametrize("mu", [0.05, 0.444, 2.0, 6.0])
def test_degraded_part_days_against_the_integral(mu):
    """Part-days short = the integral over the interval of E[(N(t) - s)+],
    N(t) ~ Poisson(mu * t / T). Midpoint rule, 4,000 slices."""
    T, n = 90.0, 4000
    for s in (0, 1, 3):
        integral = sum(expected_short(mu * (i + 0.5) / n, s) for i in range(n)) * T / n
        assert degraded_part_days(mu, s, T) == pytest.approx(integral, rel=1e-5, abs=1e-9)


def test_zero_demand_is_zero_everywhere():
    assert poisson_tail(0, 0) == 0 and expected_short(0, 0) == 0
    assert degraded_part_days(0, 0, 90) == 0


# --- The spec's worked table ---------------------------------------------------

REF = Conditions(rpm_mean_pct=40, inlet_c=25, drive_temp_c=35)
HOT = Conditions(rpm_mean_pct=100, inlet_c=40, drive_temp_c=50)
#: (part, parts per server, AFR_ref % as the spec's table took it, site,
#:  mu, P(run out) % at S = 0, 1, 2)
TABLE = [
    ("fan", 4, 1.5, REF, 0.089, 8.49, 0.37, 0.01),
    ("fan", 4, 1.5, HOT, 0.444, 35.84, 7.37, 1.05),
    ("psu", 2, 1.0, REF, 0.030, 2.92, 0.04, 0.00),
    ("psu", 2, 1.0, HOT, 0.059, 5.75, 0.17, 0.00),
    ("drive", 4, 0.5, REF, 0.030, 2.92, 0.04, 0.00),
    ("drive", 4, 0.5, HOT, 0.059, 5.75, 0.17, 0.00),
]


@pytest.mark.parametrize("row", TABLE, ids=[f"{r[0]}-{'hot' if r[3] is HOT else 'clean'}" for r in TABLE])
def test_the_worked_table_reproduces(row):
    name, per_server, afr_ref, site, mu, p0, p1, p2 = row
    wear = wear_multiplier(site, name)
    got = demand(6, per_server, afr_ref * wear.multiplier, 90)
    assert round(got, 3) == mu
    assert [round(100 * poisson_tail(got, s), 2) for s in (0, 1, 2)] == [p0, p1, p2]


def test_the_tables_wear_multipliers():
    hot = wear_multiplier(HOT, "fan")
    assert (hot.rpm_factor, hot.temp_factor, hot.multiplier) == (2.5, 2.0, 5.0)
    assert wear_multiplier(HOT, "psu").multiplier == 2.0
    assert wear_multiplier(HOT, "drive").multiplier == 2.0
    for name in ("fan", "psu", "drive"):
        assert wear_multiplier(REF, name).multiplier == 1.0
    # One visit in fourteen, as the spec reads its own table.
    assert round(1 / poisson_tail(demand(6, 4, 7.5, 90), 1)) == 14


def test_cold_air_credits_one_doubling_and_no_more():
    cold = Conditions(rpm_mean_pct=40, inlet_c=-20, drive_temp_c=-10)
    for name in ("fan", "psu", "drive"):
        assert wear_multiplier(cold, name).temp_factor == 0.5


def test_vibration_wears_spinning_drives_only():
    base = dict(rpm_mean_pct=40, inlet_c=25, drive_temp_c=35)
    for vib, factor in (("none", 1.0), ("roadside", 1.5), ("vehicle", 3.0)):
        assert wear_multiplier(Conditions(**base, drive_type="hdd", vibration=vib), "drive").vib_factor == factor
        assert wear_multiplier(Conditions(**base, drive_type="ssd", vibration=vib), "drive").vib_factor == 1.0


# --- Cost and the kit ----------------------------------------------------------

def second_differences(costs):
    return [costs[i + 1] - 2 * costs[i] + costs[i - 1] for i in range(1, len(costs) - 1)]


@pytest.mark.parametrize("mu", [0.01, 0.0888, 0.444, 1.0, 2.0, 3.7, 9.5])
def test_the_wait_cost_is_convex_in_s_at_any_demand(mu):
    site = SparesSite(policy="wait")
    costs = [kit_cost(mu, s, 3.7, site, 50.0) for s in range(0, 12)]
    assert min(second_differences(costs)) >= -1e-9


@pytest.mark.parametrize("mu", [0.01, 0.0888, 0.444, 1.0, 2.0])
def test_the_roll_cost_is_convex_in_s_up_to_two_failures_a_visit(mu):
    site = SparesSite(policy="roll")
    costs = [kit_cost(mu, s, 3.7, site, 0.0) for s in range(0, 12)]
    assert min(second_differences(costs)) >= -1e-9


def test_the_roll_cost_is_not_convex_above_two_and_stopping_early_is_wrong():
    """The spec says the cost is convex in S so the search may stop at the
    first increase. Under the roll policy that holds only while the Poisson
    probabilities fall from k = 1 on, which is mu <= 2. Here mu = 6: one
    spare costs more than none, and four cost far less than either."""
    site = SparesSite(policy="roll", roll_cost=600)
    costs = [kit_cost(6.0, s, 12.0, site, 0.0) for s in range(MAX_SPARES + 1)]
    assert min(second_differences(costs)) < 0
    assert costs[1] > costs[0], "a first-increase search would stop at zero"
    best, _ = best_kit(6.0, 12.0, site, 0.0)
    assert best > 1 and costs[best] < costs[0]


def test_a_zero_failure_rate_recommends_no_spares():
    for policy in ("roll", "wait"):
        best, rows = best_kit(0.0, 3.7, SparesSite(policy=policy), 100.0)
        assert best == 0 and rows[0].stockout_pct == 0 and rows[0].cost == 0
        # A free spare is still not worth keeping when nothing fails.
        assert best_kit(0.0, 0.0, SparesSite(policy=policy), 100.0)[0] == 0


def test_the_recommendation_is_the_cheapest_row():
    for p in (plan(scenario(inlet_c=40, dust="heavy", filter_months=6)),
              plan(scenario(), SparesSite(policy="wait", servers=24))):
        for x in p.parts:
            cheapest = min(r.cost for r in x.table)
            assert x.table[x.recommended].cost == cheapest == x.expected_cost
            assert [r.spares for r in x.table] == list(range(MAX_SPARES + 1))
            assert x.stockout_pct == x.table[x.recommended].stockout_pct
            if x.recommended:
                assert x.stockout_pct_one_fewer == x.table[x.recommended - 1].stockout_pct
            else:
                assert x.stockout_pct_one_fewer is None


# --- Monotone in the inputs -----------------------------------------------------

def test_demand_rises_with_the_interval_the_server_count_and_the_dust():
    def mus(**kw):
        site = SparesSite(**{k: v for k, v in kw.items() if k in ("servers", "visit_days")})
        env = {k: v for k, v in kw.items() if k not in ("servers", "visit_days")}
        return [x.mu for x in plan(scenario(**env), site).parts]

    for a, b in ((30, 90), (90, 180), (180, 365)):
        assert all(x < y for x, y in zip(mus(visit_days=a), mus(visit_days=b)))
    for a, b in ((1, 6), (6, 12), (12, 48)):
        assert all(x < y for x, y in zip(mus(servers=a), mus(servers=b)))
    clean, moderate, heavy = (mus(dust=d)[0] for d in ("clean", "moderate", "heavy"))
    assert clean < moderate < heavy
    # Dust reaches the fans only: supplies and drives do not move.
    assert mus(dust="clean")[1:] == mus(dust="heavy")[1:]
    # And only through the months it has had: a filter that stays clean is the floor.
    p = plan(scenario(dust="heavy", filter_months=6))
    assert fan(p).clean_filter_mu < fan(p).mu
    assert fan(p).clean_filter_stockout_pct < fan(p).stockout_pct


def test_the_stock_out_chance_falls_with_every_spare():
    for x in plan(scenario(inlet_c=40, dust="heavy", filter_months=6)).parts:
        chances = [r.stockout_pct for r in x.table]
        assert chances == sorted(chances, reverse=True) and chances[0] > chances[-1]


# --- Dust and heat change the kit -----------------------------------------------

def test_heavy_dust_on_a_neglected_filter_raises_the_spare_fans():
    """Default planner inputs (6 servers, 90 days, default prices), the
    default build at 25 °C, a filter last changed six months ago."""
    clean = fan(plan(scenario(dust="clean", filter_months=6)))
    heavy = fan(plan(scenario(dust="heavy", filter_months=6)))
    assert (clean.recommended, heavy.recommended) == (1, 2)
    assert heavy.mu > 1.5 * clean.mu
    for x in (clean, heavy):
        assert "rpm" in x.reason and "temperature" in x.reason
    assert heavy.wear.rpm_factor > clean.wear.rpm_factor
    assert heavy.wear.temp_factor == clean.wear.temp_factor == 1.0


def test_dust_alone_on_a_filter_changed_every_visit_does_not_move_the_kit():
    """What the engine says, against the spec's acceptance line read
    literally: with the filter changed at each 90-day visit, heavy dust
    raises fan demand by about a tenth and the kit stays at one fan."""
    clean = fan(plan(scenario(dust="clean")))
    heavy = fan(plan(scenario(dust="heavy")))
    assert clean.recommended == heavy.recommended == 1
    assert 1.05 < heavy.mu / clean.mu < 1.2


def test_the_dusty_hot_site_keeps_more_fans_than_the_clean_cool_one():
    cool = fan(plan(scenario(inlet_c=25, dust="clean")))
    hot = fan(plan(scenario(inlet_c=40, dust="heavy", filter_months=6)))
    assert hot.recommended > cool.recommended
    assert hot.wear.rpm_factor > 2.4 and hot.wear.temp_factor == 2.0
    assert hot.mu == pytest.approx(0.444, abs=0.01), "the spec's dusty-and-hot row, from the engine"


# --- The degraded day is the engine's own -----------------------------------------

def independent(sc: Scenario, months: float, events):
    """The same settled run the planner makes, written out again here."""
    trace, _, summary = simulate(sc.model_copy(update={
        "environment": sc.environment.model_copy(update={"filter_months": months}),
        "events": events, "warm_start": False, "duration_s": 600,
    }))
    live = [s for s in trace[-120:] if s.powered_on]
    mean = lambda f: sum(f(s) for s in live) / len(live)  # noqa: E731
    return trace, summary, mean


@pytest.mark.parametrize("env", [
    dict(inlet_c=25, dust="moderate"),
    dict(inlet_c=35, dust="heavy", filter_months=3),
    dict(inlet_c=52, dust="heavy", filter_months=6),
], ids=["default", "warm-dusty", "hot-neglected"])
def test_the_fan_degraded_day_matches_the_n_minus_1_trace(env):
    sc = scenario(**env)
    costs = SparesCosts()
    p = plan(sc, costs=costs)
    months = env.get("filter_months", 0) + 0.5 * 90 / (365 / 12)
    _, _, base = independent(sc, months, [])
    trace, _, short = independent(sc, months, [SimEvent(at_s=0, action="kill-fan", index=0)])
    assert trace[-1].alive_fans == 3
    d = fan(p).degraded
    extra = short(lambda s: s.ac_power_w) - base(lambda s: s.ac_power_w)
    work = lambda s: max(s.perf_lost_pct, s.accel_perf_lost_pct, s.gpu_perf_lost_pct)  # noqa: E731
    lost = max(0.0, short(work) - base(work))
    assert d.modelled and not d.shutdown
    assert d.extra_wall_w == round(extra, 1)
    assert d.work_lost_pct == round(lost, 1)
    assert d.fan_rpm_pct == round(short(lambda s: s.fan_rpm_pct), 1)
    assert d.cpu_temp_rise_c == round(short(lambda s: s.cpu_temp_c) - base(lambda s: s.cpu_temp_c), 1)
    want = max(0.0, extra) * 24 / 1000 * costs.energy_price + lost / 100 * costs.server_day_value
    assert d.day_cost == round(want, 2)
    assert d.day_cost >= 0


def test_at_the_fan_cap_a_dead_fan_costs_heat_and_work_not_watts():
    d = fan(plan(scenario(inlet_c=52, dust="heavy", filter_months=6))).degraded
    assert d.extra_wall_w < 0 and d.work_lost_pct > 10 and d.cpu_temp_rise_c > 0
    assert d.day_cost == pytest.approx(d.work_lost_pct / 100 * 400, abs=0.05)
    assert "already" in d.text


def test_a_single_supply_out_is_a_dark_server_as_the_trace_says():
    sc = scenario()
    assert sc.config.psu_count == 1
    trace, summary, _ = independent(sc, 0, [SimEvent(at_s=0, action="kill-psu")])
    d = part(plan(sc), "psu").degraded
    assert not trace[-1].powered_on and d.shutdown
    assert d.shutdown_reason == summary.shutdown_reason
    assert d.day_cost == SparesCosts().server_day_value and d.work_lost_pct == 100


TWO_PSU = ServerConfig(
    platform="xr8000", cpu_tdp_w=205, dimms=8, drives=2, accels_single_wide=2,
    io_card_w=100, psu_count=2, psu_capacity_w=800, redundancy="1+1",
)


def test_one_supply_of_two_out_costs_ride_through_margin_the_trace_confirms():
    sc = scenario(config=TWO_PSU, workload=FULL, inlet_c=30)
    d = part(plan(sc), "psu").degraded
    assert not d.shutdown and d.day_cost < 1
    assert d.sag_floor_pct > d.sag_floor_healthy_pct >= C("brownout_deep_cutoff_pct")
    # The floor is the engine's: AC over the surviving input limit.
    s = settled(sc, 90 / 2 / (365 / 12), [SimEvent(at_s=0, action="kill-psu")])
    assert d.sag_floor_pct == round(
        100 * s.ac_power_w / (1 * effective_psu_w(TWO_PSU) * C("psu_input_margin")), 1)

    def rides(v_pct: float) -> bool:
        trace, _, _ = simulate(sc.model_copy(update={"duration_s": 700, "events": [
            SimEvent(at_s=0, action="kill-psu"),
            SimEvent(at_s=620, action="voltage-sag", value=v_pct, seconds=20),
        ]}))
        return trace[-1].powered_on

    assert rides(d.sag_floor_pct + 2) and not rides(d.sag_floor_pct - 2)


def test_the_drive_day_is_labelled_as_not_from_a_trace():
    d = part(plan(scenario()), "drive").degraded
    assert not d.modelled and "no failed-drive state" in d.text
    assert d.day_cost == 0.25 * SparesCosts().server_day_value


def test_a_build_that_cannot_survive_the_site_says_so():
    # Two 350 W cards and two 225 W processors on one 800 W supply.
    big = ServerConfig(platform="xr7620", cpu_tdp_w=225, accels_double_wide=2,
                       gpu_model="l40s", psu_count=1, psu_capacity_w=800, redundancy="1+0")
    p = plan(scenario(config=big, workload=FULL))
    assert not p.conditions.survives and "shuts down" in p.conditions.note
    assert plan(scenario()).conditions.survives and plan(scenario()).conditions.note == ""


# --- The planner reads the trace; it does not alter it ----------------------------

def test_planning_leaves_the_scenario_and_the_trace_alone():
    for g in GUIDED_SCENARIOS:
        before_body = g.scenario.model_dump()
        before = simulate(g.scenario)
        p = plan(g.scenario)
        assert g.scenario.model_dump() == before_body
        after = simulate(g.scenario)
        assert [s.model_dump() for s in before[0]] == [s.model_dump() for s in after[0]]
        assert before[2] == after[2]
        assert len(p.parts) == 3


def test_the_plan_is_deterministic_and_counts_the_builds_own_parts():
    sc = next(g.scenario for g in GUIDED_SCENARIOS if g.id == "who-sets-the-ceiling")
    a, b = plan(sc), plan(sc)
    assert a.model_dump() == b.model_dump()
    assert fan(a).per_server == 6 and fan(a).installed == 36
    assert part(a, "psu").per_server == sc.config.psu_count
    assert part(a, "drive").per_server == sc.config.drives
    hdd = plan(scenario(config=CELL_SITE.model_copy(update={"drive_type": "hdd"}), vibration="vehicle"))
    assert part(hdd, "drive").label == "Spinning drive"
    assert part(hdd, "drive").afr_ref_pct == 1.57 and part(hdd, "drive").wear.vib_factor == 3.0


# --- Numbers carry their honesty ---------------------------------------------------

def test_every_spares_constant_has_a_unit_and_an_honest_source():
    for name, c in SPARES_CONSTANTS.items():
        assert c.unit.strip() and c.source.strip() and c.blurb.strip(), name
        assert c.estimated == c.source.lower().startswith("estimate"), name
    published = {n for n, c in SPARES_CONSTANTS.items() if not c.estimated}
    assert published == {"afr_ssd_ref", "afr_hdd_ref"}
    for name in published:
        assert "Backblaze" in SPARES_CONSTANTS[name].source and "opened" in SPARES_CONSTANTS[name].source
    psu_source = SPARES_CONSTANTS["afr_psu_ref"].source
    assert "DS1100SDC" in psu_source and "not a field rate" in psu_source
    p = plan(scenario())
    assert fan(p).afr_ref_estimated and part(p, "psu").afr_ref_estimated
    assert not part(p, "drive").afr_ref_estimated
    text = " ".join(p.caveats)
    for word in ("estimates", "illustrative", "independent"):
        assert word in text


# --- The route ---------------------------------------------------------------------

client = TestClient(app)


def test_the_route_serves_the_plan_and_simulate_is_untouched():
    before = client.get("/api/simulate").json()
    got = client.get("/api/spares").json()
    assert [p["part"] for p in got["parts"]] == ["fan", "psu", "drive"]
    assert got["site"] == {"servers": 6, "visitDays": 90, "rollCost": 600.0, "policy": "roll"}
    assert got == plan(Scenario(config=CELL_SITE, workload=RAN)).model_dump(by_alias=True)
    body = {"scenario": Scenario(config=CELL_SITE, workload=RAN).model_dump(by_alias=True)}
    assert client.post("/api/spares", json=body).json() == got
    body["site"] = {"servers": 12, "visitDays": 180, "rollCost": 900, "policy": "wait"}
    other = client.post("/api/spares", json=body).json()
    assert other["parts"][0]["mu"] > got["parts"][0]["mu"]
    assert client.post("/api/spares", json={}).status_code == 422
    assert client.post("/api/spares", json={**body, "site": {"servers": 0}}).status_code == 422
    assert client.get("/api/simulate").json() == before
    assert "spares" not in before["summary"]


def test_there_is_one_explain_entry_and_its_numbers_are_the_tables():
    e = next(x for x in EXPLAINS if x.id == "spares")
    for figure in ("0.089", "0.37%", "0.444", "7.37%", "fourteen"):
        assert figure in e.explanation


# --- Static hosting: the bodies the page posts are prebaked -------------------------

def page_bodies() -> list[dict]:
    """What the page posts to /api/spares before the reader touches the site
    inputs: the first-paint build, every guided scenario and every lab start,
    each with the default site. (The planner ignores a run's events, so the
    page does not send them.)"""
    import json
    from pathlib import Path

    from app.labs import LABS
    from twinkit.static_dispatch import body_key

    cfg = json.loads((Path(__file__).parents[2] / "frontend" / "static.json").read_text())
    site = {"servers": 6, "visitDays": 90, "rollCost": 600, "policy": "roll"}
    first = cfg["postBodies"]["/api/simulate"][0]
    opening = [dict(
        config={**ServerConfig().model_dump(by_alias=True), **first["config"]},
        workload=first["workload"], environment=first["environment"],
    )]
    for sc in [g.scenario for g in GUIDED_SCENARIOS] + [lab.start for lab in LABS]:
        d = json.loads(Scenario.model_validate(sc).model_dump_json(by_alias=True))
        opening.append({k: d[k] for k in ("config", "workload", "environment")})
    out, seen = [], set()
    for sc in opening:
        body = {"scenario": sc, "site": site}
        if body_key(body) not in seen:
            seen.add(body_key(body))
            out.append(body)
    return out


def test_the_pages_spares_bodies_are_prebaked():
    """``REGEN_FIXTURES=1 pytest tests/test_spares.py`` rewrites the list."""
    import json
    import os
    from pathlib import Path

    path = Path(__file__).parents[2] / "frontend" / "static.json"
    cfg = json.loads(path.read_text())
    want = page_bodies()
    if os.environ.get("REGEN_FIXTURES"):
        cfg["postBodies"]["/api/spares"] = want
        path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    assert cfg["postBodies"].get("/api/spares") == want
    for body in want:
        assert client.post("/api/spares", json=body).status_code == 200


def test_the_supply_rate_is_the_published_mtbf_brought_to_the_reference():
    """1 − exp(−8760 / 200,000 h) at 40 °C, halved per 15 K to 25 °C."""
    import math
    at_40 = 100 * (1 - math.exp(-8760 / 200_000))
    at_ref = at_40 * 2 ** ((K("wear_t_ref_c") - 40) / K("wear_delta_t_half_k"))
    assert SPARES_CONSTANTS["afr_psu_ref"].value == round(at_ref, 2) == 2.14
