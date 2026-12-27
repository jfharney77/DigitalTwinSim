"""The voucher-missing scenario (TI-034): what must hold while one device waits."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.voucher as voucher_module
from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import leveled
from app.main import app
from app.voucher import (
    COMPARISON,
    LATE,
    RENDEZVOUS,
    VOUCHER_INFO,
    VOUCHER_MISSING,
    simulate_voucher_missing,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "crated", "power", "looking", "attest", "onboard", "waiting",
    "registered", "proving", "claimed", "managed",
]
MAP = ANATOMY.model_copy(update={"regions": [*ANATOMY.regions, RENDEZVOUS]})
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=MAP)
TRACE = simulate_voucher_missing()


def _until(phase: str):
    return TRACE[: [s.phase for s in TRACE].index(phase)]


def test_trace_invariants():
    assert_trace_invariants(TRACE, PROFILE)
    assert_deterministic(simulate_voucher_missing)
    assert_engine_is_pure(voucher_module)


def test_the_late_device_is_given_nothing_before_it_is_registered():
    for s in _until("registered"):
        assert not s.endpoint_trust[LATE], s.phase
        assert LATE not in s.deployed_to, s.phase
        if s.phase in ("attest", "onboard"):
            assert LATE not in s.active_regions, s.phase
    for s in TRACE:
        assert all(s.endpoint_trust[e] for e in s.deployed_to), s.phase


def test_one_on_site_act_and_nothing_quarantined_or_returned():
    for s in TRACE:
        assert s.operator_actions == (0 if s.step == 0 else 1)
        assert s.failed_endpoints == [] and s.recovery_actions == 0
    assert [s.central_actions for s in TRACE] == [
        0 if s.step < len(_until("registered")) else 1 for s in TRACE
    ]


def test_three_serve_while_one_waits():
    waiting = next(s for s in TRACE if s.phase == "waiting")
    assert waiting.endpoints_online == 3
    assert waiting.waiting_endpoints == [LATE]
    assert LATE not in waiting.deployed_to and len(waiting.deployed_to) == 3
    counts = [len(s.waiting_endpoints) for s in TRACE]
    assert counts == sorted(counts[:-2]) + [0, 0] and max(counts) == 1


def test_the_end_state_is_the_happy_paths():
    good, late = simulate()[-1], TRACE[-1]
    assert (late.phase, late.endpoints_online, late.progress_percent) == (
        good.phase, good.endpoints_online, good.progress_percent
    )
    assert all(late.endpoint_trust.values())
    assert late.elapsed_seconds > good.elapsed_seconds


def test_the_three_keep_the_happy_paths_clock():
    happy = {s.phase: s.elapsed_seconds for s in simulate()}
    for phase in ("crated", "power", "attest", "onboard"):
        assert next(s for s in TRACE if s.phase == phase).elapsed_seconds == happy[phase]


def test_the_wait_is_shown_and_stops():
    waited = [s.waiting_seconds for s in TRACE]
    assert waited == sorted(waited)
    assert waited[-1] == waited[-2] > 0


def test_the_map_block_fits_and_is_scenario_only():
    assert all(r.id != RENDEZVOUS.id for r in ANATOMY.regions)
    for r in ANATOMY.regions:
        assert (
            r.x + r.w <= RENDEZVOUS.x or RENDEZVOUS.x + RENDEZVOUS.w <= r.x
            or r.y + r.h <= RENDEZVOUS.y or RENDEZVOUS.y + RENDEZVOUS.h <= r.y
        ), f"rendezvous overlaps {r.id}"


def test_the_scenario_says_what_is_not_known():
    assert "Not known" in VOUCHER_INFO.illustrative
    assert all(s.url.startswith("https://") for s in VOUCHER_INFO.sources)


@pytest.mark.parametrize("level", [1, 3, 5])
def test_served_with_its_map_block_and_two_row_comparison(level):
    body = TestClient(app).get(
        f"/api/onboard?scenario={VOUCHER_MISSING}&level={level}"
    ).json()
    assert [r["id"] for r in body["extraRegions"]] == ["rendezvous"]
    assert len(body["comparison"]) == len(COMPARISON) == 2
    assert body["trace"][-1]["centralActions"] == 1
    assert len(body["trace"]) == len(TRACE)


def test_prose_changes_with_level_and_runs_the_right_way():
    low, mid, high = (
        [leveled(s, n).description for s in TRACE] for n in (1, 3, 5)
    )
    for a, b, c in zip(low[1:], mid[1:], high[1:]):
        assert len(a) > len(c) and a != b and b != c
    assert leveled(RENDEZVOUS, 1).description != leveled(RENDEZVOUS, 5).description
    assert leveled(VOUCHER_INFO, 1).intro != leveled(VOUCHER_INFO, 5).intro
