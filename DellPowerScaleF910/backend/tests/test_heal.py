"""The heal line (DCI-319): how full a pool may be and still re-protect a
lost node. Served by /api/heal; the trace is untouched.

The spec's figures are pinned beside the ones the code gives, and where a
Dell page read on 2026-12-19 changed the plan the test says so."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.heal as heal_module
from app.engine import (
    F600_DRIVE_TB,
    F600_DRIVES,
    F910_DRIVE_TB,
    F910_DRIVES,
    heal_line_tb,
    node_raw_tb,
    pool_usable_tb,
    simulate,
    simulate_single_node,
    usable_fraction,
)
from app.heal import (
    capped_heal_share,
    heal_report,
    heal_share,
    heal_table,
    pool_heal,
)
from app.leveling import LEVELS
from app.main import app as api
from app.scenarios import DEFAULT_ID, SINGLE_NODE_ID
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)

F600_RAW = 4 * node_raw_tb(F600_DRIVES, F600_DRIVE_TB)
F910_RAW = 3 * node_raw_tb(F910_DRIVES, F910_DRIVE_TB)


def test_the_module_is_pure():
    assert_engine_is_pure(heal_module)


def test_the_two_heal_lines_the_spec_pins():
    assert F600_RAW == 245.76 and F910_RAW == 1105.92
    assert heal_line_tb(F600_RAW, 4) == 122.88
    assert heal_line_tb(F910_RAW, 3) == 368.64


def test_the_heal_line_is_the_usable_space_of_the_survivors():
    """Built the long way: drop a node, apply the engine's own usable
    fraction to what is left."""
    for nodes, drives, drive_tb in ((4, F600_DRIVES, F600_DRIVE_TB), (3, F910_DRIVES, F910_DRIVE_TB),
                                    (5, F910_DRIVES, F910_DRIVE_TB), (7, F910_DRIVES, F910_DRIVE_TB)):
        raw = nodes * node_raw_tb(drives, drive_tb)
        survivors = (nodes - 1) * node_raw_tb(drives, drive_tb)
        assert heal_line_tb(raw, nodes) == pytest.approx(survivors * usable_fraction(nodes - 1), abs=0.01)
        if nodes > 3:
            assert heal_line_tb(raw, nodes) == pytest.approx(pool_usable_tb(nodes - 1, drives, drive_tb), abs=0.01)


def test_below_the_pool_minimum_there_is_no_line():
    assert heal_line_tb(500.0, 2) == 0.0
    assert heal_line_tb(500.0, 1) == 0.0
    assert heal_share(2) == 0.0


@pytest.mark.parametrize("nodes, percent", [(3, 50.0), (4, 66.7), (5, 75.0), (7, 83.3), (10, 88.9)])
def test_the_specs_table(nodes, percent):
    assert round(100 * heal_share(nodes), 1) == percent
    row = next(r for r in heal_table() if r.nodes == nodes)
    assert row.heal_share_percent == percent
    assert row.survivors == nodes - 1
    assert row.survivors_below_pool_minimum == (nodes == 3)


def test_the_ten_node_row_differs_if_the_stripe_stops_widening():
    """The spec's 88.9% uses (N-1)/N at ten nodes, past the 16+2 stripe the
    twin assumes is the widest. Held at 16+2 the row is 90.0%. Both are
    served; up to nine nodes they agree."""
    assert round(100 * capped_heal_share(10), 1) == 90.0
    for n in range(3, 10):
        assert capped_heal_share(n) == pytest.approx(heal_share(n))


def test_the_share_rises_with_the_node_count():
    """For a fixed raw size per node, a bigger pool may be fuller."""
    shares = [heal_share(n) for n in range(3, 60)]
    assert all(a < b for a, b in zip(shares, shares[1:]))
    assert shares[0] == 0.5 and shares[-1] < 1.0
    per_node = node_raw_tb(F910_DRIVES, F910_DRIVE_TB)
    for n in range(3, 40):
        raw = n * per_node
        usable = raw * usable_fraction(n)
        assert heal_line_tb(raw, n) / usable == pytest.approx(heal_share(n), abs=1e-4)


def test_the_first_step_is_over_the_line_and_the_settled_step_is_under():
    report = heal_report(DEFAULT_ID, simulate())
    first, last = report.steps[0], report.steps[-1]
    f600 = first.pools[0]
    assert (f600.heal_line_tb, f600.heal_margin_tb, f600.can_heal) == (122.88, -27.12, False)
    assert first.worst_margin_tb == -27.12 and not first.all_can_heal
    assert last.all_can_heal
    assert [(p.model, p.heal_margin_tb, p.can_heal) for p in last.pools] == [
        ("F600", 62.88, True), ("F910", 278.64, True),
    ]


def test_the_move_is_what_makes_the_old_pool_healable():
    by_phase = {s.phase: s for s in heal_report(DEFAULT_ID, simulate()).steps}
    assert [by_phase[p].all_can_heal for p in ("running", "rack", "join", "pool", "policy")] == [False] * 5
    assert by_phase["move"].all_can_heal and by_phase["move"].worst_margin_tb == 12.88
    assert by_phase["tiered"].worst_margin_tb == 62.88


def test_one_node_bought_leaves_the_old_pool_over_the_line():
    report = heal_report(SINGLE_NODE_ID, simulate_single_node())
    assert all(not s.all_can_heal and s.worst_margin_tb == -27.12 for s in report.steps)
    stranded = report.steps[-1].pools[-1]
    assert stranded.provisioned is False and stranded.can_heal is None and stranded.heal_line_tb == 0.0


def test_margin_is_line_minus_data_on_every_step():
    for trace in (simulate(), simulate_single_node()):
        for state in trace:
            for pool in state.node_pools:
                h = pool_heal(pool)
                if not pool.provisioned:
                    continue
                assert h.heal_margin_tb == pytest.approx(h.heal_line_tb - pool.used_tb, abs=0.005)
                assert h.can_heal == (pool.used_tb <= h.heal_line_tb)
                assert h.heal_line_tb < pool.usable_tb
                assert h.raw_after_tb == pytest.approx(pool.raw_tb * (len(pool.node_ids) - 1) / len(pool.node_ids), abs=0.01)


def test_dells_default_reserve_and_free_space_guidance_beside_the_line():
    """Read on 2026-12-19: the default Virtual Hot Spare is one virtual
    drive, and Dell asks small clusters to keep 15 to 20% free. The spec
    proposed subtracting the reserve from the heal line; the page says the
    reserve is there to be used for re-protection, so it is shown beside the
    line instead. Neither keeps a four-node pool under the heal line."""
    f600 = heal_report(DEFAULT_ID, simulate()).steps[0].pools[0]
    assert f600.vhs_reserve_tb == F600_DRIVE_TB
    assert f600.writes_denied_above_tb == 178.56
    assert (f600.dell_free_band_low_tb, f600.dell_free_band_high_tb) == (147.46, 156.67)
    # The trace starts inside Dell's band and 27 TB over the heal line.
    assert f600.dell_free_band_low_tb <= f600.used_tb <= f600.dell_free_band_high_tb
    assert f600.heal_line_tb < f600.dell_free_band_low_tb < f600.writes_denied_above_tb


def test_the_three_node_pool_is_flagged_as_left_under_the_minimum():
    f910 = heal_report(DEFAULT_ID, simulate()).steps[-1].pools[1]
    assert f910.survivors == 2 and f910.survivors_below_pool_minimum
    assert f910.heal_line_percent == 50.0
    assert "two nodes" in heal_report(DEFAULT_ID, simulate()).steps[-1].reading


def test_the_route_serves_both_scenarios_and_refuses_others():
    body = client.get("/api/heal").json()
    assert body == client.get(f"/api/heal?scenario={DEFAULT_ID}").json()
    assert body["scenarioId"] == DEFAULT_ID and len(body["steps"]) == len(simulate())
    assert body["steps"][0]["pools"][0]["healMarginTb"] == -27.12
    other = client.get(f"/api/heal?scenario={SINGLE_NODE_ID}").json()
    assert len(other["steps"]) == len(simulate_single_node())
    assert client.get("/api/heal?scenario=two-nodes").status_code == 404


def test_the_trace_gains_nothing():
    """The heal figures live on their own route: a trace step and its pools
    carry the keys they always did."""
    step = client.get("/api/expand").json()["trace"][0]
    assert not any("heal" in k.lower() for k in step)
    assert not any("heal" in k.lower() for k in step["nodePools"][0])


def test_every_level_reads_differently_and_quotes_the_state():
    texts = {}
    for level in LEVELS:
        body = client.get(f"/api/heal?level={level}").json()
        texts[level] = (body["explanation"], body["steps"][0]["reading"])
        assert "27.12" in body["steps"][0]["reading"]
    assert len({t[0] for t in texts.values()}) == 5
    assert len({t[1] for t in texts.values()}) == 5
    assert len(texts[1][0]) > len(texts[5][0])


def test_every_dell_sentence_names_its_page_and_the_rest_is_called_the_twins():
    body = client.get("/api/heal").json()
    assert "twin" in body["derivation"] and "not Dell" in body["derivation"]
    assert len(body["sources"]) == 3
    for s in body["sources"]:
        assert s["url"].startswith("https://www.dell.com/en-us/infohub/articles/")
        assert s["quote"] and s["settles"]
