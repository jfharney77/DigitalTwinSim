"""The month's data against a cap (TI-073)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import datacap
from app.datacap import binding_rung, gb_per_hour, hours_to_cap, month_gb, rows
from app.engine import BITRATE_4K, BITRATE_ADAPTED
from app.main import app
from app.scenarios import BITRATE_FLOOR
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_the_datacap_module_is_as_pure_as_the_engine():
    assert_engine_is_pure(datacap, also_ban=("random",))


def test_an_hour_of_the_4k_stream_is_18_9_gb_and_100_hours_are_1890():
    assert gb_per_hour(42_000_000) == 18.9
    assert month_gb(100, 42_000_000) == 1890


def test_a_1200_gb_cap_runs_out_after_63_49_hours():
    assert round(hours_to_cap(1200, 0, 42_000_000), 2) == 63.49
    assert hours_to_cap(1200, 1200, 42_000_000) == 0
    assert hours_to_cap(1200, 5000, 42_000_000) == 0


def test_nvidia_s_requirement_is_the_upper_figure_of_20_25_gb_an_hour():
    top = rows(100, 1200, 0)[0]
    assert top.required_mbps == 45
    assert top.required_gb_per_hour == 20.25
    assert top.required_month_gb == 2025
    assert top.required_month_gb > top.month_gb


def test_the_rungs_are_the_engine_s_own_and_a_lower_rung_never_raises_the_month():
    table = rows(100, 1200, 0)
    assert [r.bitrate_mbps * 1e6 for r in table] == [BITRATE_4K, BITRATE_ADAPTED, BITRATE_FLOOR]
    for hours in (0, 1, 37.5, 100, 744):
        months = [r.month_gb for r in rows(hours, 1200, 0)]
        assert months == sorted(months, reverse=True)


def test_the_binding_rung_is_the_best_one_that_fits():
    assert binding_rung(rows(100, 2000, 0)) == "4k120"
    assert binding_rung(rows(100, 1200, 0)) == "1080p120"  # 810 GB
    assert binding_rung(rows(100, 600, 0)) == "720p60"  # 540 GB
    assert binding_rung(rows(100, 500, 0)) is None
    assert binding_rung(rows(100, 1200, 500)) == "720p60"


def test_the_route_takes_the_reader_s_inputs_and_refuses_negative_ones():
    default = client.get("/api/datacap").json()
    assert (default["hours"], default["capGb"], default["otherGb"]) == (100, 1200, 0)
    assert default["rows"][0]["monthGb"] == 1890
    assert default["binding"] == "1080p120"
    body = client.get("/api/datacap?hours=50&capGb=1200&otherGb=300").json()
    assert body["rows"][0]["monthGb"] == 945
    assert body["rows"][0]["fitsCap"] is False
    assert client.get("/api/datacap?hours=-1").status_code == 422
    assert client.get("/api/datacap?capGb=-1").status_code == 422
