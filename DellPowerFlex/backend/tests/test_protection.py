"""Mirroring against PowerFlex 5.0's erasure coding (DCI-114)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app as api
from app.protection import (
    DELL_MINIMUM,
    NODE_TB,
    REBUILD_GB_S,
    SCHEMES,
    Refused,
    check,
    compare,
    data_units,
    failures_to_loss,
    loss_probability,
    loss_probability_first_order,
    min_nodes,
    rebuild_bytes_read,
    rebuild_seconds,
    usable_fraction,
)
from twinkit.testing import assert_engine_is_pure

C = NODE_TB * 1e12
B = REBUILD_GB_S * 1e9


def test_usable_fractions_and_minimums_are_dells():
    assert [usable_fraction(s) for s in ("mirror", "ec22", "ec82")] == [0.5, 0.5, 0.8]
    assert [min_nodes(s) for s in ("mirror", "ec22", "ec82")] == [3, 5, 11]


@pytest.mark.parametrize("scheme,below", [("ec82", 10), ("ec22", 4), ("mirror", 2)])
def test_too_few_nodes_is_refused_quoting_dell(scheme, below):
    with pytest.raises(Refused) as e:
        check(scheme, below)
    if scheme in DELL_MINIMUM:
        assert str(e.value) == DELL_MINIMUM[scheme]
    check(scheme, below + 1)
    row = next(r for r in compare(below) if r["scheme"] == scheme)
    assert row["legal"] is False and row["refusal"] == str(e.value)


def test_rebuild_reads_n_times_c_and_takes_n_over_n_minus_one():
    for scheme in SCHEMES:
        n_data = data_units(scheme)
        assert rebuild_bytes_read(scheme) == n_data * C
        for nodes in range(min_nodes(scheme), 40):
            assert rebuild_seconds(scheme, nodes) == pytest.approx(n_data * C / ((nodes - 1) * B))
        # The many-to-many rule survives: twice the survivors, half the time.
        n0 = min_nodes(scheme) + 1
        assert rebuild_seconds(scheme, 2 * n0 - 1) == pytest.approx(rebuild_seconds(scheme, n0) / 2)
    # At the same node count 8+2 reads and takes eight times what mirroring does.
    assert rebuild_seconds("ec82", 11) == pytest.approx(8 * rebuild_seconds("mirror", 11))


def test_the_spec_table():
    minutes = {(s, n): round(rebuild_seconds(s, n) / 60, 1)
               for s, n in (("mirror", 6), ("ec22", 6), ("mirror", 11), ("ec22", 11),
                            ("ec82", 11), ("ec82", 24), ("mirror", 24))}
    assert minutes == {("mirror", 6): 40.0, ("ec22", 6): 80.0, ("mirror", 11): 20.0,
                       ("ec22", 11): 40.0, ("ec82", 11): 160.0, ("ec82", 24): 69.6,
                       ("mirror", 24): 8.7}


def test_the_slower_rebuild_is_still_the_safer_one():
    """8+2 rebuilds eight times slower than mirroring at 11 nodes and is
    still about two thousand times less likely to lose data meanwhile."""
    mirror, ec82 = loss_probability("mirror", 11), loss_probability("ec82", 11)
    assert mirror / ec82 > 1_000
    assert mirror == pytest.approx(7.69e-6, rel=1e-3)
    assert ec82 == pytest.approx(3.40e-9, rel=1e-2)
    assert [failures_to_loss(s, True) for s in ("mirror", "ec22", "ec82")] == [1, 2, 2]


def test_the_chain_agrees_with_the_first_order_window():
    """Mirroring: equal to first order. Dual parity: the chain's exponential
    rebuild time gives twice the fixed-window figure."""
    for nodes in (11, 24):
        assert loss_probability("mirror", nodes) == pytest.approx(
            loss_probability_first_order("mirror", nodes), rel=1e-3)
        for s in ("ec22", "ec82"):
            assert loss_probability(s, nodes) == pytest.approx(
                2 * loss_probability_first_order(s, nodes), rel=0.02)


def test_growing_shortens_the_rebuild_but_barely_moves_the_odds():
    assert rebuild_seconds("ec82", 24) < rebuild_seconds("ec82", 11) / 2
    assert loss_probability("ec82", 24) / loss_probability("ec82", 11) == pytest.approx(1.06, abs=0.05)
    assert loss_probability("mirror", 24) == pytest.approx(loss_probability("mirror", 11))


def test_the_compare_strip_at_eleven_nodes():
    rows = {r["scheme"]: r for r in compare(11)}
    assert [rows[s]["usable_percent"] for s in ("mirror", "ec22", "ec82")] == [50, 50, 80]
    assert [rows[s]["rebuild_minutes"] for s in ("mirror", "ec22", "ec82")] == [20, 40, 160]
    assert [rows[s]["failures_to_loss"] for s in ("mirror", "ec22", "ec82")] == [1, 2, 2]


def test_the_endpoint_and_the_unchanged_trace():
    client = TestClient(api)
    body = client.get("/api/protection?nodes=11").json()
    assert [r["usablePercent"] for r in body["rows"]] == [50, 50, 80]
    assert "Illustrative" in body["note"]
    six = client.get("/api/protection?nodes=6").json()
    assert six["rows"][2]["legal"] is False and "11 nodes" in six["rows"][2]["refusal"]
    assert client.get("/api/protection?nodes=2").status_code == 422
    # The six-node mirrored trace carries no scheme fields.
    assert "scheme" not in simulate()[0].model_dump(by_alias=True)


def test_protection_module_is_pure():
    import app.protection as module

    assert_engine_is_pure(module)
