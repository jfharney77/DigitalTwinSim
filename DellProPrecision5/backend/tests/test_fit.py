"""TI-020: the module upgrade changes what fits, not how fast memory is read."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.static_dispatch import dispatch
from twinkit.testing import assert_engine_is_pure

from app import fit
from app.anatomy import MEMORY_SPEED_MTPS, MODULE_SIZES_GB
from app.engine import SOLDERED_PEER_MTPS, WORKING_SET_GB
from app.main import app

client = TestClient(app)


def test_the_module_peaks_at_136_5_at_every_capacity():
    assert round(fit.peak_gbps(MEMORY_SPEED_MTPS, fit.BUS_WIDTH_BITS), 1) == 136.5
    peaks = {
        client.get("/api/fit", params={"memory_gb": m}).json()["peakGbps"]
        for m in MODULE_SIZES_GB
    }
    assert peaks == {136.5}


def test_the_soldered_peer_is_12_and_a_half_percent_more():
    peer = fit.peak_gbps(SOLDERED_PEER_MTPS, fit.BUS_WIDTH_BITS)
    assert peer == pytest.approx(153.6)
    assert round((peer / fit.PEAK - 1) * 100, 1) == 12.5


def test_the_ceiling_is_bandwidth_over_weights():
    assert round(fit.token_ceiling(40, fit.PEAK), 1) == 3.4
    assert round(fit.token_ceiling(8, fit.PEAK)) == 17


@pytest.mark.parametrize("card", fit.CARD_SIZES_GB)
def test_a_model_that_fits_at_both_sizes_has_one_ceiling(card):
    compared = 0
    for size in range(1, 61):
        at32, at64 = fit.cell(size, 32, card), fit.cell(size, 64, card)
        if at32.where != "pages" and at64.where != "pages":
            assert at32.tokens_per_second == at64.tokens_per_second, size
            compared += 1
    assert compared >= 28


def test_40_gb_pages_at_16_and_32_and_not_at_64():
    assert [fit.cell(40, m).where for m in MODULE_SIZES_GB] == ["pages", "pages", "system"]
    assert [fit.cell(40, m).estimate for m in MODULE_SIZES_GB] == [True, True, False]
    assert fit.cell(40, 64).tokens_per_second == 3.41


def test_paging_is_slower_than_the_ceiling_and_no_slower_than_the_drive():
    for size in fit.MODEL_SIZES_GB:
        for m in MODULE_SIZES_GB:
            if fit.verdict(size, m, 0) == "pages":
                c = fit.paged_token_ceiling(size, fit.room_gb(m), fit.PEAK)
                assert fit.SSD_READ_GBPS / size < c < fit.PEAK / size
    # Nothing spilled: the harmonic form is the plain ceiling.
    assert fit.paged_token_ceiling(8, 60, fit.PEAK) == pytest.approx(fit.PEAK / 8)


def test_the_card_is_not_given_the_modules_bandwidth():
    for m in MODULE_SIZES_GB:
        on_card = fit.cell(4, m)
        assert on_card.where == "gpu" and on_card.tokens_per_second is None
    assert fit.verdict(8, 16, 6) == "system"
    assert fit.verdict(8, 16, 8) == "gpu"
    assert fit.verdict(4, 16, 0) == "system"


def test_the_table_marks_the_row_that_matches_the_working_set():
    rows = client.get("/api/fit").json()["rows"]
    assert [r["modelGb"] for r in rows] == list(fit.MODEL_SIZES_GB)
    assert [r["modelGb"] for r in rows if r["sameSizeAsWorkingSet"]] == [WORKING_SET_GB]
    assert all([c["memoryGb"] for c in r["cells"]] == list(MODULE_SIZES_GB) for r in rows)


def test_one_cell_can_be_asked_for():
    body = client.get("/api/fit", params={"memory_gb": 64, "model_gb": 40}).json()
    (row,) = body["rows"]
    (cell,) = row["cells"]
    assert (cell["where"], cell["tokensPerSecond"]) == ("system", 3.41)


@pytest.mark.parametrize(
    "params",
    [{"memory_gb": 48}, {"model_gb": 0}, {"model_gb": -4}, {"gpu_gb": 12}],
)
def test_sizes_the_machine_does_not_have_are_refused(params):
    assert client.get("/api/fit", params=params).status_code == 422


def test_the_words_say_ceiling_and_change_with_the_level():
    texts = {
        level: client.get("/api/fit", params={"level": level}).json()
        for level in (1, 3, 5)
    }
    assert "ceiling" in texts[3]["intro"] and "ceiling" in texts[3]["note"]
    assert len({t["intro"] for t in texts.values()}) == 3
    assert len({t["note"] for t in texts.values()}) == 3


def test_fit_is_pure():
    assert_engine_is_pure(fit)


def test_the_wire_keys_are_the_ones_the_frontend_declares():
    body = client.get("/api/fit").json()
    assert body["memorySpeedMtps"] == MEMORY_SPEED_MTPS
    assert not [key for key in body if "_" in key]


def test_the_static_dispatcher_answers_a_query_the_same_way():
    query = {"memory_gb": "64", "model_gb": "40"}
    status, payload = dispatch(app, "GET", "/api/fit", query)
    assert status == 200
    assert payload == client.get("/api/fit", params=query).json()
