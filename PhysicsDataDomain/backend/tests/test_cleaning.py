"""DCI-294: the cleaner on a schedule, and Retention Lock.

The default path is pinned elsewhere (golden.json, LEDGER_DIGESTS); here the
opt-in policy is checked against closed forms that share no code with the
engine's ledger, on the branch-office preset the spec names.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

import app.cleaning as cleaning_module
import app.cleaning_presets as presets_module
from app.cleaning import (
    SPACE_ALERT_PCT,
    CleanPolicy,
    CleanScenario,
    days_to_fill,
    expired_per_day_tb,
    is_clean_day,
    leak_alert_day,
    lock_overhang_tb,
    next_clean_in_days,
    sawtooth_peak_tb,
)
from app.cleaning_presets import CLEAN_GUIDED, LOCK_OUTLIVED, RETRY_DAY, TUESDAYS_CLEAN
from app.constants import value as C
from app.engine import local_compression, simulate, simulate_cleaning
from app.main import app, run_cleaning
from app.models import Scenario
from app.presets import BRANCH, DATACENTER, GUIDED_SCENARIOS, HIGH_CHURN_DB, THIRTY_FULLS
from twinkit.testing import assert_engine_is_pure

WEEKLY = CleanPolicy(clean_every_days=7, clean_weekday=2)
SHIPPED = [BRANCH, DATACENTER, THIRTY_FULLS, HIGH_CHURN_DB] + [
    g.scenario for g in GUIDED_SCENARIOS
]


def branch(days: int) -> Scenario:
    return BRANCH.model_copy(update={"duration_days": days})


def by_hand(scenario: Scenario) -> tuple[float, float]:
    """(S, d) for a no-event estate from the dataset alone: the steady
    footprint and one day's expiry, both with metadata overhead."""
    ds = scenario.dataset
    first = ds.full_tb / local_compression(ds.entropy_pct) * (
        1.0 + C("metadata_overhead_fraction")
    )
    c = ds.daily_change_pct / 100.0
    return first * (1.0 + (scenario.schedule.retention_days - 1) * c), first * c


# --- The default policy is the engine's default path ---------------------------

@pytest.mark.parametrize("i", range(len(SHIPPED)))
def test_default_policy_reproduces_every_shipped_trace(i):
    scenario = SHIPPED[i]
    trace, log, summary = simulate(scenario)
    t2, l2, s2, ledger = simulate_cleaning(scenario, CleanPolicy())
    assert t2 == trace and s2 == summary
    # The cleaning path adds only its own space-alert line to the log.
    assert [e for e in l2 if not e.message.startswith("Space alert")] == log
    assert len(ledger) == len(trace)
    for row in ledger:
        assert row.reclaimable_tb == row.held_by_lock_tb == row.orphaned_by_lock_tb == 0
        assert row.catalog_generations == row.appliance_generations


def test_a_lock_no_longer_than_retention_changes_nothing():
    a = simulate_cleaning(branch(120), WEEKLY)
    b = simulate_cleaning(branch(120), WEEKLY.model_copy(update={"lock_days": 30}))
    assert a[0] == b[0] and a[3] == b[3]


# --- The identity, every day ------------------------------------------------------

POLICIES = [
    CleanPolicy(),
    WEEKLY,
    CleanPolicy(clean_every_days=7, clean_weekday=2, lock_days=45),
    CleanPolicy(clean_every_days=7, clean_weekday=2, lock_days=45, delete_retry="daily"),
    CleanPolicy(clean_every_days=28, clean_weekday=5, lock_days=90, retry_from_day=70),
]


@pytest.mark.parametrize("p", range(len(POLICIES)))
@pytest.mark.parametrize("i", range(len(SHIPPED)))
def test_the_four_buckets_add_up_to_physical_every_day(i, p):
    trace, _log, _summary, ledger = simulate_cleaning(SHIPPED[i], POLICIES[p])
    for st, row in zip(trace, ledger):
        total = (
            row.live_tb + row.reclaimable_tb + row.held_by_lock_tb
            + row.orphaned_by_lock_tb
        )
        # Four figures rounded to 4 places against one rounded to 3.
        assert total == pytest.approx(st.physical_tb, abs=8e-4), row.day
        assert row.appliance_generations == (
            row.catalog_generations + row.held_generations + row.orphaned_generations
        )
        assert st.generations_retained == row.appliance_generations
        assert (row.reclaimed_tb > 0) <= row.clean_ran
        assert row.next_clean_in_days == 0 if row.clean_ran else row.next_clean_in_days > 0


