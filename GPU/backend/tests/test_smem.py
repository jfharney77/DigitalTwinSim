"""DCI-019: shared-memory bank conflicts and the one-column padding fix."""

from __future__ import annotations

import math

import pytest

from app.engine import analyze, attach_energy, simulate
from app.models import Workload
from app.profiles import GENERIC_128, H100_SXM
from app.smem import (
    bank_conflict_degree,
    bank_loads,
    replay_cycles,
    store_warps,
    tile_bytes,
    tile_store,
)
from app.tune import ledger


# --- the arithmetic ---------------------------------------------------------


@pytest.mark.parametrize("stride", range(1, 65))
def test_strided_warp_degree_is_gcd(stride):
    words = [100 + i * stride for i in range(32)]
    assert bank_conflict_degree(words) == math.gcd(stride, 32)
    loads = bank_loads(words)
    assert sum(loads) == 32 and max(loads) == math.gcd(stride, 32)
    assert sum(1 for x in loads if x) == 32 // math.gcd(stride, 32)


def test_broadcast_and_empty():
    assert bank_conflict_degree([7] * 32) == 1  # one word, every lane: free
    assert bank_conflict_degree([0, 32, 0, 32]) == 2  # two distinct words, one bank
    assert bank_conflict_degree([]) == 0


@pytest.mark.parametrize("bits", [32, 16, 8, 4])
@pytest.mark.parametrize("t", [2, 3, 4, 7, 8, 16, 31, 32, 33, 64])
def test_row_major_is_always_conflict_free(t, bits):
    assert tile_store("row", t, t, t, bits)[0] == 1


@pytest.mark.parametrize("bits", [32, 16, 8, 4])
@pytest.mark.parametrize("t", [32, 64])
def test_one_word_of_padding_fixes_warp_wide_tiles(t, bits):
    # When a warp is one tile row (T a multiple of 32), one word of padding
    # makes the transposed store's word stride odd: every bank distinct.
    assert tile_store("transposed", t, t, t, bits)[0] > 1
    assert tile_store("transposed_padded", t, t, t, bits)[0] == 1


def test_where_one_word_of_padding_is_not_the_fix():
    # The model generates the real addresses, so it also shows the trick's
    # limits. T = 31: the unpadded stride (31) is already odd and clean, and
    # padding makes it 32: one bank, 31 deep. T = 16 fp32: a warp spans two
    # rows, and stride 17 still lands lanes tx = 0 and 15 of adjacent rows
    # in one bank: 2-way, down from 8. T = 8: four rows per warp, 2-way
    # either way.
    assert tile_store("transposed", 31, 31, 31, 32)[0] == 1
    assert tile_store("transposed_padded", 31, 31, 31, 32)[0] == 31
    assert tile_store("transposed", 16, 16, 16, 32)[0] == 8
    assert tile_store("transposed_padded", 16, 16, 16, 32)[0] == 2
    assert tile_store("transposed", 8, 8, 8, 32)[0] == 2
    assert tile_store("transposed_padded", 8, 8, 8, 32)[0] == 2


def test_the_spec_table_at_t32_fp32():
    # One warp is one tile row ty; lane tx stores at tx*L + ty.
    assert tile_store("row", 32, 32, 32, 32)[0] == 1
    deg, replay, loads = tile_store("transposed", 32, 32, 32, 32)
    assert deg == 32
    assert replay == 32 * 31  # 32 warps, each 31 extra cycles
    assert sorted(loads) == [0] * 31 + [32]  # one bank 32 deep
    deg, replay, loads = tile_store("transposed_padded", 32, 32, 32, 32)
    assert (deg, replay) == (1, 0)
    assert loads == [1] * 32  # padding spreads it flat


def test_t16_counts_the_real_32_addresses():
    # At T = 16 a warp covers two tile rows (ty = 2w, 2w+1; tx = 0..15), so
    # its transposed stores are at 16*tx + ty: banks {ty, ty+16} for even
    # and odd tx, two rows -> 4 banks, 8 distinct words each. Degree 8, not
    # the 16 a one-row reading of the spec table suggests.
    assert tile_store("transposed", 16, 16, 16, 32)[0] == 8
    # fp16 packs two elements per word: words 8*tx + ty//2; the warp's two
    # rows share words (broadcast), and 8*tx mod 32 takes 4 values -> 4 banks
    # of 4 words. Brute force agrees with this hand count.
    assert tile_store("transposed", 16, 16, 16, 16)[0] == 4
    w = store_warps("transposed", 16, 16, 16, 16)[0]
    assert bank_conflict_degree(w) == 4
    assert tile_store("transposed_padded", 16, 16, 16, 16)[0] == 1  # 2 elements = 1 word


def test_ragged_edges_store_only_the_tile():
    warps = store_warps("transposed", 4, 3, 2, 32)
    assert sum(len(w) for w in warps) == 3 * 2
    assert replay_cycles("row", 4, 3, 2, 32) == 0


def test_padding_costs_one_word_per_row():
    assert tile_bytes("transposed_padded", 32, 32) - tile_bytes("row", 32, 32) == 32 * 4
    assert tile_bytes("transposed", 32, 32) == tile_bytes("row", 32, 32)
    # One word per row whatever the dtype: two fp16 elements, eight fp4.
    assert tile_bytes("transposed_padded", 32, 16) - tile_bytes("row", 32, 16) == 32 * 4
    assert tile_bytes("transposed_padded", 32, 4) - tile_bytes("row", 32, 4) == 32 * 4


# --- the engine -------------------------------------------------------------


def wl(**kw):
    return Workload(**{"N": 32, "tile_size": 32, **kw})


