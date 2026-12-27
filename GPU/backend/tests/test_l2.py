"""DCI-029: an illustrative L2 cache and the tile launch order."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine import analyze, attach_energy, simulate
from app.l2 import L2, misses, replay_order, tile_order
from app.main import app
from app.models import Workload
from app.profiles import GENERIC_128, H100_SXM, RTX_4060_LAPTOP
from app.tune import autotune

client = TestClient(app)

# The spec's table: nt = 8 tiles per side, nk = 8, LRU, block misses.
TABLE = {
    16: (576, 576, 768, 640),
    32: (576, 576, 320, 640),
    48: (576, 576, 320, 192),
    96: (128, 128, 128, 191),
}


@pytest.mark.parametrize("cap", sorted(TABLE))
def test_the_spec_table(cap):
    got = (
        misses(8, 8, 8, cap, "row"),
        misses(8, 8, 8, cap, "col"),
        misses(8, 8, 8, cap, "grouped", 2),
        misses(8, 8, 8, cap, "grouped", 4),
    )
    assert got == TABLE[cap]


def test_closed_forms():
    nt = nk = 8
    assert misses(nt, nt, nk, 0) == 2 * nt * nt * nk  # no cache
    assert misses(nt, nt, nk, 10_000) == 2 * nt * nk  # compulsory
    # row: A strip + B strip fit, all of B does not -> B re-read per tile row
    assert misses(nt, nt, nk, 2 * nk + 4) == nt * nk + nt * nt * nk
    for g in (2, 4):
        cap = (g + 2) * nk
        assert misses(nt, nt, nk, cap, "grouped", g) == nt * nk + (nt // g) * nt * nk


def test_orders_visit_every_tile_once():
    for order, g in (("row", 2), ("col", 2), ("grouped", 2), ("grouped", 3)):
        v = tile_order(5, 7, order, g)
        assert sorted(v) == [(i, j) for i in range(5) for j in range(7)]
    assert tile_order(2, 2, "col") == [(0, 0), (1, 0), (0, 1), (1, 1)]
    assert tile_order(4, 2, "grouped", 2)[:4] == [(0, 0), (1, 0), (0, 1), (1, 1)]


def test_lru_evicts_least_recent():
    c = L2(2)
    assert not c.access("a") and not c.access("b")
    assert c.access("a")  # a is now most recent
    assert not c.access("c")  # evicts b
    assert c.access("a") and not c.access("b")


# --- the engine -------------------------------------------------------------

FLIP = dict(N=64, tile_size=8, l2_blocks=48)  # nt = nk = 8, the table's case


def test_no_cache_row_major_is_the_old_trace():
    a = simulate(GENERIC_128, Workload(N=12, tile_size=4))
    b = simulate(GENERIC_128, Workload(N=12, tile_size=4, l2_blocks=0, tile_order="row"))
    assert a == b
    assert analyze(GENERIC_128, Workload(N=12, tile_size=4)).l2 is None


@pytest.mark.parametrize("double_buffer", [False, True])
@pytest.mark.parametrize("order,g", [("row", 2), ("col", 2), ("grouped", 2), ("grouped", 4)])
def test_engine_invariants(order, g, double_buffer):
    w = Workload(N=32, tile_size=4, l2_blocks=48, tile_order=order, group_rows=g,
                 double_buffer=double_buffer)
    tr = simulate(RTX_4060_LAPTOP, w)
    s = analyze(RTX_4060_LAPTOP, w)
    l2 = s.l2
    assert l2.hits + l2.misses == l2.block_loads == 2 * 8 * 8 * 8
    assert l2.misses >= l2.compulsory_misses == 2 * 8 * 8
    assert l2.dram_bytes >= l2.compulsory_bytes
    assert l2.no_cache_bytes == s.bytes_moved
    assert tr[-1].mac_done == 32 ** 3
    macs = [x.mac_done for x in tr]
    assert macs == sorted(macs)
    assert s.arithmetic_intensity == pytest.approx(32 ** 3 / l2.dram_bytes)
    if not double_buffer:
        loads = [x for x in tr if x.phase == "load"]
        assert sum(x.cycle_cost for x in loads) == s.load_cycles_total
        assert len(loads) == len(l2.load_hits)
        visit = tile_order(8, 8, order, g)
        assert [(x.tile_row, x.tile_col) for x in loads[::8]] == visit


def test_engine_reproduces_the_table():
    for cap, row in TABLE.items():
        for order, g, want in (("row", 2, row[0]), ("col", 2, row[1]),
                               ("grouped", 2, row[2]), ("grouped", 4, row[3])):
            s = analyze(GENERIC_128, Workload(N=64, tile_size=8, l2_blocks=cap,
                                              tile_order=order, group_rows=g))
            assert s.l2.misses == want, (cap, order, g)


def test_the_regime_flips_on_tile_order_alone():
    # RTX 4060 Laptop, N = 64, T = 8, fp32, 48 blocks: the table's case.
    row = analyze(RTX_4060_LAPTOP, Workload(**FLIP, tile_order="row"))
    grp = analyze(RTX_4060_LAPTOP, Workload(**FLIP, tile_order="grouped", group_rows=4))
    assert row.regime == "memory" and grp.regime == "compute"
    assert row.ridge_point == grp.ridge_point == 2.0
    # 576 vs 192 block misses of 256 B each
    assert (row.l2.dram_bytes, grp.l2.dram_bytes) == (576 * 256, 192 * 256)
    assert grp.serial_cycles < row.serial_cycles


def test_hits_are_cheaper_and_energy_follows_the_trace():
    w0 = Workload(N=32, tile_size=4)
    w1 = Workload(N=32, tile_size=4, l2_blocks=48, tile_order="grouped", group_rows=4)
    t1 = simulate(H100_SXM, w1)
    s1 = attach_energy(analyze(H100_SXM, w1), t1)
    s0 = attach_energy(analyze(H100_SXM, w0), simulate(H100_SXM, w0))
    assert s1.load_cycles_total < s0.load_cycles_total
    assert s1.energy_joules < s0.energy_joules


def test_scaleup_and_chained_runs_ignore_the_cache():
    a = simulate(H100_SXM, Workload(N=8, gpus=2))
    b = simulate(H100_SXM, Workload(N=8, gpus=2, l2_blocks=16, tile_order="col"))
    assert a == b
    assert analyze(H100_SXM, Workload(N=8, gpus=2, l2_blocks=16)).l2 is None


def test_tuner_reports_that_it_does_not_search_the_cache():
    r = autotune(GENERIC_128, Workload(N=8, l2_blocks=16, tile_order="grouped"))
    assert any("L2" in s.reason for s in r.skipped)


def test_api_round_trip():
    p = RTX_4060_LAPTOP.model_dump(by_alias=True)
    body = client.post("/api/simulate", json={"profile": p, "workload": {
        "N": 64, "tileSize": 8, "l2Blocks": 48, "tileOrder": "grouped", "groupRows": 4,
    }}).json()
    l2 = body["summary"]["l2"]
    assert l2["misses"] == 192 and l2["compulsoryMisses"] == 128
    assert set(l2) >= {"capacityBlocks", "tileOrder", "groupRows", "hitRate",
                       "dramBytes", "compulsoryBytes", "noCacheBytes", "loadHits"}
    assert body["summary"]["regime"] == "compute"
