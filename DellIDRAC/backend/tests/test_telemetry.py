"""DCI-284: what a telemetry reporting interval costs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import telemetry as tm
from app.main import app
from app.models import TelemetryRequest
from twinkit.testing import assert_engine_is_pure

FIXTURE = Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "telemetry.json"


def test_the_model_is_pure():
    assert_engine_is_pure(tm)


def test_the_specs_wire_table():
    """0.800 / 0.160 / 0.013 Mb/s a server; 3.84% of 1 GbE at 48 servers."""
    assert tm.per_server_mbps(1) == 0.8
    assert tm.per_server_mbps(5) == 0.16
    assert round(tm.per_server_mbps(60), 3) == 0.013
    assert round(48 * tm.per_server_mbps(1), 1) == 38.4
    assert round(tm.uplink_share(1), 4) == 0.0384
    assert round(tm.uplink_share(5), 4) == 0.0077
    assert round(tm.uplink_share(60), 4) == 0.0006


def test_the_specs_fleet_figures_and_the_ones_the_paper_gives():
    """The spec pinned 48.4 GB a day at a recalled 1.4 bytes a sample. The
    Gorilla paper, read on 2026-12-19, says 1.37, so the twin serves 47.3."""
    b = tm.budget(1, 1000)
    assert b.samples_per_s == 400_000
    assert b.json_mb_per_s == 100
    assert b.json_tb_per_day == 8.64
    assert b.collector_cores == 1.0
    spec = tm.stored_gb_per_day(1, 1000, tm.SPEC_STORED_BYTES_PER_SAMPLE)
    assert round(spec, 1) == 48.4
    assert round(tm.BYTES_PER_VALUE / tm.SPEC_STORED_BYTES_PER_SAMPLE) == 179
    assert tm.STORED_BYTES_PER_SAMPLE == 1.37
    assert round(b.stored_gb_per_day, 1) == 47.3
    assert b.wire_to_stored == 182.5


def test_one_second_is_not_an_interval_idrac_takes():
    """The spec's headline interval. Dell's papers allow 10 s, or 5 s on 4.00."""
    assert (tm.IDRAC_FLOOR_S, tm.IDRAC_FLOOR_EARLIER_S, tm.IDRAC_RECOMMENDED_S) == (10, 5, 60)
    for interval in (1, 5):
        b = tm.budget(interval, 1000)
        assert not b.settable and b.verdict_id == "idrac-minimum"
    at_floor = tm.budget(10, 1000)
    assert at_floor.settable and at_floor.verdict_id == "fits"
    assert at_floor.per_server_mbps == 0.08
    assert at_floor.json_tb_per_day == 0.864
    assert at_floor.stored_gb_per_day == 4.735
    assert round(at_floor.uplink_share, 5) == 0.00384


@pytest.mark.parametrize("interval", range(1, 301))
def test_the_network_is_the_last_limit_at_every_interval(interval):
    found = tm.limits(interval, 1000)
    assert [limit.id for limit in found] == ["idrac-minimum", "storage", "parse", "network"]
    assert tm.budget(interval, 1000).binding_limit == "idrac-minimum"
    assert not found[-1].binds


def test_where_each_limit_breaks_with_the_defaults():
    """Seconds, at 1,000 servers. The spec put parsing ahead of storage; with
    eight cores and 30 days on 2 TB, storage breaks first."""
    by_id = {limit.id: limit.breaks_at_s for limit in tm.limits(10, 1000)}
    assert by_id == {"idrac-minimum": 10.0, "storage": 0.7102, "parse": 0.125, "network": 0.0384}


def test_breaks_at_is_where_the_share_reaches_one():
    for fleet in tm.FLEETS:
        for limit in tm.limits(10, fleet):
            if limit.id == "idrac-minimum":
                continue
            assert limit.breaks_at_s == pytest.approx(limit.share * 10, abs=1e-4)
            assert limit.binds == (limit.share > 1)


def test_a_large_fleet_meets_the_disk_before_the_idrac_floor():
    assert tm.budget(10, 10_000).verdict_id == "fits"
    big = tm.budget(10, 50_000)
    assert (big.binding_limit, big.verdict_id) == ("storage", "storage")
    assert tm.budget(60, 50_000).verdict_id == "fits-downstream-first"
    huge = tm.budget(10, 100_000)
    assert [limit.id for limit in huge.limits if limit.binds] == ["storage", "parse"]


def test_every_cost_goes_as_one_over_the_interval():
    one = tm.budget(10, 1000)
    for interval in (20, 30, 60, 120, 300):
        other = tm.budget(interval, 1000)
        k = interval / 10
        for field in ("per_server_mbps", "json_tb_per_day", "stored_gb_per_day", "collector_cores"):
            assert getattr(other, field) * k == pytest.approx(getattr(one, field), rel=2e-2)


def test_a_report_carries_every_poll_dells_example():
    """5 s polls in a 60 s report: 12 samples, and the bytes of a 5 s interval."""
    assert tm.samples_per_report(5, 60) == 12
    polled = tm.budget(60, 1000, 5)
    assert polled.samples_per_report == 12 and polled.sample_period_s == 5
    assert polled.per_server_mbps == tm.budget(5, 1000).per_server_mbps
    assert polled.settable  # the floor is on the report interval


def test_the_sample_report_measurement():
    """Dell's sample PowerMetrics report (June 2020 paper, appendix C), typed
    in and measured as compact JSON."""
    ids = [
        ("SystemHeadRoomInstantaneous", "642"), ("SystemInputPower", "108"),
        ("SystemOutputPower", "94"), ("SystemPowerConsumption", "108"),
        ("TotalCPUPower", "58.0"), ("TotalFanPower", "4.890625"),
        ("TotalMemoryPower", "2.0"), ("TotalPciePower", "0.0"),
        ("TotalStoragePower", "13.2001953125"),
    ]
    values = [
        {
            "MetricId": i, "Timestamp": "2020-02-03T20:10:24-06:00", "MetricValue": v,
            "Oem": {"Dell": {"ContextID": "PowerMetrics", "Label": "PowerMetrics " + i}},
        }
        for i, v in ids
    ]
    report = {
        "@odata.type": "#MetricReport.v1_2_0.MetricReport",
        "@odata.context": "/redfish/v1/$metadata#MetricReport.MetricReport",
        "@odata.id": "/redfish/v1/TelemetryService/MetricReports/PowerMetrics",
        "Id": "PowerMetrics",
        "Name": "Power Metrics Metric Report",
        "ReportSequence": "1",
        "MetricReportDefinition": {
            "@odata.id": "/redfish/v1/TelemetryService/MetricReportDefinitions/PowerMetrics"
        },
        "Timestamp": "2020-02-03T20:10:58-06:00",
        "MetricValues": values,
        "MetricValues@odata.count": 9,
    }
    compact = lambda o: len(json.dumps(o, separators=(",", ":")))  # noqa: E731
    assert round(sum(compact(v) for v in values) / 9) == tm.SAMPLE_VALUE_BYTES == 179
    assert compact(report) == tm.SAMPLE_REPORT_BYTES == 2080
    assert tm.SAMPLE_VALUE_BYTES < tm.BYTES_PER_VALUE
    assert round(tm.SAMPLE_REPORT_BYTES / 9) == 231 < tm.BYTES_PER_VALUE


def test_the_daily_model_is_oversampled_at_every_allowed_interval():
    allowed = [i for i in tm.INTERVALS if i >= tm.IDRAC_FLOOR_S]
    ratios = [tm.DAILY_MODEL_INTERVAL_S // i for i in allowed]
    assert (min(ratios), max(ratios)) == (288, 8640)


def test_every_input_says_what_it_rests_on():
    assert {i.basis for i in tm.INPUTS} <= {"estimate", "published"}
    assert all(i.label and i.unit for i in tm.INPUTS)
    cited = {s.url for s in tm.SOURCES}
    assert all(f.source.url in cited for f in tm.FLOORS)
    assert all("dell" in f.source.url for f in tm.FLOORS)


def test_the_route_and_its_levels():
    client = TestClient(app)
    got = client.get("/api/telemetry").json()
    assert got["request"] == {"interval": 10, "fleet": 1000, "poll": None, "level": 3}
    assert got["budget"]["verdictId"] == "fits"
    assert [r["intervalS"] for r in got["rows"]] == list(tm.INTERVALS)
    assert {v["id"] for v in got["verdicts"]} >= {r["verdictId"] for r in got["rows"]}
    novice = client.get("/api/telemetry?level=1").json()
    assert novice["budget"] == got["budget"] and novice["rows"] == got["rows"]
    assert novice["intro"] != got["intro"]
    one = client.get("/api/telemetry?interval=1&fleet=1000").json()
    assert one["budget"]["perServerMbps"] == 0.8
    assert client.get("/api/telemetry?interval=0").status_code == 422
    assert client.get("/api/telemetry?interval=301").status_code == 422


def _fixture():
    response = tm.telemetry(TelemetryRequest())
    grid = [
        tm.budget(interval, fleet).model_dump(by_alias=True)
        for fleet in tm.FLEETS
        for interval in tm.INTERVALS
    ]
    return {
        "inputs": {i.id: i.value for i in response.inputs},
        "floorS": tm.IDRAC_FLOOR_S,
        "intervals": list(tm.INTERVALS),
        "fleets": list(tm.FLEETS),
        "grid": [{"fleet": fleet, "budget": b} for b, fleet in zip(
            grid, [f for f in tm.FLEETS for _ in tm.INTERVALS])],
    }


def test_the_frontend_fixture_matches_the_model():
    """frontend/test/telemetry.test.ts runs the browser's copy of this
    arithmetic against the same grid."""
    assert json.loads(FIXTURE.read_text()) == _fixture()
