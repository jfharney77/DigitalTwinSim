"""Dell's tables as carried on the shared Matrix."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.limits import ALTITUDES_M, CPU_TDPS_W, DIMMS, limits
from app.main import app as api
from app.matrix import RESTRICTIONS
from twinkit.testing import assert_derate, assert_matrix_sourced


def _row(build_id, **kw):
    return next(r for r in limits(**kw).rows if r.build_id == build_id)


def test_every_cell_names_its_table():
    assert_matrix_sourced(RESTRICTIONS)


def test_the_default_builds_run_at_35():
    for r in limits().rows:
        assert r.ceiling_c == 35.0, r.build_id


def test_96gb_dimms_follow_the_note():
    assert _row("sw12", dimm="96-2dpc").ceiling_c == 30.0
    assert _row("dw4", dimm="96-1dpc").ceiling_c == 35.0
    assert _row("dw4", dimm="96-2dpc").ceiling_c is None
    assert _row("dw4", dimm="96-2dpc").classes[0].verdict == "not-listed"


def test_350w_processors_need_liquid():
    r = _row("dw4", cpu_tdp_w=350)
    assert r.ceiling_c is None
    assert r.classes[0].verdict == "liquid"


def test_above_a2_double_width_cards_are_refused():
    r = _row("dw4", cpu_tdp_w=185)
    assert [c.verdict for c in r.classes] == ["std", "not-supported", "not-supported"]


def test_rear_cards_are_refused_above_a2():
    assert _row("sw12", cpu_tdp_w=185).classes[1].part == "gpu-rear"


def test_altitude_takes_each_class_slope():
    # A2: 1 degree per 300 m above 900 m.
    assert _row("dw4", altitude_m=1500).ceiling_c == 33.0
    assert _row("dw4", altitude_m=3000).ceiling_c == 28.0
    assert_derate(RESTRICTIONS, [("A2", 3000, 28.0), ("A3", 1950, 34.0), ("A4", 1900, 37.0)])


@pytest.mark.parametrize("altitude", ALTITUDES_M)
@pytest.mark.parametrize("cpu", CPU_TDPS_W)
@pytest.mark.parametrize("dimm", DIMMS)
def test_every_selectable_combination_is_judged(altitude, cpu, dimm):
    out = limits(altitude, cpu, dimm)
    assert len(out.rows) == 6
    for r in out.rows:
        assert len(r.classes) == 3 and r.binding_table


def test_endpoint_refuses_values_it_does_not_offer():
    client = TestClient(api)
    assert client.get("/api/limits").status_code == 200
    assert client.get("/api/limits?cpuTdpW=201").status_code == 422
    assert client.get("/api/poweron?build=nope").status_code == 404
    assert client.get("/api/anatomy?build=nope").status_code == 404
