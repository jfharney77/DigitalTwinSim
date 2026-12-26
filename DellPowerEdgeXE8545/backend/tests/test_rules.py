"""Dell's Table 33 as data, every number sourced."""

from __future__ import annotations

import pytest

from app import rules
from app.rules import CPUS, GPUS, NUMBER_SOURCES, RESTRICTIONS, Build, check
from twinkit.restrictions import NOT_SUPPORTED, STD
from twinkit.testing import assert_matrix_sourced


def test_every_row_carries_a_source():
    for g in GPUS:
        assert g.source.endswith("Table 33"), g.id
    for c in CPUS:
        assert c.source.endswith("Table 7"), c.id


def test_every_named_number_has_a_source():
    for name, source in NUMBER_SOURCES.items():
        assert hasattr(rules, name), name
        assert source.strip(), name
    ints = [n for n, v in vars(rules).items() if n.isupper() and isinstance(v, int) and not isinstance(v, bool)]
    assert set(ints) <= set(NUMBER_SOURCES), sorted(set(ints) - set(NUMBER_SOURCES))


def test_the_matrix_is_sourced():
    assert_matrix_sourced(RESTRICTIONS)


def test_table_33_as_read():
    forty, eighty = GPUS
    assert (forty.memory_gb, forty.watts, forty.cells) == (40, 400, (STD, STD, STD, STD))
    assert (eighty.memory_gb, eighty.watts, eighty.cells) == (80, 500, (NOT_SUPPORTED, "max:28", STD, STD))


def test_the_columns_are_35_30_25_20_and_only_a2_slope_is_printed():
    assert [c.max_c for c in RESTRICTIONS.classes] == [35, 30, 25, 20]
    assert all(c.derate_m_per_c == 300 and c.derate_above_m == 900 for c in RESTRICTIONS.classes)
    assert "assumed" not in RESTRICTIONS.classes[0].table
    assert all("A2's 1 °C per 300 m" in c.table for c in RESTRICTIONS.classes[1:])


def test_processors_are_table_7():
    assert [(c.id, c.cores, c.watts) for c in CPUS] == [
        ("7763", 64, 280), ("7713", 64, 225), ("7663", 56, 225), ("7643", 48, 225), ("75F3", 32, 280),
        ("7543", 32, 225), ("7513", 32, 200), ("74F3", 24, 240), ("7413", 24, 180)]
    assert max(c.watts for c in CPUS) == rules.CPU_MAX_W


@pytest.mark.parametrize("bad,err", [({"gpu": "60"}, KeyError), ({"cpu": "9654"}, KeyError),
                                     ({"inlet_c": 9}, ValueError), ({"altitude_m": 3049}, ValueError)])
def test_unknown_or_out_of_range_builds_are_refused(bad, err):
    with pytest.raises(err):
        check(Build(**bad))
