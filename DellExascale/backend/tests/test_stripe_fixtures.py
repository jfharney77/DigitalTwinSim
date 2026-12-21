"""frontend/test/stripeGlyphs.test.ts draws from these files (DCI-356), so
they must be what the backend serves; and the two facts the drawing leans on
are properties of the trace."""

from __future__ import annotations

import json
from pathlib import Path

from app.anatomy import ANATOMY
from app.engine import BULK_PHASES, DATA_SERVERS, simulate

FIXTURES = Path(__file__).parents[2] / "frontend" / "test" / "fixtures"


def _read(name: str):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def test_anatomy_fixture_is_the_map():
    anatomy = ANATOMY.model_dump(by_alias=True)
    fixture = _read("anatomy")
    for key in ("name", "width", "height"):
        assert anatomy[key] == fixture[key]
    assert [
        {k: r[k] for k in ("id", "kind", "label", "x", "y", "w", "h")}
        for r in anatomy["regions"]
    ] == fixture["regions"]
    assert [
        {k: p[k] for k in ("id", "kind", "label", "rateKey", "unit")}
        | {"points": [list(pt) for pt in p["points"]]}
        for p in anatomy["flowPaths"]
    ] == [
        {k: p[k] for k in ("id", "kind", "label", "rateKey", "unit", "points")}
        for p in fixture["flowPaths"]
    ]


def test_trace_fixture_is_the_engine():
    fixture = _read("trace")
    states = [s.model_dump(by_alias=True) for s in simulate()]
    assert len(states) == len(fixture)
    assert [{k: s[k] for k in row} for s, row in zip(states, fixture)] == fixture


def test_every_bulk_step_splits_evenly_across_the_servers_streaming():
    """Each pipe is drawn as throughput / servers streaming. That is a whole
    number of Gb/s on every bulk step, and every drawn server is streaming."""
    shares = {}
    for s in simulate():
        if s.phase in BULK_PHASES:
            assert s.data_servers_streaming == len(DATA_SERVERS)
            assert s.throughput_gbps % s.data_servers_streaming == 0, s.phase
            shares[s.phase] = s.throughput_gbps // s.data_servers_streaming
    assert shares == {
        "stripe": 3_000, "feed": 12_000, "checkpoint": 9_000,
        "tier": 2_000, "steady": 12_000,
    }


def test_no_bulk_step_lights_the_metadata_server():
    """The "0 Gb/s of data" tag is drawn on every bulk step; the engine's own
    test_metadata_leaves_the_data_path is the invariant this restates for it."""
    for s in simulate():
        if s.phase in BULK_PHASES:
            assert "metadata" not in s.active_regions, s.phase


def test_the_pipes_never_reach_the_metadata_server():
    """Geometry the drawing relies on: the metadata block ends above the band
    the pipes run in, and the gap the tiered data turns down is real."""
    r = {x.id: x for x in ANATOMY.regions}
    assert r["metadata"].y + r["metadata"].h < r["fanout"].y
    assert r["fabric"].x + r["fabric"].w < r["fanout"].x
    assert r["protocol-object"].x + r["protocol-object"].w <= r["fanout"].x


def test_dells_read_line_is_the_feed_step():
    feed = next(s for s in simulate() if s.phase == "feed")
    assert feed.throughput_gbps == 48_000 == 6 * 8_000