def test_conservation_with_a_policy():
    """physical(t) = physical(t-1) + novel(t) - reclaimed(t), with overhead."""
    ovh = C("metadata_overhead_fraction")
    trace, _l, _s, ledger = simulate_cleaning(LOCK_OUTLIVED_SCENARIO, LOCK_OUTLIVED.cleaning)
    for prev, st, row in zip(trace, trace[1:], ledger[1:]):
        step = st.todays_novel_physical_tb * (1 + ovh) - row.reclaimed_tb
        assert st.physical_tb - prev.physical_tb == pytest.approx(step, abs=2e-3)


LOCK_OUTLIVED_SCENARIO = Scenario(**LOCK_OUTLIVED.model_dump(exclude={"cleaning"}))


# --- Closed forms on BRANCH --------------------------------------------------------

def test_branch_steady_state_and_daily_expiry_by_hand():
    s, d = by_hand(BRANCH)
    assert s == pytest.approx(6.133, abs=5e-4)
    assert d == pytest.approx(0.04754, abs=5e-6)
    assert expired_per_day_tb(s / 1.29, 0.01) == pytest.approx(d)
    trace, _l, _s = simulate(BRANCH)
    assert trace[-1].physical_tb == 6.133
    # The spec's 0.0457 TB is the same figure without overhead.
    assert trace[-1].todays_stranded_tb == 0.0457


def test_weekly_sawtooth_has_a_seven_day_period_and_the_closed_form_peak():
    s, d = by_hand(BRANCH)
    trace, _l, _s, ledger = simulate_cleaning(branch(120), WEEKLY)
    phys = [st.physical_tb for st in trace]
    for day in range(37, 114):
        assert phys[day] == phys[day + 7]
    week = phys[37:44]
    # Expiry is booked before the same day's clean: peak S + d(c-1), not S + dc.
    assert max(week) == pytest.approx(sawtooth_peak_tb(s, d, 7), abs=1e-3) == pytest.approx(6.418, abs=1e-3)
    assert min(week) == pytest.approx(s, abs=1e-3)
    assert max(week) - min(week) == pytest.approx(6 * d, rel=0.01)
    assert max(week) / min(week) - 1 == pytest.approx(0.047, abs=0.001)
    # The trough is the clean day, the peak the day before it.
    assert ledger[37].clean_ran and phys[37] == min(week)
    assert not ledger[43].clean_ran and phys[43] == max(week)
    assert ledger[43].reclaimable_tb == pytest.approx(6 * d, abs=1e-3)
    assert ledger[43].next_clean_in_days == 1


def test_first_reclaim_waits_for_the_clean_day():
    trace, _l, _s, ledger = simulate_cleaning(branch(60), WEEKLY)
    assert [r.day for r in ledger if r.reclaimed_tb > 0][0] == 37
    assert trace[31].gc_reclaimed_tb == 0  # daily path reclaims on day 31
    assert simulate(branch(60))[0][31].gc_reclaimed_tb > 0


def test_lock_with_retry_settles_at_the_overhang():
    s, d = by_hand(BRANCH)
    policy = CleanPolicy(clean_every_days=7, clean_weekday=2, lock_days=45, delete_retry="daily")
    trace, _l, _s, ledger = simulate_cleaning(branch(400), policy)
    floor = s + lock_overhang_tb(d, 30, 45)
    assert floor == pytest.approx(6.846, abs=1e-3)
    tail = [st.physical_tb for st in trace[-14:]]
    assert min(tail) == pytest.approx(floor, abs=1e-3)
    assert max(tail) == pytest.approx(floor + 6 * d, abs=1e-3) == pytest.approx(7.131, abs=1e-3)
    assert ledger[-1].held_generations == 15
    assert all(r.orphaned_by_lock_tb == 0 for r in ledger)
    # With a daily clean the overhang is the whole difference.
    daily = policy.model_copy(update={"clean_every_days": 1})
    assert simulate_cleaning(branch(400), daily)[0][-1].physical_tb == pytest.approx(floor, abs=1e-3)


