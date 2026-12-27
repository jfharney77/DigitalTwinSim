"""The approval wait by who can answer (DCI-229). The table is pinned twice:
the exact figures the twin serves, and a seeded simulation as the independent
check. The presets, arrivals and reply distribution are estimates."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import coverage as cov
from app.engine import simulate
from app.main import app
from app.usecases import USE_CASES
from twinkit.testing import (
    TraceProfile,
    assert_engine_is_pure,
    assert_trace_invariants,
)

from .test_engine import PROFILE

client = TestClient(app)

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "scg_approval_tables.py"
_spec = importlib.util.spec_from_file_location("scg_approval_tables", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

#: (mean, median, p90, within 30 min) as served: any hour of the week.
SERVED = {
    ("office", 18): (857, 444, 2748, 0.245),
    ("office", 9): (842, 426, 2730, 0.294),
    ("extended", 18): (186, 42, 552, 0.444),
    ("rota", 18): (18, 12.5, 41.4, 0.811),
    ("rota", 30): (30, 21, 69, 0.632),
}
#: The same rows from 200,000 seeded requests (seed 229): means to the minute.
SEEDED_MEANS = {
    ("office", 18): 860, ("office", 9): 845, ("extended", 18): 187,
    ("rota", 18): 18, ("rota", 30): 30,
}


def test_the_served_table():
    for (c, reply), (mean, median, p90, within) in SERVED.items():
        s = cov.exact_distribution(c, reply)
        assert round(s.mean_min) == mean, (c, reply, s)
        assert s.median_min == pytest.approx(median, rel=0.01)
        assert s.p90_min == pytest.approx(p90, rel=0.01)
        assert s.within_30 == pytest.approx(within, abs=0.001)


@pytest.mark.parametrize("row", sorted(SEEDED_MEANS))
def test_a_seeded_simulation_agrees(row):
    c, reply = row
    s = tool.sampled(cov.COVERAGES[c], reply, tool.REQUESTS, tool.SEED)
    exact = cov.exact_distribution(c, reply)
    assert round(s["mean_min"]) == SEEDED_MEANS[row]
    assert s["mean_min"] == pytest.approx(exact.mean_min, rel=0.01)
    assert s["median_min"] == pytest.approx(exact.median_min, rel=0.02)
    assert s["p90_min"] == pytest.approx(exact.p90_min, rel=0.02)


def test_under_a_rota_the_mean_is_the_reply_itself():
    """Nothing is uncovered, so the mean is the mean reply: 18, not the 19 the
    DCI-229 table printed."""
    assert cov.exact_distribution("rota", 18).mean_min == pytest.approx(18, abs=0.05)
    assert cov.exact_distribution("rota", 30).mean_min == pytest.approx(30, abs=0.05)


def test_who_is_on_the_list_matters_more_than_how_fast_they_reply():
    office = cov.exact_distribution("office", 18).mean_min
    faster = cov.exact_distribution("office", 9).mean_min
    extended = cov.exact_distribution("extended", 18).mean_min
    rota = cov.exact_distribution("rota", 18).mean_min
    assert office - faster < 20
    assert office - extended > 10 * 60 and extended - rota > 2 * 60


def test_coverage_hours():
    hours = {k: c.minutes_per_week / 60 for k, c in cov.COVERAGES.items()}
    assert hours == {"office": 50, "extended": 91, "rota": 168}
    assert all(c.source == "estimate" for c in cov.COVERAGES.values())


def test_friday_evening_waits_for_monday():
    office = cov.COVERAGES["office"]
    friday = cov.parse_request_at("Fri 19:00")
    assert cov.next_covered(friday, office) == cov.WEEK + 8 * 60
    wait = cov.wait_minutes(friday, office, 18)
    assert wait == 3678 and wait >= 3660


def test_under_a_rota_the_wait_is_the_reply_exactly():
    rota = cov.COVERAGES["rota"]
    for t in range(0, cov.WEEK, 97):
        assert cov.wait_minutes(t, rota, 18) == 18


def test_a_reply_can_straddle_the_end_of_a_shift():
    office = cov.COVERAGES["office"]
    # Ten minutes left on Tuesday, the other eight on Wednesday morning.
    assert cov.wait_minutes(cov.parse_request_at("tue-1750"), office, 18) == 10 + 14 * 60 + 8


def test_request_times_parse_and_junk_does_not():
    assert cov.parse_request_at("Fri 19:00") == cov.parse_request_at("fri-1900")
    assert cov.parse_request_at("Friday 19:00") == 4 * cov.DAY + 19 * 60
    for junk in ("", "19:00", "fri", "fri-2500", "xyz-1000"):
        with pytest.raises(ValueError):
            cov.parse_request_at(junk)


def test_the_default_request_is_today_s_trace():
    assert cov.reply_minutes() == 18
    assert cov.simulate_request() == simulate()
    default = client.get("/api/support").content
    for query in ("coverage=office", "requestAt=Tue%2010:00", "coverage=rota&requestAt=sun-0300"):
        assert client.get(f"/api/support?{query}").content == default, query


def test_only_the_wait_and_the_later_clock_move():
    base, late = simulate(), cov.simulate_request("office", "fri-1900")
    i = next(s.step for s in base if s.approval_wait_minutes)
    for a, b in zip(base, late):
        shift = 3678 - 18 if a.step >= i else 0
        assert b.elapsed_minutes == a.elapsed_minutes + shift
        assert b.approval_wait_minutes == (3678 if a.step >= i else 0)
        if a.step not in (i, len(base) - 1):
            assert b.description == a.description
        assert (b.label, b.active_flows, b.session_status) == (a.label, a.active_flows, a.session_status)


def test_a_lapsed_timeout_is_a_refusal_and_no_session():
    trace = cov.simulate_request("office", "fri-1900", 60)
    last = trace[-1]
    assert (last.sessions_requested, last.sessions_approved, last.sessions_opened) == (1, 0, 0)
    assert last.session_status == "denied"
    assert last.approval_wait_minutes == 60
    assert "session" not in {s.phase for s in trace}
    assert last.part_status == "installed" and last.case_status == "closed"
    phases = [p for p in PROFILE.phases if p not in ("tunnel", "session")]
    assert_trace_invariants(trace, TraceProfile(phases=phases, anatomy=PROFILE.anatomy))
    # Answered inside the limit, nothing is refused.
    assert cov.simulate_request("rota", "fri-1900", 60) == simulate()


def test_nothing_comes_in_on_any_variant():
    for c in cov.COVERAGES:
        for at in cov.REQUEST_CHOICES:
            for limit in (None, *cov.TIMEOUT_CHOICES):
                for s in cov.simulate_request(c, at, limit):
                    assert s.inbound_connections_from_dell == 0, (c, at, limit, s.step)
                    assert s.inbound_firewall_ports_opened == 0
                    assert s.sessions_without_policy_approval == 0


def test_bad_queries():
    assert client.get("/api/support?coverage=nights").status_code == 404
    assert client.get("/api/support?requestAt=teatime").status_code == 422
    assert client.get("/api/support?timeout=0").status_code == 422


def test_the_table_endpoint_and_what_it_says_about_itself():
    data = client.get("/api/coverage").json()
    assert len(data["rows"]) == 10
    assert {r["arrivals"] for r in data["rows"]} == {"any-hour", "business-hours"}
    assert "estimates" in data["note"] and "not a Policy Manager setting" in data["note"]
    assert [s["url"] for s in data["sources"]] == [cov.REQUESTS_URL, cov.POLICIES_URL]


def test_the_use_case_quotes_the_table():
    """Each rounded figure in the use case, recomputed."""
    (uc,) = [u for u in USE_CASES if u.id == "who-can-approve"]
    text = json.dumps(uc.model_dump())
    office = cov.exact_distribution("office", 18)
    assert round(office.mean_min / 60) == 14 and "about 14 hours" in text
    assert office.p90_min > 45 * 60 and "more than 45 hours" in text
    assert round(cov.exact_distribution("extended", 18).mean_min / 60) == 3
    assert round(office.mean_min - cov.exact_distribution("office", 9).mean_min) == 15
    assert round(100 * cov.share_refused("office", 18, 1440)) == 23 and "about 23" in text
    assert round(100 * cov.share_refused("office", 18, 60)) == 70 and "about 70" in text
    assert round(cov.exact_distribution("office", 18, "business-hours").mean_min) == 60
    assert not re.search(r"Policy Manager (schedule|rota) setting", text)


def test_the_module_is_pure():
    assert_engine_is_pure(cov)
