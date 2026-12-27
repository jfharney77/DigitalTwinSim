"""The frontend's pipe-drawing tests (frontend/test/pipeLayout.test.ts,
DCI-081) run against frames saved from this engine. This test keeps the saved
file equal to what the engine emits today, so the node tests can never pass on
a stale trace, and it pins the six frames the drawing was specified against.

Regenerate after a deliberate engine change:
    REGEN_FIXTURES=1 backend/.venv/bin/python -m pytest -q -p no:cacheprovider \\
        PhysicsData/backend/tests/test_frontend_fixture.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.anatomy import MAPS
from app.engine import STAGES, simulate
from app.presets import GUIDED_SCENARIOS

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "frontend" / "test" / "fixtures" / "find-the-bottleneck.json"
)

# The hours DCI-081's table reads: the pile in front of process, the hour the
# fix lands, the pile in front of index draining, and the pipe left empty.
HOURS = (60, 119, 120, 130, 150, 155)

# DCI-085: the forecast tile's tests (frontend/test/forecastRange.test.ts) run
# against the days-to-full scenario at the hours its spec table reads: before
# the change, the two fits apart, the fits agreeing again, the expansion, the
# day after it, and the week after it. Only the fields the tile reads.
FORECAST_HOURS = (0, 36, 72, 120, 216, 240, 252, 264, 408)
FORECAST_FIELDS = (
    "tH", "arrayFillPct", "daysToFullForecast", "daysToFullCheck",
    "daysToFullLow", "daysToFullHigh", "forecastStatus", "rateChangeDetectH",
    "forecastErrorDays",
)


def build() -> dict:
    guided = {g.id: g for g in GUIDED_SCENARIOS}
    scenario = guided["find-the-bottleneck"].scenario
    trace, _, _ = simulate(scenario)
    dumped = [s.model_dump(by_alias=True) for s in trace]
    console, _, _ = simulate(guided["tune-the-detector"].scenario)
    days, _, _ = simulate(guided["days-to-full"].scenario)
    days_dumped = [s.model_dump(by_alias=True) for s in days]
    return {
        "map": MAPS[scenario.config.product].model_dump(by_alias=True),
        "workload": scenario.workload.model_dump(by_alias=True),
        "events": [e.model_dump(by_alias=True) for e in scenario.events],
        "frames": {str(h): dumped[h] for h in HOURS},
        # Every frame's rates and backlogs, so the scale is taken from the
        # whole trace the way the page takes it.
        "series": [
            {"stageRatesTbh": d["stageRatesTbh"], "stageBacklogsTb": d["stageBacklogsTb"]}
            for d in dumped
        ],
        "scale": {
            "maxRate": max(
                [scenario.workload.raw_arrival_tbh]
                + [d["stageRatesTbh"][s] for d in dumped for s in STAGES]
            ),
            "pileRef": max(d["stageBacklogsTb"][s] for d in dumped for s in STAGES),
        },
        "consoleFrame": console[60].model_dump(by_alias=True),
        "forecastFrames": {
            str(h): {k: days_dumped[h][k] for k in FORECAST_FIELDS}
            for h in FORECAST_HOURS
        },
    }


def _text(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"


def test_the_saved_frames_are_what_the_engine_emits():
    data = build()
    if os.environ.get("REGEN_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(_text(data), encoding="utf-8")
    assert FIXTURE.read_text(encoding="utf-8") == _text(data), (
        "frontend/test/fixtures/find-the-bottleneck.json is stale; "
        "see this file's docstring"
    )


def test_the_six_frames_read_as_the_spec_table():
    """DCI-081's table, so the drawing's acceptance numbers are the engine's."""
    frames = build()["frames"]
    table = {
        60: ({"process": 122.0}, "process", "process", 6.0, 20.3),
        119: ({"process": 240.0}, "process", "process", 6.0, 40.0),
        120: ({"process": 212.0, "index": 21.0}, "index", "index", 15.0, 15.5),
        130: ({"index": 163.0}, "index", "index", 15.0, 10.9),
        150: ({"index": 23.0}, "index", "index", 15.0, 1.5),
        155: ({}, "index", "arrival", 8.0, 0.0),
    }
    for hour, (piles, bottleneck, limiter, throughput, lag) in table.items():
        f = frames[str(hour)]
        assert {s: v for s, v in f["stageBacklogsTb"].items() if v > 0} == piles, hour
        assert (f["bottleneck"], f["limiter"]) == (bottleneck, limiter), hour
        assert (f["throughputTbh"], f["freshnessLagH"]) == (throughput, lag), hour


def test_the_forecast_frames_read_as_the_spec_table():
    """DCI-085's table as the engine emits it. The spec's 24 h column was
    fitted from the rounded trace and reads 16.8 at t = 72; the engine's own
    check fit, on the unrounded fill, is 16.7 (the truth is 16.72)."""
    frames = build()["forecastFrames"]
    table = {
        # hour: (168 h fit, 24 h fit, low, high, status)
        0: (999.0, 999.0, 999.0, 999.0, "steady"),
        36: (148.5, 148.5, 148.5, 148.5, "steady"),
        72: (39.3, 16.7, 16.7, 39.3, "rate-changed"),
        120: (22.5, 14.7, 14.7, 22.5, "rate-changed"),
        216: (10.7, 10.7, 10.7, 10.7, "steady"),
        240: (23.7, 23.7, 23.7, 23.7, "rebaselined"),
        252: (23.2, 23.2, 23.2, 23.2, "rebaselined"),
        264: (22.7, 22.7, 22.7, 22.7, "steady"),
        408: (16.7, 16.7, 16.7, 16.7, "steady"),
    }
    for hour, row in table.items():
        f = frames[str(hour)]
        assert (
            f["daysToFullForecast"], f["daysToFullCheck"], f["daysToFullLow"],
            f["daysToFullHigh"], f["forecastStatus"],
        ) == row, hour
        assert f["rateChangeDetectH"] == (4.0 if hour >= 52 else 0.0), hour