def test_lock_without_retry_leaks_from_the_first_refused_delete():
    s, d = by_hand(BRANCH)
    policy = CleanPolicy(clean_every_days=7, clean_weekday=2, lock_days=45)
    trace, log, _s, ledger = simulate_cleaning(branch(730), policy)
    # Held from day 31, orphaned from day 46: both take space.
    assert ledger[30].held_by_lock_tb == 0 and ledger[31].held_generations == 1
    assert ledger[45].orphaned_generations == 0 and ledger[46].orphaned_generations == 1
    for day in range(46, 730):
        assert ledger[day].orphaned_by_lock_tb - ledger[day - 1].orphaned_by_lock_tb == pytest.approx(d, abs=3e-4)
        assert ledger[day].held_generations == 15
    for day in range(31, 730):
        assert trace[day].physical_tb == pytest.approx(s + d * (day - 30), abs=2e-3)
        assert ledger[day].reclaimed_tb == 0
    # The 90% alert. The spec's 629 is the days of leak; the day is 30 later.
    days = days_to_fill(s, d, 0.9 * 40.0)
    assert days == pytest.approx(628.3, abs=0.2)
    alert = next(r.day for r in ledger if r.space_alert)
    assert alert == leak_alert_day(s, d, 0.9 * 40.0, 30) == 30 + math.ceil(days) == 659
    assert not 624 <= alert <= 634  # the spec's "day 629 +/- 5" does not hold
    assert trace[alert].capacity_used_pct >= SPACE_ALERT_PCT > trace[alert - 1].capacity_used_pct
    assert ledger[alert].catalog_generations == 30
    assert ledger[alert].appliance_generations == 659
    assert any(e.day == 659 and e.message.startswith("Space alert") for e in log)


def test_the_big_appliance_hides_the_same_leak_for_years():
    """The spec's DD9910 figure, redone: about 3,010 days of leak."""
    default = Scenario()  # 50 TB, 2%/day, 30 days on the DD9910
    s, d = by_hand(default)
    assert s == pytest.approx(48.33, abs=0.01)
    assert d == pytest.approx(0.612, abs=0.001)  # the spec's 0.588 has no overhead
    assert days_to_fill(s, d, 0.9 * 2100.0) == pytest.approx(3010, abs=3)


def test_closed_form_helpers():
    assert sawtooth_peak_tb(10.0, 0.5, 1) == 10.0
    assert sawtooth_peak_tb(10.0, 0.5, 7) == 13.0
    assert lock_overhang_tb(0.5, 30, 30) == 0 == lock_overhang_tb(0.5, 30, 0)
    assert lock_overhang_tb(0.5, 30, 45) == 7.5
    assert days_to_fill(10.0, 0.5, 20.0) == 20
    assert days_to_fill(10.0, 0.0, 20.0) is None
    assert days_to_fill(10.0, 0.5, 9.0) == 0
    assert leak_alert_day(10.0, 0.0, 20.0, 30) is None
    assert [d for d in range(15) if is_clean_day(d, 7, 2)] == [2, 9]
    assert all(is_clean_day(d, 1, 5) for d in range(10))
    assert [next_clean_in_days(d, 7, 2) for d in range(2, 10)] == [0, 6, 5, 4, 3, 2, 1, 0]


# --- The two guided scenarios -------------------------------------------------------

def test_tuesdays_clean_says_what_the_trace_says():
    r = run_cleaning(TUESDAYS_CLEAN)
    assert r.cleaning.steady_tb == 6.133
    assert r.cleaning.expired_per_day_tb == 0.0475
    assert r.cleaning.peak_physical_tb == r.cleaning.closed_form_sawtooth_peak_tb == 6.418
    assert r.cleaning.space_alert_day == -1
    assert [row.daily_clean_tb for row in r.ledger] == [
        st.physical_tb for st in simulate(Scenario(**TUESDAYS_CLEAN.model_dump(exclude={"cleaning"})))[0]
    ]
    text = CLEAN_GUIDED[0].narration[0]
    for figure in ("0.0475 TB", "6.133 TB", "6.418 TB", "4.7%"):
        assert figure in text


