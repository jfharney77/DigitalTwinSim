"""The latency factors the knee drawing reads (DCI-086).

``SimState`` carries ``latency_ms`` split into the factors the engine already
multiplies: ``service_ms``, ``queue_factor``, ``rebuild_factor`` and
``added_ms``, with ``rho_clamp`` so a drawing stops the curve where the engine
does. These tests hold the identity on every online tick, pin the hours the
drawing was specified against, and keep the frames the frontend's node tests
read (frontend/test/fixtures/knee.json) equal to what the engine emits.

Regenerate the fixture after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsStorage/backend/tests/test_knee.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.constants import value as C
from app.engine import simulate
from app.models import Scenario, SimEvent
from app.presets import GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "knee.json"
)

#: latency_ms is rounded to 3 places and the factors to 6.
TOLERANCE_MS = 0.002

#: The fields frontend/src/kneeLayout.ts reads, in wire names.
KNEE_FIELDS = (
    "tH", "online", "iopsCapacityK", "iopsDemandK", "latencyMs", "saturated",
    "rebuilding", "serviceMs", "queueFactor", "rebuildFactor", "addedMs",
    "rhoClamp",
    # Present on closed-loop frames only (TI-142).
    "littlesN", "pastClamp",
)

#: The longest run kept whole in the fixture (same-load-fuller-array, 14 days);
#: a longer one (snapshot-bill, 90 days) keeps its first hours only.
FIXTURE_MAX_STATES = 337

GUIDED = {g.id: g for g in GUIDED_SCENARIOS}


def scenarios() -> list[tuple[str, Scenario]]:
    return [("default", Scenario())] + [(g.id, g.scenario) for g in GUIDED_SCENARIOS]


@pytest.mark.parametrize("label,scenario", scenarios(), ids=[s[0] for s in scenarios()])
def test_latency_is_the_product_of_its_factors_on_every_online_tick(
    label: str, scenario: Scenario
) -> None:
    trace, _, _ = simulate(scenario)
    online = [s for s in trace if s.online]
    assert online, f"{label}: no online tick to check"
    for s in online:
        product = s.service_ms * s.queue_factor * s.rebuild_factor + s.added_ms
        assert abs(s.latency_ms - product) <= TOLERANCE_MS, (label, s.t_h, s.latency_ms, product)
        assert s.rho_clamp == C("rho_clamp")
        assert s.rebuild_factor in (1.0, C("rebuild_latency_penalty"))
        assert 1.0 <= s.queue_factor <= 1.0 / (1.0 - C("rho_clamp")) + 1e-6
        assert s.service_ms > 0 and s.added_ms >= 0


def test_offline_ticks_emit_zeros() -> None:
    seen = 0
    for label, scenario in scenarios():
        trace, _, _ = simulate(scenario)
        for s in trace:
            if not s.online:
                seen += 1
                assert (s.service_ms, s.queue_factor, s.rebuild_factor, s.added_ms, s.rho_clamp) == (
                    0.0, 0.0, 0.0, 0.0, 0.0), (label, s.t_h)
    # A run that does go offline: more drive failures than the protection survives.
    scn = Scenario(events=[SimEvent(at_h=5, action="fail-drive") for _ in range(4)])
    trace, _, _ = simulate(scn)
    offline = [s for s in trace if not s.online]
    assert offline, "four drive failures in one hour did not take the array offline"
    for s in offline:
        assert (s.service_ms, s.queue_factor, s.rebuild_factor, s.added_ms, s.rho_clamp) == (
            0.0, 0.0, 0.0, 0.0, 0.0), s.t_h
    assert seen + len(offline) > 0


def test_the_rebuild_factor_follows_the_rebuild() -> None:
    trace, _, _ = simulate(GUIDED["scale-out-rebuild"].scenario)
    assert any(s.rebuild_factor == C("rebuild_latency_penalty") for s in trace)
    for s in trace:
        if s.rebuilding:
            assert s.rebuild_factor == C("rebuild_latency_penalty"), s.t_h


def test_the_added_milliseconds_carry_the_srdf_round_trip() -> None:
    trace, _, _ = simulate(GUIDED["sync-distance"].scenario)
    assert any(s.added_ms > 0 for s in trace)
    for s in trace:
        assert s.added_ms >= s.srdf_latency_ms - 1e-3, s.t_h


def test_the_hours_the_drawing_was_specified_against() -> None:
    """DCI-086's acceptance figures, read from the engine."""
    fo, _, _ = simulate(GUIDED["controller-failover"].scenario)
    assert (fo[23].iops_demand_k, fo[23].iops_capacity_k, fo[23].latency_ms) == (400.0, 800.0, 0.13)
    assert (fo[24].iops_demand_k, fo[24].iops_capacity_k, fo[24].latency_ms) == (400.0, 400.0, 3.25)
    h30 = fo[30]
    assert (h30.service_ms, h30.queue_factor, h30.rebuild_factor, h30.added_ms) == (0.065, 50.0, 1.0, 0.0)
    assert (h30.iops_demand_k, h30.iops_capacity_k, h30.latency_ms) == (400.0, 400.0, 3.25)

    knee, _, _ = simulate(GUIDED["find-the-knee"].scenario)
    assert (knee[47].iops_demand_k, knee[47].latency_ms) == (600.0, 0.24)
    assert (knee[50].iops_demand_k, knee[50].iops_capacity_k, knee[50].latency_ms) == (780.0, 800.0, 2.4)
    assert knee[50].queue_factor == 40.0


def build() -> dict:
    out: dict[str, list[dict]] = {}
    for label, scenario in scenarios():
        trace, _, _ = simulate(scenario)
        out[label] = [
            {k: v for k, v in s.model_dump(by_alias=True).items() if k in KNEE_FIELDS}
            for s in trace[:FIXTURE_MAX_STATES]
        ]
    return out


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_frames_are_what_the_engine_emits() -> None:
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.exists(), "frontend/test/fixtures/knee.json is missing; see this file's docstring"
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/knee.json is stale; see this file's docstring"
    )
