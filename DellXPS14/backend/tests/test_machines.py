"""The second machine and the claim ledger (DCI-182)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.claims import claims, draw_w, machines
from app.engine import XPS13_ABSENT, simulate
from app.machines import MACHINES, SOURCES
from app.main import app

client = TestClient(app)


def test_the_two_draws_to_three_places():
    assert round(draw_w("xps13"), 3) == 3.059
    assert round(draw_w("xps14"), 3) == 2.593
    assert round(draw_w("xps13") / draw_w("xps14"), 2) == 1.18
    assert draw_w("xps13") > draw_w("xps14")  # the smaller machine draws more


def test_each_pack_at_the_other_draw():
    c = claims()
    assert c.xps13_hours_at_xps14_draw == 20.1
    assert c.xps14_hours_at_xps13_draw == 22.9


def test_the_ledger_closes_and_the_remainder_is_the_gap_minus_the_rest():
    c = claims()
    rows = {r.id: r for r in c.rows}
    assert c.rows[-1].id == "processor_and_rest"
    assert rows["processor_and_rest"].basis == "unexplained"
    assert sum(r.watts for r in c.rows) == pytest.approx(c.gap_watts, abs=1e-9)
    others = sum(r.watts for r in c.rows[:-1])
    assert rows["processor_and_rest"].watts == pytest.approx(c.gap_watts - others, abs=1e-9)


def test_the_sourced_rows_point_the_wrong_way():
    """The XPS 13 had the smaller panel and the dimmer test, so both rows are
    negative and the unexplained part is larger than the gap itself."""
    c = claims()
    rows = {r.id: r for r in c.rows}
    assert rows["battery_size"].watts == 0
    assert rows["panel_area"].watts < 0
    assert rows["brightness"].watts < 0
    assert rows["processor_and_rest"].watts > c.gap_watts
    assert MACHINES["xps13"]["claim_nits"][0] < MACHINES["xps14"]["claim_nits"][0]


def test_every_machine_figure_carries_a_read_source():
    for m in machines():
        for fact in [*m.facts, *m.ports]:
            assert fact.source.url.startswith("https://") and fact.source.label
    for m in MACHINES.values():
        for key, value in m.items():
            if isinstance(value, tuple):
                assert value[1] in SOURCES, key


def test_ports_differ_by_processor_on_the_xps13():
    xps13 = next(m for m in machines() if m.id == "xps13")
    by = {p.processor: p.ports for p in xps13.ports}
    assert "USB 3.2 Gen 2" in by["Core 5 320"] and "Thunderbolt" not in by["Core 5 320"]
    assert "Thunderbolt 4" in by["Core Ultra 5 325 or Core Ultra 7 355"]


def test_the_default_day_is_the_xps14_day():
    assert simulate() == simulate("xps14")
    with pytest.raises(KeyError):
        simulate("xps15")


def test_xps13_day_has_its_own_cores_and_never_lights_what_it_lacks():
    regions = {r.id for r in ANATOMY.regions}
    for s in simulate("xps13"):
        assert s.p_cores_awake in (0, 2)
        assert s.e_cores_awake == 0
        assert s.lp_cores_awake <= 4
        assert set(s.active_regions) <= regions - set(XPS13_ABSENT)
        if s.phase not in ("boot", "burst"):
            assert s.p_cores_awake == 0


def test_xps13_ledger_closes_on_52_wh():
    drawn = 0.0
    for s in simulate("xps13"):
        drawn += s.system_watts * s.duration_seconds / 3600
        assert s.battery_wh_remaining == pytest.approx(52 - drawn, abs=2e-3)
        assert s.hours_remaining == pytest.approx(
            s.battery_wh_remaining / s.system_watts, abs=6e-3)
    assert 0 < drawn < 52


def test_xps13_playback_total_is_dells_claim():
    settle = next(s for s in simulate("xps13") if s.phase == "settle")
    assert settle.system_watts == round(52 / 17, 3)
    assert "Dell" in settle.description


def test_endpoints():
    assert client.get("/api/day?machine=xps13").json()["batteryWhFull"] == 52
    assert client.get("/api/day").json() == client.get("/api/day?machine=xps14").json()
    assert client.get("/api/day?machine=nope").status_code == 404
    assert [m["id"] for m in client.get("/api/machines").json()] == ["xps14", "xps13"]
    body = client.get("/api/claims?level=1").json()
    assert body["gapWatts"] == 0.466
    assert body["rows"][-1]["id"] == "processor_and_rest"


def test_xps13_prose_is_levelled_and_distinct():
    a = client.get("/api/day?machine=xps13&level=1").json()
    b = client.get("/api/day?machine=xps13&level=3").json()
    c = client.get("/api/day?machine=xps13&level=5").json()
    for x, y, z in zip(a["trace"], b["trace"], c["trace"]):
        assert len(x["description"]) > len(z["description"])
        assert x["description"] != y["description"] != z["description"]
