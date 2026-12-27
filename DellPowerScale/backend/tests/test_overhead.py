"""DCI-394: what OneFS protection costs by node count.

Dell's layouts are the table read on 2026-12-18; every terabyte is recomputed
here from the trace's own raw figures with plain arithmetic, not by calling
the function under test on itself.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import overhead as oh
from app.anatomy import ANATOMY
from app.engine import _states, simulate, trace_steps
from app.main import app as api
from app.scenarios import HAPPY, REPROTECT, SCENARIOS, overhead_response
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

client = TestClient(api)
STEPS = trace_steps(_states())
PROFILE = TraceProfile(
    phases=["off", "form", "stripe", "serve", "fill", "addnode", "rebalance", "served"],
    anatomy=ANATOMY)


def test_the_modules_are_pure():
    import app.scenarios as scenarios_module

    assert_engine_is_pure(oh)
    assert_engine_is_pure(scenarios_module)


def test_dells_table_as_published():
    assert oh.layout(4) == (6, 2)
    assert oh.layout(6) == (10, 2)
    assert oh.layout(3) == (4, 2) and oh.layout(5) == (8, 2) and oh.layout(8) == (14, 2)
    # The stripe stops at 16 data units from nine nodes up.
    assert all(oh.layout(n) == (16, 2) for n in (9, 10, 12, 14, 16, 18, 20, 30))
    assert sorted(oh.TABLE) == [3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 30]


def test_dells_percentages_are_the_layouts_rounded():
    for nodes, (d, f, pct) in oh.TABLE.items():
        assert abs(100 * f / (d + f) - float(pct.rstrip("%"))) < 0.51, nodes


def test_a_row_dell_does_not_publish_is_refused():
    for n in (2, 11, 13, 25, 31):
        with pytest.raises(LookupError):
            oh.layout(n)


def test_usable_capacity_at_four_and_six_nodes():
    assert 400 * oh.usable_share(4) == 300
    assert 600 * oh.usable_share(6) == pytest.approx(500)
    assert 600 * oh.usable_share(4) == 450


def test_the_expansion_priced_both_ways():
    e = oh.expansion(STEPS[4], STEPS[5])
    assert (e.old_nodes, e.new_nodes) == (4, 6)
    assert e.kept_on_disk_tb == 0.81 * 400 == 324
    assert e.file_tb == pytest.approx(324 * 6 / 8) == pytest.approx(243)
    assert e.kept_percent == pytest.approx(54)            # the trace's own figure
    assert e.reprotected_on_disk_tb == pytest.approx(243 * 12 / 10) == pytest.approx(291.6)
    assert e.reprotected_percent == pytest.approx(48.6)
    assert e.freed_tb == pytest.approx(32.4)
    assert (e.usable_before_tb, e.usable_if_layout_stayed_tb) == (300, 450)
    assert e.usable_after_tb == pytest.approx(500)
    assert e.raw_after_tb / e.raw_before_tb == 1.5
    assert e.usable_after_tb / e.usable_before_tb == pytest.approx(5 / 3)


def test_the_two_background_jobs():
    e = oh.expansion(STEPS[4], STEPS[5])
    assert e.moved_tb == pytest.approx(324 * 2 / 6) == pytest.approx(108)
    assert e.rewritten_tb == pytest.approx(291.6)
    assert e.write_ratio == pytest.approx(2.7)
    # 2 GB/s, an estimate: 108,000 GB / 2 = 54,000 s; 291,600 / 2 = 145,800 s.
    assert e.moved_hours == pytest.approx(15.0)
    assert e.rewritten_hours == pytest.approx(40.5)
    # The ratio does not depend on the assumed rate.
    assert oh.expansion(STEPS[4], STEPS[5], gb_per_s=0.5).write_ratio == pytest.approx(2.7)


def test_autobalance_matches_the_engines_own_gauges():
    """108 TB is what the trace's gauges put on the two new nodes."""
    served = simulate()[5]   # the join: old nodes at 81 TB, new at 0
    mean = sum(served.node_used_tb.values()) / served.nodes
    assert 2 * mean == pytest.approx(oh.autobalance_moved_tb(324, 4, 6))


def test_the_default_ledger_is_the_trace_to_the_terabyte():
    rows = oh.ledger(STEPS)
    for s, r in zip(simulate(), rows, strict=True):
        assert r.on_disk_tb == pytest.approx(s.capacity_tb * s.used_percent / 100 if s.nodes else 0)
        if s.nodes:
            assert r.used_percent == pytest.approx(s.used_percent)
            assert r.file_tb + r.protection_tb == pytest.approx(r.on_disk_tb)
    assert [r.usable_tb for r in rows[1:5]] == [300] * 4
    assert rows[5].usable_tb == pytest.approx(500)
    # Old files at 6 + 2, free space taken at 10 + 2: 243 + 276 x 10/12.
    assert rows[5].holds_as_laid_out_tb == pytest.approx(243 + (600 - 324) * 10 / 12)
    assert rows[5].holds_as_laid_out_tb == pytest.approx(473)
    assert not rows[5].reprotected and rows[4].reprotected
    # 18 TB of raw arrives after the join, written at 10 + 2: 15 TB of files.
    assert rows[7].file_tb == pytest.approx(243 + 15)


