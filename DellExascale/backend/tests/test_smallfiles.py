"""DCI-269: throughput is min(data servers, opens a second times file size)."""

import pytest
from fastapi.testclient import TestClient

import app.smallfiles as sf
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_module_is_pure():
    assert_engine_is_pure(sf)


def test_data_rate_is_the_engines():
    peak = max(s.throughput_gbps for s in simulate())
    assert sf.DATA_BYTES_PER_S == peak * 1e9 / 8 == 6e12


@pytest.mark.parametrize("rate,size", [(100_000, 60e6), (500_000, 12e6), (2_000_000, 3e6)])
def test_crossover_table(rate, size):
    assert sf.crossover_bytes(rate) == size
    assert sf.throughput(size, rate) == sf.DATA_BYTES_PER_S
    assert sf.throughput(size * 0.99, rate) < sf.DATA_BYTES_PER_S


def test_throughput_table():
    rows = sf.small_files().rows
    assert [r.throughput_bytes_per_s for r in rows] == [55e9, 500e9, 6e12, 6e12, 6e12]
    assert [round(r.share * 100, 2) for r in rows] == [0.92, 8.33, 100, 100, 100]
    assert [r.bound for r in rows] == ["metadata", "metadata", "data", "data", "data"]


def test_curve_is_the_min_and_never_falls():
    r = sf.small_files(200_000)
    ys = [p.throughput_bytes_per_s for p in r.curve]
    assert ys == sorted(ys)
    for p in r.curve:
        assert p.throughput_bytes_per_s == min(6e12, 200_000 * p.file_bytes)


def test_packing_moves_the_epoch_from_metadata_to_data():
    r = sf.small_files()
    assert r.loose.epoch_seconds == 2000 and r.loose.bound == "metadata"
    assert r.packed.files == 429_688
    assert round(r.packed.open_seconds, 2) == 0.86
    assert round(r.packed.epoch_seconds, 1) == 18.3 and r.packed.bound == "data"
    assert r.packed.total_bytes == r.loose.total_bytes


def test_endpoint_serves_the_input_and_bounds_it():
    r = client.get("/api/smallfiles", params={"metaFilesPerS": 2_000_000})
    assert r.status_code == 200 and r.json()["crossoverBytes"] == 3e6
    assert client.get("/api/smallfiles").json()["metaFilesPerS"] == 500_000
    assert client.get("/api/smallfiles", params={"metaFilesPerS": 0}).status_code == 422
