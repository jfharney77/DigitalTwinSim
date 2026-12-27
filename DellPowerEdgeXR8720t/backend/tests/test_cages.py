"""DCI-311: each cage's job, the transport links, and the frontend's fixture.

Rewrite the fixture with ``WRITE_FIXTURES=1 pytest DellPowerEdgeXR8720t``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import cages as cages_module
from app.anatomy import ANATOMY
from app.cages import SPARE, TRANSPORT, cage_jobs, job_counts, transport_links_up
from app.engine import (
    EMBEDDED,
    PORTS_PER_REGION,
    SITE,
    SLED,
    fronthaul_ports_needed,
    simulate,
    site_arithmetic,
)
from app.main import app
from app.scenarios import SCENARIOS, simulate_scenario

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "cages.json"
SCENARIO_IDS = [s.id for s in SCENARIOS]


def test_the_module_is_pure():
    assert_engine_is_pure(cages_module)


def test_the_counts_are_the_engines():
    jobs = cage_jobs()
    counts = job_counts(jobs)
    fronthaul = sum(n for job, n in counts.items() if job.startswith("fh-"))
    assert fronthaul == fronthaul_ports_needed(SITE) == 18
    assert [counts[f"fh-{s}"] for s in (1, 2, 3)] == [6, 6, 6]
    assert counts[TRANSPORT] == SITE["transport_ports"] == 2
    assert counts[SPARE] == 4
    assert sum(counts.values()) == SLED["ports"] == 24
    a = site_arithmetic()
    assert fronthaul == a.fronthaul_ports_needed
    assert counts[SPARE] == a.sled_ports - a.ports_needed


def test_every_region_has_its_own_cage_count_and_the_spec_order():
    jobs = cage_jobs()
    assert {r: len(c) for r, c in jobs.items()} == PORTS_PER_REGION
    assert set(jobs) <= {r.id for r in ANATOMY.regions}
    assert jobs["ocp-1"] == ["fh-1"] * 6 + ["fh-2"] * 2
    assert jobs["ocp-2"] == ["fh-2"] * 4 + ["fh-3"] * 4
    assert jobs[EMBEDDED] == ["fh-3"] * 2 + [TRANSPORT] * 2 + [SPARE] * 4


def test_a_site_that_does_not_fit_is_refused():
    with pytest.raises(ValueError):
        cage_jobs({**SITE, "sectors": 5})
    # An exact fit leaves no spare cage.
    full = cage_jobs({**SITE, "radios_per_sector": 7, "transport_ports": 3})
    assert SPARE not in job_counts(full) and job_counts(full)[TRANSPORT] == 3
    # A second radio per sector's worth of ports is recomputed, not typed.
    small = cage_jobs({**SITE, "sectors": 2})
    assert job_counts(small) == {"fh-1": 6, "fh-2": 6, TRANSPORT: 2, SPARE: 10}


def test_transport_links_follow_the_frequency_lock():
    trace = simulate()
    assert [transport_links_up(s) for s in trace] == [0, 0, 0, 0, 2, 2, 2, 2, 2]
    for sid in SCENARIO_IDS:
        for s in simulate_scenario(sid):
            assert transport_links_up(s) == 2 * s.frequency_locked


def test_the_route_serves_it_and_the_trace_is_untouched():
    client = TestClient(app)
    body = client.get("/api/cages").json()
    assert body["cageJobs"] == cage_jobs()
    assert body["sectors"] == SITE["sectors"]
    assert list(body["transportLinksUp"]) == SCENARIO_IDS
    assert body["orderIsIllustrative"] is True
    step = client.get("/api/cellsite").json()["trace"][4]
    assert "transportLinksUp" not in step and "cageJobs" not in step


def test_the_glyph_fixture_is_the_engines():
    fields = {"step", "phase", "frequency_locked", "timing_locked", "fronthaul_links_up",
              "sectors_on_air", "unsynced_sectors", "in_holdover"}
    want = {
        "cages": TestClient(app).get("/api/cages").json(),
        "traces": {
            sid: [s.model_dump(by_alias=True, include=fields) for s in simulate_scenario(sid)]
            for sid in SCENARIO_IDS
        },
        "regions": [r.model_dump(by_alias=True, include={"id", "label", "x", "y", "w", "h"})
                    for r in ANATOMY.regions],
    }
    if os.environ.get("WRITE_FIXTURES"):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(want, indent=1) + "\n")
    assert json.loads(FIXTURE.read_text()) == want
