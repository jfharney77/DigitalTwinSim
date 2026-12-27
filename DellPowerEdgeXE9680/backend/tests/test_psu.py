"""The supplies against the draw (TI-122)."""

from __future__ import annotations

import re

from fastapi.testclient import TestClient
from twinkit.testing import assert_engine_is_pure

from app import psu
from app.engine import simulate
from app.main import app

client = TestClient(app)


def test_three_supplies_cannot_carry_the_twins_load():
    load = simulate()[-1].power_watts
    assert 3 * 2800 < 11_000 <= load
    half = psu.psu_ledger(3, 2800, load)
    assert half == {"usable": 8400, "headroom": -2600, "sufficient": False}
    assert not psu.psu_ledger(3, psu.PSU_WATTS_LARGE, load)["sufficient"]


def test_four_cover_the_twins_figure_but_not_dells_h100_maximum():
    assert psu.psu_ledger(4, 2800, 11_000)["headroom"] == 200
    assert not psu.psu_ledger(4, 2800, psu.DELL_H100_MAX_WATTS)["sufficient"]
    assert psu.psu_ledger(4, 2800, 11_200)["sufficient"], "exactly at the rating carries"


def test_the_table_reads_the_four_capacities():
    body = client.get("/api/psu").json()
    assert [(r["live"], r["usableWatts"]) for r in body["rows"]] == [
        (6, 16800), (5, 14000), (4, 11200), (3, 8400)]
    assert [r["live"] for r in body["rows"] if r["feedLost"]] == [3]
    assert body["fullLoadWatts"] == 11000
    assert "illustrative" in body["note"]
    assert body["nonGpuWattsEstimate"] + 8 * psu.GPU_MAX_WATTS == 11000
    assert body["reducedGpuCapWatts"] * 8 + body["nonGpuWattsEstimate"] == 8400


def test_no_served_string_claims_full_feed_redundancy():
    """N+N or 3+3 is only ever written beside the word "reduced"."""

    def strings(node):
        if isinstance(node, str):
            yield node
        elif isinstance(node, dict):
            for v in node.values():
                yield from strings(v)
        elif isinstance(node, list):
            for v in node:
                yield from strings(v)

    seen = 0
    for route in ("anatomy", "poweron", "catalog", "usecases", "tour", "psu"):
        for level in range(1, 6):
            for text in strings(client.get(f"/api/{route}?level={level}").json()):
                if re.search(r"N\+N|3\+3", text):
                    seen += 1
                    assert "reduced" in text, (route, level, text)
    assert seen, "the check found nothing to check"


def test_psu_module_is_pure():
    # Same rule as the engine: no framework, no IO, no clock.
    assert_engine_is_pure(psu)
