"""DCI-242: Dell's thermal restriction matrix for the R6615, cell by cell.

``DRAWN`` was typed from the page as a browser draws it (2026-12-29), row by
row, apart from the shorthand ``app/thermal.py`` uses, so a slip in either
copy shows here.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.thermal as thermal
from app.main import app as api
from app.models import ThermalRequest
from app.product import CPU_BY_ID, CPUS, MODULE_BY_GB
from app.thermal import CAGE_IDS, CPU_ROWS, GPU_COLUMN, MATRIX, table, verdict
from twinkit.testing import assert_derate, assert_engine_is_pure, assert_matrix_sourced

DLC, NO = "Require DLC", "Not Supported"
C35, C30 = "35 °C", "30 °C"

#: No BP | 8 x 2.5 U.2 | 4 x 3.5 | 4 x 3.5 + E3.S | 10 SAS | 10 SAS + SAS |
#: 10 SAS + E3.S | 10 NVMe | 10 NVMe + E3.S | E3.S
DRAWN = {
    "9334": [C35, C35, C35, C30, C35, C35, C35, C35, C35, C35],
    "9224": [C35, C35, C35, C30, C35, C35, C35, C35, C35, C35],
    "9254": [C35, C35, C35, C30, C35, C35, C35, C35, C35, C35],
    "9124": [C35, C35, C35, C30, C35, C35, C35, C35, C35, C35],
    "9634": [C35, C35, NO, NO, C30, C30, C30, C30, C30, C30],
    "9534": [C35, C35, NO, NO, C30, C30, C30, C30, C30, C30],
    "9454": [C35, C35, NO, NO, C30, C30, C30, C30, C30, C30],
    "9354": [C35, C35, NO, NO, C30, C30, C30, C30, C30, C30],
    "9654": [C30, C30, NO, NO, DLC, NO, NO, NO, NO, NO],
    "9554": [DLC, DLC, NO, NO, DLC, NO, NO, NO, NO, NO],
    "9474F": [DLC, DLC, NO, NO, DLC, NO, NO, NO, NO, NO],
    "9374F": [C30, C30, NO, NO, DLC, NO, NO, NO, NO, NO],
    "9274F": [C30, C30, NO, NO, DLC, NO, NO, NO, NO, C30],
    "9174F": [C30, C30, NO, NO, DLC, NO, NO, NO, NO, C30],
    "9754": [DLC, DLC, NO, NO, DLC, NO, NO, NO, NO, NO],
    "9734": [C30, C30, NO, NO, DLC, NO, NO, NO, NO, C30],
    "9684X": [DLC, DLC, NO, NO, DLC, NO, NO, NO, NO, NO],
    "9384X": [C30, C30, NO, NO, DLC, NO, NO, NO, NO, C30],
    "9184X": [C30, C30, NO, NO, DLC, NO, NO, NO, NO, C30],
}
DRAWN_MODULES = {
    "16": [C35] * 10, "32": [C35] * 10, "64": [C35] * 10, "96": [C35] * 10,
    "128": [C35, C35, C35, C30, C35, C35, C35, C35, C35, C35],
    "256": [C35, C35, C30, NO, C35, C30, C30, C35, C30, C35],
}


def ask(cpu="9224", cage="8x25-u2", dimm_gb=64, gpu=False):
    return verdict(ThermalRequest(cpu=cpu, cage=cage, dimm_gb=dimm_gb, gpu=gpu))


def test_the_matrix_is_sourced_and_the_module_is_pure():
    assert_matrix_sourced(MATRIX)
    assert_engine_is_pure(thermal)
    assert_derate(MATRIX, [("A2", 900, 35.0), ("A2", 1500, 33.0)])


def test_every_processor_cell_is_the_one_dell_draws():
    rows = {r.ids[0]: r.cells for r in table().cpus}
    assert rows == DRAWN


def test_every_module_cell_is_the_one_dell_draws():
    assert {r.ids[0]: r.cells for r in table().modules} == DRAWN_MODULES


@pytest.mark.parametrize("cpu", sorted(DRAWN))
def test_the_picker_reproduces_the_row(cpu):
    """With 64 GB modules, which every cage takes at 35 °C, the answer is the
    processor's own cell."""
    for cage, drawn in zip(CAGE_IDS, DRAWN[cpu]):
        v = ask(cpu, cage)
        got = {"air": f"{v.max_inlet_c or 0:g} °C", "liquid": DLC, "not-supported": NO}[v.answer]
        assert got == drawn, (cpu, cage)
        assert v.reasons[0].answer == drawn and v.reasons[0].table == "Table 2"
        assert (v.max_inlet_c is None) == (v.answer != "air")


def test_every_processor_on_the_shop_page_has_a_row_and_every_row_a_full_width():
    models = {m for row in CPU_ROWS for m in row[0]}
    assert {c.id for c in CPUS} <= models
    assert models - set(CPU_BY_ID) == {"9124", "9354P"}
    for _models, cores, ctdp, cells in CPU_ROWS:
        assert len(cells) == len(CAGE_IDS)
        for m in _models:
            if m in CPU_BY_ID:
                assert CPU_BY_ID[m].cores == cores
                assert CPU_BY_ID[m].watts <= ctdp, "the band is at or above the shop page's watts"
    assert set(MODULE_BY_GB) == set(thermal.DIMM_ROWS)


def test_240_w_parts_never_need_liquid_and_only_400_w_parts_do():
    for models, _cores, ctdp, cells in CPU_ROWS:
        assert ("D" in cells) == (ctdp == 400), models
        if ctdp == 240:
            assert "N" not in cells


def test_a_module_can_be_the_part_that_binds():
    v = ask("9224", "4x35", 256)
    assert (v.max_inlet_c, v.binding) == (30, "256 GB modules")
    refused = ask("9224", "4x35-rear-e3s", 256)
    assert (refused.answer, refused.binding) == ("not-supported", "256 GB modules")
    assert ask("9224").binding == "", "both cells say 35"


def test_the_gpu_table():
    """Table 3: no GPU without a backplane, none beside a 400 W part."""
    want = {
        "9224": {"no-bp": None, "8x25-u2": 35, "4x35": 30, "10x25-sas": 35, "10x25-nvme": 35, "e3s": 35},
        "9354": {"no-bp": None, "8x25-u2": 30, "4x35": None, "10x25-sas": 30, "10x25-nvme": 30, "e3s": 30},
        "9654": dict.fromkeys(GPU_COLUMN),
    }
    for cpu, cells in want.items():
        for cage, limit in cells.items():
            v = ask(cpu, cage, gpu=True)
            assert v.max_inlet_c == limit, (cpu, cage)
            assert v.answer == ("air" if limit else "not-supported")
            assert {r.table for r in v.reasons} == {"Table 3"}
    for cage in set(CAGE_IDS) - set(GPU_COLUMN):
        assert ask(cage=cage, gpu=True).answer == "not-listed"


def test_the_route():
    client = TestClient(api)
    body = client.get("/api/thermal").json()
    assert len(body["cages"]) == 10 and len(body["cpus"]) == 19 and len(body["modules"]) == 6
    assert client.get("/api/thermal?level=1").json()["intro"] != body["intro"]
    v = client.post("/api/thermal", json={"cpu": "9754"}).json()
    assert v["answer"] == "liquid" and v["maxInletC"] is None and v["ctdpWatts"] == 400
    for bad in ({"cpu": "7763"}, {"cage": "24x25"}, {"dimmGb": 48}):
        assert client.post("/api/thermal", json=bad).status_code == 404