def test_lock_outlived_the_catalog_says_what_the_trace_says():
    r = run_cleaning(LOCK_OUTLIVED)
    c = r.cleaning
    assert c.space_alert_day == 659 == c.closed_form_alert_day
    assert c.closed_form_days_to_alert == pytest.approx(628.8, abs=0.1)
    assert c.closed_form_lock_overhang_tb == 0.713
    assert RETRY_DAY == 663
    # Deletes re-sent on day 663; the next clean is day 667.
    assert r.ledger[663].orphaned_by_lock_tb == 0 and r.ledger[663].reclaimable_tb > 29
    assert r.ledger[662].orphaned_generations == 617
    assert r.ledger[667].clean_ran and r.ledger[667].reclaimed_tb == pytest.approx(29.57, abs=0.01)
    assert r.trace[666].physical_tb == c.peak_physical_tb == pytest.approx(36.37, abs=0.01)
    floor = 6.133 + 0.713
    assert r.trace[667].physical_tb == pytest.approx(floor, rel=0.01) == pytest.approx(6.846, abs=1e-3)
    tail = [st.physical_tb for st in r.trace[667:]]
    assert min(tail) == pytest.approx(6.846, abs=1e-3) and max(tail) == pytest.approx(7.131, abs=1e-3)
    assert c.final_held_generations == 15 and c.final_orphaned_generations == 0
    assert any(v.rule_id == "lock-outlives-retention" and v.level == "warning" for v in r.validations)
    text = CLEAN_GUIDED[1].narration[0]
    for figure in ("day 659", "day 663", "day-667", "6.846 TB", "0.0475 TB", "6.133 TB"):
        assert figure in text


# --- HTTP edge -------------------------------------------------------------------------

client = TestClient(app)


def test_cleaning_routes():
    guide = client.get("/api/cleaning").json()
    assert [g["id"] for g in guide["scenarios"]] == ["tuesdays-clean", "lock-outlived-catalog"]
    assert guide["defaultPolicy"] == {
        "cleanEveryDays": 1, "cleanWeekday": 0, "lockDays": 0,
        "deleteRetry": "never", "retryFromDay": None,
    }
    assert guide["spaceAlertPct"] == 90.0 and guide["sources"] and guide["assumptions"]
    novice = client.get("/api/cleaning?level=1").json()["scenarios"][0]["narration"][0]
    expert = client.get("/api/cleaning?level=5").json()["scenarios"][0]["narration"][0]
    assert len(novice) > len(guide["scenarios"][0]["narration"][0]) > len(expert)
    body = guide["scenarios"][0]["scenario"]
    out = client.post("/api/cleaning/simulate", json=body)
    assert out.status_code == 200
    data = out.json()
    assert set(data) == {"validations", "trace", "log", "summary", "ledger", "cleaning"}
    assert len(data["ledger"]) == len(data["trace"]) == 61
    assert "heldByLockTb" in data["ledger"][0] and "nextCleanInDays" in data["ledger"][0]
    # A plain Scenario body is the default policy: /api/simulate's trace.
    plain = {k: v for k, v in body.items() if k != "cleaning"}
    assert client.post("/api/cleaning/simulate", json=plain).json()["trace"] == (
        client.post("/api/simulate", json=plain).json()["trace"]
    )
    assert client.post(
        "/api/cleaning/simulate", json={**plain, "cleaning": {"cleanEveryDays": 0}},
    ).status_code == 422


def test_simulate_does_not_know_about_cleaning():
    """/api/simulate ignores a cleaning policy and serves no ledger."""
    body = TUESDAYS_CLEAN.model_dump(by_alias=True)
    data = client.post("/api/simulate", json=body).json()
    assert "ledger" not in data
    assert data["trace"] == client.post(
        "/api/simulate", json={k: v for k, v in body.items() if k != "cleaning"},
    ).json()["trace"]


def test_cleaning_modules_are_pure():
    assert_engine_is_pure(cleaning_module)
    assert_engine_is_pure(presets_module)


def test_clean_scenario_is_a_scenario():
    assert issubclass(CleanScenario, Scenario)
    assert CleanScenario().cleaning == CleanPolicy()