def test_the_reprotect_ledger():
    rows = oh.ledger(STEPS, reprotect=True)
    assert [r.on_disk_tb for r in rows[:6]] == [r.on_disk_tb for r in oh.ledger(STEPS)[:6]]
    assert rows[6].on_disk_tb == pytest.approx((324 + 291.6) / 2) == pytest.approx(307.8)
    assert rows[7].on_disk_tb == pytest.approx(291.6 + 18) == pytest.approx(309.6)
    assert rows[7].used_percent == pytest.approx(51.6)
    assert rows[7].reprotected and rows[7].holds_as_laid_out_tb == pytest.approx(500)
    # The same files in both outcomes: only the space they take differs.
    assert [r.file_tb for r in rows] == pytest.approx([r.file_tb for r in oh.ledger(STEPS)])


def test_the_default_trace_does_not_carry_the_new_fields():
    for s in simulate():
        dumped = s.model_dump(by_alias=True)
        assert not {"protection", "layoutData", "usableTb", "onDiskTb", "reprotected"} & set(dumped)
    assert simulate(reprotect_after_expand=False) == simulate()


def test_the_reprotect_trace():
    trace = simulate(reprotect_after_expand=True)
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(lambda: simulate(reprotect_after_expand=True))
    base = simulate()
    assert [s.phase for s in trace] == [s.phase for s in base]
    assert [s.used_percent for s in trace] == [0, 0, 0, 18, 81, 54, 51, 52]
    assert all(s.namespaces == 1 for s in trace if s.nodes)
    assert all(s.migrations_required == 0 for s in trace)
    assert [s.capacity_tb for s in trace] == [s.capacity_tb for s in base]
    assert [s.active_regions for s in trace] == [s.active_regions for s in base]
    # The first six states differ only by the opt-in fields.
    for a, b in zip(trace[:6], base[:6], strict=True):
        assert a.description == b.description and a.node_used_tb == b.node_used_tb
    last = trace[-1]
    assert (last.layout_data, last.layout_fec, last.usable_tb) == (10, 2, 500)
    assert last.on_disk_tb == 309.6 and last.file_tb == 258 and last.reprotected
    assert trace[5].reprotected is False and trace[4].usable_tb == 300
    for s in trace:
        if s.nodes:
            assert sum(s.node_used_tb.values()) == pytest.approx(s.on_disk_tb, abs=0.01)
    # Emptier than the default with nothing deleted.
    assert last.used_percent < base[-1].used_percent
    assert last.file_tb == pytest.approx(oh.ledger(STEPS)[-1].file_tb)


def test_reprotect_prose_quotes_the_ledger():
    from app.leveling import resolve

    trace = simulate(reprotect_after_expand=True)
    for level in (1, 2, 3, 4, 5):
        mid, end = resolve(trace[6].description, level), resolve(trace[7].description, level)
        assert "307.8" in mid and "291.6" in mid and "51%" in mid
        assert "309.6" in end and "52%" in end and "291.6" in end


def test_routes():
    assert client.get("/api/namespace").json() == client.get(
        f"/api/namespace?scenario={HAPPY}").json()
    assert client.get("/api/namespace?scenario=nope").status_code == 404
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == [s.id for s in SCENARIOS] == [HAPPY, REPROTECT]
    trace = client.get(f"/api/namespace?scenario={REPROTECT}").json()["trace"]
    assert trace[7]["usedPercent"] == 52 and trace[7]["usableTb"] == 500
    body = client.get("/api/overhead").json()
    assert set(body["ledgers"]) == {HAPPY, REPROTECT}
    assert body["expansion"]["reprotectedPercent"] == 48.6
    assert body["expansion"]["assumedGbPerS"] == 2.0
    assert [r["nodes"] for r in body["table"]][:4] == [3, 4, 5, 6]
    for level in range(1, 6):
        assert client.get(f"/api/overhead?level={level}").status_code == 200


def test_the_copy_claims_neither_outcome_and_labels_estimates():
    r = overhead_response()
    from app.leveling import resolve

    for level in range(1, 6):
        note = resolve(r.restripe_note, level)
        assert "does not say" in note or "silent" in note
        assert "rough guide" in resolve(r.guide_note, level)
    assert r.hours_note.startswith("Estimates.") and "2 GB/s" in r.hours_note