@pytest.mark.parametrize("double_buffer", [False, True])
@pytest.mark.parametrize("t,n", [(32, 32), (32, 48), (32, 64), (4, 4), (5, 12)])
def test_padded_is_row_major_except_the_readout(t, n, double_buffer):
    # Warp-wide tiles (and tiles too small to conflict at all).
    row = simulate(GENERIC_128, wl(N=n, tile_size=t, double_buffer=double_buffer))
    pad = simulate(GENERIC_128, wl(N=n, tile_size=t, double_buffer=double_buffer,
                                   smem_layout="transposed_padded"))
    assert [s.model_dump() for s in row] == [s.model_dump() for s in pad]
    a = analyze(GENERIC_128, wl(N=n, tile_size=t, double_buffer=double_buffer))
    b = analyze(GENERIC_128, wl(N=n, tile_size=t, double_buffer=double_buffer,
                                smem_layout="transposed_padded"))
    assert b.smem is not None and b.smem.replay_cycles == 0
    assert a.model_copy(update={"smem": b.smem}) == b


@pytest.mark.parametrize("double_buffer", [False, True])
def test_transposed_changes_only_cycles(double_buffer):
    base = wl(N=32, tile_size=8, double_buffer=double_buffer)
    tr = wl(N=32, tile_size=8, double_buffer=double_buffer, smem_layout="transposed")
    a, b = simulate(GENERIC_128, base), simulate(GENERIC_128, tr)
    assert len(a) == len(b)
    for x, y in zip(a, b):
        assert x.phase == y.phase and x.mac_done == y.mac_done
        assert x.core_state == y.core_state
        if x.phase == "load":
            assert y.cycle_cost > x.cycle_cost
        else:
            assert y.cycle_cost == x.cycle_cost
    sa, sb = analyze(GENERIC_128, base), analyze(GENERIC_128, tr)
    assert sb.bytes_moved == sa.bytes_moved  # no HBM byte moves
    assert sb.arithmetic_intensity == sa.arithmetic_intensity
    assert sb.ridge_point == sa.ridge_point
    assert sb.serial_cycles - sa.serial_cycles == sb.smem.replay_cycles
    assert sb.pipelined_cycles >= sa.pipelined_cycles
    # Energy rises with the replays (they are billed at the load state's watts).
    ea = attach_energy(sa, a).energy_joules
    eb = attach_energy(sb, b).energy_joules
    assert eb > ea


def test_trace_replays_add_up_to_the_summary():
    w = wl(N=24, tile_size=8, smem_layout="transposed")
    tr = simulate(GENERIC_128, w)
    base = simulate(GENERIC_128, wl(N=24, tile_size=8))
    extra = sum(y.cycle_cost - x.cycle_cost for x, y in zip(base, tr))
    assert extra == analyze(GENERIC_128, w).smem.replay_cycles
    # 3 x 3 output tiles x 3 k-tiles = 27 A stores, each paying the same
    # replays (a warp covers four rows, lanes tx and tx + 4 share a bank):
    per = tile_store("transposed", 8, 8, 8, 32)[1]
    assert extra == 27 * per


def test_double_buffering_hides_replays_only_while_compute_is_longer():
    # Pipelined = first load + max(compute, load side - first load): replays
    # join the load side, so they vanish behind a long compute and show once
    # the load side outgrows it.
    for t in (4, 8, 16, 32):
        a = analyze(GENERIC_128, wl(N=32, tile_size=t, double_buffer=True))
        b = analyze(GENERIC_128, wl(N=32, tile_size=t, double_buffer=True,
                                    smem_layout="transposed"))
        first_extra = tile_store("transposed", t, t, t, 32)[1]
        hidden = b.pipelined_cycles - a.pipelined_cycles
        assert first_extra <= hidden <= b.smem.replay_cycles


def test_readout_on_request_and_off_by_default():
    assert analyze(GENERIC_128, wl()).smem is None
    s = analyze(GENERIC_128, wl(banks=True)).smem
    assert s is not None and s.layout == "row" and s.conflict_degree == 1
    assert s.store_stride_elements == 1 and s.replay_cycles == 0
    t = analyze(H100_SXM, wl(smem_layout="transposed")).smem
    assert (t.conflict_degree, t.store_stride_elements) == (32, 32)
    assert max(t.bank_loads) == t.conflict_degree
    p = analyze(H100_SXM, wl(smem_layout="transposed_padded")).smem
    assert (p.conflict_degree, p.store_stride_elements) == (1, 33)
    h = analyze(H100_SXM, wl(smem_layout="transposed_padded", dtype="fp16")).smem
    assert (h.conflict_degree, h.store_stride_elements) == (1, 34)


@pytest.mark.parametrize("double_buffer", [False, True])
@pytest.mark.parametrize("layout", ["transposed", "transposed_padded"])
def test_tuner_ledger_matches_the_trace_with_replays(layout, double_buffer):
    for t in (3, 8, 12):
        w = Workload(N=12, tile_size=t, smem_layout=layout,
                     double_buffer=double_buffer, dtype="fp16")
        tr = simulate(H100_SXM, w)
        e, c = ledger(H100_SXM, w)
        assert c == sum(s.cycle_cost for s in tr)
        assert e == pytest.approx(attach_energy(analyze(H100_SXM, w), tr).energy_joules,
                                  rel=1e-12)


def test_chained_workloads_inherit_the_layout():
    from app.mlp import simulate_mlp

    a, _ = simulate_mlp(GENERIC_128, Workload(kind="mlp_step", N=8, tile_size=8))
    b, _ = simulate_mlp(GENERIC_128, Workload(kind="mlp_step", N=8, tile_size=8,
                                              smem_layout="transposed"))
    assert sum(s.cycle_cost for s in b) > sum(s.cycle_cost for s in a)
    assert [s.mac_done for s in a] == [s.mac_done for s in b]
