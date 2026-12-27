"""The protection explorer (DCI-008): OneFS policies priced by twinkit.durability.

The chain itself is tested in ``twinkit/tests/test_durability.py``; these
tests pin how this twin uses it: Dell's table, the layout rules, the
default pool, the comparison row, and what the page may and may not claim.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import protection as P
from app.main import app
from app.models import ProtectionQuery
from twinkit.durability import HOURS_PER_YEAR, loss_probability
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def rows(q: ProtectionQuery | None = None):
    return {r.id: r for r in P.explore(q or ProtectionQuery()).rows}


def test_every_policy_in_dells_table_and_the_default():
    assert [p[0] for p in P.POLICIES] == [
        "+1n", "+2d:1n", "+2n", "+3d:1n", "+3d:1n1d", "+3n", "+4d:1n", "+4d:2n", "+4n"]
    r = rows()
    assert [x.id for x in r.values() if x.default] == ["+2d:1n"]


def test_the_default_pool_is_the_traces_final_state():
    from app.engine import simulate
    last = simulate()[-1]
    q = ProtectionQuery()
    res = P.explore(q)
    assert q.nodes == last.nodes
    assert res.raw_tb == pytest.approx(last.capacity_tb)
    assert q.fill_pct == pytest.approx(last.used_percent)


def test_minimum_nodes_follow_dells_one_stated_case():
    """Dell: "seven or more nodes are needed for a cluster to support a +3n
    configuration"."""
    assert not rows(ProtectionQuery(nodes=6))["+3n"].supported
    assert rows(ProtectionQuery(nodes=7))["+3n"].supported
    small = rows(ProtectionQuery(nodes=3))
    assert small["+1n"].supported and small["+2d:1n"].supported
    assert not small["+2n"].supported and small["+2n"].why_not == "needs at least 5 nodes"


def test_stripe_width_and_efficiency():
    r = rows()  # six nodes
    assert (r["+2n"].data_units, r["+2n"].parity_units) == (4, 2)
    assert (r["+2d:1n"].data_units, r["+2d:1n"].parity_units) == (10, 2)
    assert r["+2d:1n"].efficiency_pct == pytest.approx(100 * 10 / 12)
    wide = rows(ProtectionQuery(nodes=30))
    assert all(x.data_units <= 16 for x in wide.values())


def test_policies_that_one_node_strips_bare_share_the_node_path():
    """+2d:1n, +3d:1n and +4d:1n all tolerate exactly one node, so a node
    failure uses up all their parity; the same node failure leaves +2n one
    unit. The model must rank +2n far above them on this pool."""
    r = rows()
    for pid in ("+2d:1n", "+3d:1n", "+4d:1n"):
        assert r["+2n"].mttdl_years > 10 * r[pid].mttdl_years
        assert "one node failure uses up all the parity" in r[pid].dominant_text


def test_the_figures_are_consistent_brackets():
    res = P.explore(ProtectionQuery())
    for x in res.rows + [res.comparison]:
        if not x.supported:
            assert x.mttdl_years is None and x.why_not
            continue
        assert x.mttdl_years_correlated <= x.mttdl_years <= x.mttdl_years_no_ure
        assert x.p_loss_one_year == pytest.approx(loss_probability(1, x.mttdl_years))
        assert x.p_loss_five_years >= x.p_loss_one_year >= 0
        assert x.dominant_text and "—" not in x.dominant_text


def test_better_estimates_never_hurt():
    base = rows()
    kinder = rows(ProtectionQuery(node_afr_pct=0.5, reprotect_mbps_per_drive=20))
    for pid, x in base.items():
        if x.supported:
            assert kinder[pid].mttdl_years_no_ure > x.mttdl_years_no_ure, pid


def test_repair_hours_by_hand():
    """Six nodes x 20 drives x 5 TB at 57 %: a drive holds 2.85e6 MB of data.
    Drive: 2.85e6 / (119 drives x 5 MB/s) / 3600 = 1.33 h.
    Node: 24 h wait + 20 x 2.85e6 / (100 x 5) / 3600 = 24 + 31.7 = 55.7 h.
    RAID: a whole 5 TB drive at 50 MB/s = 27.8 h."""
    d, n, r = P.repair_hours(ProtectionQuery())
    assert d == pytest.approx(2.85e6 / (119 * 5) / 3600)
    assert d == pytest.approx(1.33, abs=0.005)
    assert n == pytest.approx(24 + 20 * 2.85e6 / (100 * 5) / 3600)
    assert n == pytest.approx(55.7, abs=0.05)
    assert r == pytest.approx(5e6 / 50 / 3600)


def test_the_raid_row_is_one_group_per_box_divided_across_boxes():
    from twinkit.durability import group_durability
    q = ProtectionQuery()
    _, _, raid_h = P.repair_hours(q)
    g = group_durability(raid_level="6", members=19, drive_tb=5.0, afr=0.0157,
                         bits_per_error=1e15, repair_hours=raid_h, stress=2.0)
    c = P.explore(q).comparison
    assert c.mttdl_years == pytest.approx(g["mttdl_years"] / 6)
    assert "outage" in c.tolerates
    assert not P.explore(ProtectionQuery(drives_per_node=4)).comparison.supported


def test_every_constant_has_a_source_and_estimates_say_so():
    for c in P.CONSTANTS.values():
        assert c.source and c.unit
    assert P.CONSTANTS["node_afr_pct"].estimated
    assert P.CONSTANTS["drive_afr_pct"].estimated   # another fleet's drives
    assert ProtectionQuery().node_afr_pct == P.CONSTANTS["node_afr_pct"].value
    assert ProtectionQuery().reprotect_mbps_per_drive == P.CONSTANTS["reprotect_mbps_per_drive"].value


def test_the_page_never_claims_a_dell_figure():
    res = P.explore(ProtectionQuery())
    assert "not a Dell durability figure" in res.caveat
    assert "5,000 years" in res.caveat


def test_routes():
    g = client.get("/api/protection").json()
    assert g["scenario"] == ProtectionQuery().model_dump(by_alias=True)
    p = client.post("/api/protection", json=g["scenario"]).json()
    assert p == g
    q = client.post("/api/protection", json={**g["scenario"], "nodes": 12}).json()
    assert q["rawTb"] == 12 * 20 * 5
    assert client.post("/api/protection", json={"nodes": 2}).status_code == 422
    novice = client.get("/api/protection?level=1").json()["intro"]
    assert novice != g["intro"] and len(novice) > len(g["intro"])


def test_module_is_pure():
    assert_engine_is_pure(P)


def test_years_unit():
    # The chain works in hours; the page reads years.
    assert HOURS_PER_YEAR == 8760.0


def test_wire_keys_match_the_frontend_types():
    """The page reads these names; a CamelModel turns ``p_loss_1y`` into
    ``pLoss1Y``, which is how the first draft showed NaN."""
    from pathlib import Path
    ts = (Path(__file__).resolve().parents[2] / "frontend/src/types.ts").read_text()
    row = client.get("/api/protection").json()["rows"][0]
    for key in row:
        assert f"  {key}:" in ts, key
