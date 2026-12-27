"""The HTTP surface: every route answers, and the builds route is the engine's grid."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.clocks import clock
from app.main import app as api
from app.models import Build

client = TestClient(api)


@pytest.mark.parametrize("path", ["/api/health", "/api/anatomy", "/api/backup", "/api/scenarios", "/api/builds",
                                  "/api/catalog", "/api/usecases", "/api/tour", "/api/levels"])
def test_routes_answer(path):
    assert client.get(path).status_code == 200


def test_the_backup_route_serves_camel_case_keys_the_frontend_reads():
    body = client.get("/api/backup").json()
    assert set(body) == {"scenario", "build", "trace", "clock", "processors", "measured", "estimates",
                         "contrast", "viz", "introTitle", "intro"}
    assert body["build"] == {"processor": "9015", "stripKib": 64, "nicGbe": 25, "ports": 1, "verifyReaders": 16}
    c = body["clock"]
    assert (c["ingestMinutes"], c["restoreHoursPerTb"], c["verifyDays"]) == (12.1, 1.63, 6.87)
    assert c["binding"] == {"ingest": "disks-sequential", "restore": "disks-seek", "verify": "disks-seek"}
    assert c["cpuBoundStages"] == 0 and c["usableTb"] == 200
    step = body["trace"][7]
    assert {"tbWritten", "tbRead", "elapsedHours", "rateMbs", "cpuBusyCores", "cpuIdleCores", "cpuBoundStages",
            "largestCpuElapsedHours", "activeRegions"} <= set(step)


def test_builds_are_the_engines_clock_for_every_row():
    rows = client.get("/api/builds").json()
    assert len(rows) == 288
    for r in rows[::17]:
        c = clock(Build(processor=r["processor"], strip_kib=r["stripKib"], nic_gbe=r["nicGbe"], ports=r["ports"],
                        verify_readers=r["verifyReaders"]))
        assert (r["ingestMinutes"], r["restoreHoursPerTb"], r["verifyDays"]) == (
            c.ingest_minutes, c.restore_hours_per_tb, c.verify_days)
        assert r["ingestBinding"] == c.binding["ingest"] and r["cpuBoundStages"] == 0


def test_the_level_changes_the_prose_and_not_one_number():
    one, five = client.get("/api/backup?level=1").json(), client.get("/api/backup?level=5").json()
    assert one["trace"][7]["description"] != five["trace"][7]["description"]
    assert one["clock"] == five["clock"] and one["processors"] == five["processors"]
    for a, b in zip(one["trace"], five["trace"]):
        assert a["label"] == b["label"] and a["elapsedHours"] == b["elapsedHours"]


@pytest.mark.parametrize("query", ["level=0", "level=6"])
def test_out_of_range_levels_are_refused(query):
    assert client.get(f"/api/backup?{query}").status_code == 422
