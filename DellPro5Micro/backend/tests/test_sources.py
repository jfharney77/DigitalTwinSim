"""TI-010: the same day on a USB-C source of another rating."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.engine import USB_C_SOURCE_RATINGS_W, simulate, source_table
from app.main import app as api


def _by_phase(watts: float) -> dict:
    return {row.phase: row for row in source_table(watts)}


def test_at_90_watts_the_table_is_the_trace():
    for row, state in zip(source_table(90), simulate(), strict=True):
        assert (row.step, row.phase, row.label) == (state.step, state.phase, state.label)
        assert row.system_watts == state.system_watts
        assert row.headroom_watts == state.headroom_watts
        assert row.over_watts == state.over_budget_watts


def test_over_and_ports_allowed_in_every_cell():
    trace = simulate()
    for watts in USB_C_SOURCE_RATINGS_W:
        for row, state in zip(source_table(watts), trace, strict=True):
            assert row.over_watts == round(max(0.0, row.system_watts - watts), 1)
            assert row.headroom_watts == round(watts - row.system_watts, 1)
            without_ports = state.system_watts - state.ports_watts
            assert row.ports_allowed_watts == round(watts - without_ports, 1)


def test_65_watts_is_short_on_burst_sustained_and_loaded():
    short = {p: r.over_watts for p, r in _by_phase(65).items() if r.over_watts}
    assert short == {"burst": 13, "sustained": 5, "loaded": 20}


def test_45_watts_is_short_under_load_and_boot_exactly_fits():
    rows = _by_phase(45)
    assert {p: r.over_watts for p, r in rows.items() if r.over_watts} == {
        "burst": 33, "sustained": 25, "loaded": 40,
    }
    assert rows["boot"].headroom_watts == 0


def test_what_the_loaded_step_leaves_for_the_ports():
    assert {w: _by_phase(w)["loaded"].ports_allowed_watts for w in USB_C_SOURCE_RATINGS_W} == {
        45: -25, 65: -5, 90: 20, 100: 30,
    }


def test_no_rating_is_called_rejected_because_dell_states_no_minimum():
    body = TestClient(api).get("/api/sources").json()
    assert [(c["sourceWatts"], c["acceptance"]) for c in body["sources"]] == [
        (45, "unpublished"), (65, "unpublished"), (90, "unpublished"), (100, "dell-names-it"),
    ]


def test_every_monitor_example_sits_under_a_column():
    body = TestClient(api).get("/api/sources").json()
    assert {e["sourceWatts"] for e in body["examples"]} <= set(USB_C_SOURCE_RATINGS_W)


def test_the_trace_is_left_alone():
    before = simulate()
    source_table(45)
    assert simulate() == before
