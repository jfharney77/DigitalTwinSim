"""The riser comparison: what a two-processor set keeps of a configuration,
from the Table 2 strings alone."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import upgrade
from app.main import app
from app.rules import DEFAULT_BUILD, RISER_BY_NUMBER, RISER_CONFIGS
from app.upgrade import dimm_sockets_added, parts, upgrade_from

client = TestClient(app)
ROWS = {r.config: r for r in upgrade_from(DEFAULT_BUILD)}


def test_parts_are_the_named_entries():
    assert parts("R1B + R2A") == {"R1B", "R2A"}
    assert parts("U.2 R1 paddle + R2A + R3B + R4D paddle") == {"U.2 R1 paddle", "R2A", "R3B", "R4D paddle"}
    assert parts("No riser") == set()


def test_there_is_one_row_per_two_processor_configuration():
    assert len(ROWS) == 15
    assert sorted(ROWS) == [r.number for r in RISER_CONFIGS if r.cpus == 2]


def test_only_config_2_keeps_both_risers_of_config_9():
    assert [n for n, r in ROWS.items() if not r.discarded] == [2]
    assert ROWS[2].kept == ("R1B", "R2A") and ROWS[2].added == ("R3B", "R4B")
    assert ROWS[2].dw_max == 0


def test_config_4_keeps_r2a_and_leaves_out_r1b():
    r = ROWS[4]
    assert (r.kept, r.discarded, r.dw_max) == (("R2A",), ("R1B",), 2)


def test_every_double_wide_row_leaves_out_r1b():
    wide = [r for r in ROWS.values() if r.dw_max > 0]
    assert wide and all("R1B" in r.discarded for r in wide)


@pytest.mark.parametrize("number", range(16))
def test_each_row_partitions_both_sets(number):
    have = parts(RISER_BY_NUMBER[number].risers)
    for r in upgrade_from(DEFAULT_BUILD._replace(riser=number)):
        assert set(r.kept) | set(r.discarded) == have
        assert set(r.kept) | set(r.added) == parts(r.risers)
        assert not set(r.kept) & (set(r.added) | set(r.discarded))


def test_dimm_sockets_come_with_the_second_processor_only():
    assert dimm_sockets_added(DEFAULT_BUILD) == 12
    assert dimm_sockets_added(DEFAULT_BUILD._replace(riser=2)) == 0


def test_the_module_is_pure():
    assert_engine_is_pure(upgrade)


def test_the_route_defaults_to_dells_starting_configuration():
    got = client.get("/api/upgrade").json()
    assert got == client.get("/api/upgrade?from=9").json()
    assert (got["fromConfig"], got["dimmSocketsAdded"], len(got["rows"])) == (9, 12, 15)
    assert "Config 2 keeps R1B and R2A" in got["intro"]
    assert any("not an upgrade procedure" in c for c in got["caveats"])


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("number", range(16))
def test_every_configuration_answers_at_every_level(number, level):
    assert client.get(f"/api/upgrade?from={number}&level={level}").status_code == 200


@pytest.mark.parametrize("bad", ["16", "-1"])
def test_an_unknown_configuration_is_a_404(bad):
    assert client.get(f"/api/upgrade?from={bad}").status_code == 404
