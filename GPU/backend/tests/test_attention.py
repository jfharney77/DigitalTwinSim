"""DCI-044: fused attention. The score matrix never leaves the chip; whether
that saves traffic depends on how much on-chip memory there is."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.attention import (
    KB,
    attention_bytes,
    flash_blocks,
    footprints,
    online_softmax_attention,
    scale_row,
)
from app.llm import (
    FUSED_OPS_PER_TOKEN,
    attention_info,
    llm_mac_total,
    matmul,
    scale_m,
    simulate_llm,
    softmax_rows,
    transpose,
)
from app.main import app
from app.models import Workload, dtype_bytes
from app.profiles import DEFAULT_PROFILE, H100_SXM, PROFILES, RTX_4060_LAPTOP, SMEM_SOURCES

GPU_DIR = Path(__file__).resolve().parents[2]


def lcg_matrix(rows: int, cols: int, seed: int) -> list[list[float]]:
    """Deterministic pseudo-random values in [-2, 2) (no `random` module)."""
    state = seed * 2654435761 % 2**32 or 1
    out = []
    for _ in range(rows):
        row = []
        for _ in range(cols):
            state = (1103515245 * state + 12345) % 2**31
            row.append(4.0 * state / 2**31 - 2.0)
        out.append(row)
    return out


def reference(q, k, v):
    d = len(q[0])
    return matmul(softmax_rows(scale_m(matmul(q, transpose(k)), 1 / math.sqrt(d))), v)


def assert_close(a, b, rel=1e-9):
    for ra, rb in zip(a, b):
        for x, y in zip(ra, rb):
            assert abs(x - y) <= rel * max(1.0, abs(y)), (x, y)


# --- numerics -------------------------------------------------------------------

@pytest.mark.parametrize("nq,nk,d,b_r,b_c", [
    (8, 8, 4, 2, 2),     # blocks divide N
    (8, 8, 4, 3, 5),     # blocks that do not divide N
    (7, 13, 5, 4, 3),    # rectangular, ragged everywhere
    (6, 6, 3, 6, 6),     # one block: plain softmax
    (5, 9, 4, 1, 1),     # one row and one key at a time
])
def test_fused_output_equals_the_three_op_path(nq, nk, d, b_r, b_c):
    q, k, v = lcg_matrix(nq, d, 1), lcg_matrix(nk, d, 2), lcg_matrix(nk, d, 3)
    out, steps = online_softmax_attention(q, k, v, b_r, b_c)
    assert_close(out, reference(q, k, v))
    assert len(steps) == math.ceil(nq / b_r) * math.ceil(nk / b_c)


def test_the_rescale_case_a_row_whose_maximum_arrives_in_the_last_block():
    d, n = 4, 9
    q = [[1.0, 0.0, 0.0, 0.0] for _ in range(3)]
    k = [[0.1 * j, 0.0, 0.0, 0.0] for j in range(n - 1)] + [[50.0, 0.0, 0.0, 0.0]]
    v = lcg_matrix(n, d, 7)
    out, steps = online_softmax_attention(q, k, v, 3, 4)
    assert_close(out, reference(q, k, v))
    # the running maximum jumps at the last key block, so the old sum and
    # output were rescaled by exp(m - m') there
    assert steps[-1]["m"][0] > steps[-2]["m"][0] + 10
    assert steps[-1]["m"][0] == pytest.approx(50.0 / math.sqrt(d))


def test_large_scores_do_not_overflow():
    q = [[30.0, 30.0]]
    k = [[30.0, 30.0], [-30.0, 30.0], [30.0, -30.0]]
    v = [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]
    out, _ = online_softmax_attention(q, k, v, 1, 1)
    assert_close(out, reference(q, k, v))


# --- the books ------------------------------------------------------------------

SPEC_TABLE = [  # (N, on-chip KB, unfused MB, fused MB, ratio), d = 128, fp16
    (4096, 48, 138.4, 182.5, 0.76),
    (4096, 100, 138.4, 88.1, 1.57),
    (4096, 228, 138.4, 69.2, 2.00),
    (16384, 100, 2164, 1384, 1.56),
]


@pytest.mark.parametrize("n,kb,un_mb,fu_mb,ratio", SPEC_TABLE)
def test_the_spec_table_is_reproduced(n, kb, un_mb, fu_mb, ratio):
    r = scale_row(n, 128, 2.0, kb * KB)
    digits = 1 if un_mb < 1000 else 0
    assert round(r["unfused_bytes"] / 1e6, digits) == un_mb
    assert round(r["fused_bytes"] / 1e6, digits) == fu_mb
    assert round(r["ratio"], 2) == ratio


def test_the_table_rows_come_out_of_attention_info_for_real_dies():
    w = Workload(kind="llm_decode", N=4, prefill=True, attention="fused")
    def rows(profile, this_die):
        return {(r.seq_len, r.smem_bytes): r for r in attention_info(profile, w).scale
                if r.this_die is this_die}
    h100, ada = rows(H100_SXM, True), rows(RTX_4060_LAPTOP, True)
    assert round(h100[(4096, 228 * KB)].ratio, 2) == 2.00
    assert round(ada[(4096, 100 * KB)].ratio, 2) == 1.57
    assert round(ada[(16384, 100 * KB)].fused_bytes / 1e6) == 1384
    reference = rows(H100_SXM, False)
    assert round(reference[(4096, 48 * KB)].ratio, 2) == 0.76
    assert set(reference) == {(4096, kb * KB) for kb in (48, 100, 228)}
    # 537 MB of S per head at N = 16,384 unfused; a few hundred KB fused
    assert round(ada[(16384, 100 * KB)].footprint_unfused / 1e6) == 537


def test_hand_calculation_at_48_kb():
    # B_c = floor(49152 / (4 * 128 * 2)) = 48, B_r = 48, T_r = ceil(4096/48) = 86
    assert flash_blocks(48 * KB, 128, 2.0) == (48, 48)
    un, fu = attention_bytes(4096, 4096, 128, 2.0, 48)
    assert un == 2 * (4 * 4096 * 128 + 4 * 4096 * 4096) == 138_412_032
    assert fu == 2 * (2 * 4096 * 128) * (1 + 86) == 182_452_224


def test_the_ratio_tends_to_2_br_over_d_as_n_grows():
    for kb in (48, 100, 228):
        b_r, _ = flash_blocks(kb * KB, 128, 2.0)
        un, fu = attention_bytes(10**6, 10**6, 128, 2.0, b_r)
        assert un / fu == pytest.approx(2 * b_r / 128, rel=0.01)


def test_the_ratio_barely_moves_with_n_and_moves_with_memory():
    by_n = [scale_row(n, 128, 2.0, 100 * KB)["ratio"] for n in (2048, 4096, 16384)]
    assert max(by_n) - min(by_n) < 0.05
    by_m = [scale_row(4096, 128, 2.0, kb * KB)["ratio"] for kb in (48, 100, 228)]
    assert by_m == sorted(by_m) and by_m[0] < 1 < by_m[1]


def test_the_fused_working_set_fits_on_chip():
    for kb in (48, 64, 100, 228):
        for d in (64, 128):
            b_r, b_c = flash_blocks(kb * KB, d, 2.0)
            assert footprints(4096, 4096, d, 2.0, b_r, b_c)[1] <= kb * KB


def test_decode_saves_only_the_s_and_p_round_trip():
    # one query row: T_r = 1, so fused = unfused - 4·S·b
    for s in (9, 64, 4096):
        un, fu = attention_bytes(1, s, 128, 2.0, 1)
        assert un - fu == 4 * s * 2


# --- the toy trace ------------------------------------------------------------

CASES = [
    dict(N=4, prefill=True),
    dict(N=4, prefill=True, tileSize=2),
    dict(N=8, prefill=True, tileSize=3),
    dict(N=4, tileSize=2),
    dict(N=4, steps=3, kvLen=9),
    dict(N=8, kvLen=16, tileSize=5, dtype="fp16"),
]


def fused_run(profile=DEFAULT_PROFILE, **kw):
    w = Workload(kind="llm_decode", attention="fused", **kw)
    trace, info = simulate_llm(profile, w)
    return w, trace, info


@pytest.mark.parametrize("kw", CASES)
def test_fused_trace_keeps_the_engine_invariants(kw):
    w, trace, _ = fused_run(**kw)
    total = DEFAULT_PROFILE.total_cores()
    assert trace[0].phase == "idle" and trace[-1].phase == "done"
    assert trace[-1].mac_done == trace[-1].mac_total == llm_mac_total(w)
    prev = 0
    for s in trace:
        assert s.mac_total == llm_mac_total(w)
        assert prev <= s.mac_done <= s.mac_total
        prev = s.mac_done
        assert s.active_cores <= total
        assert s.utilization == s.active_cores / total
        assert len(s.core_state) == total
    # one cycle per state; the done bookend repeats the last cycle (spec_26)
    assert [s.cycle for s in trace[:-1]] == list(range(len(trace) - 1))
    assert trace[-1].cycle == trace[-2].cycle


@pytest.mark.parametrize("kw", CASES)
def test_no_fused_state_writes_s_or_p(kw):
    w, trace, info = fused_run(**kw)
    names = [op.name for op in info.ops]
    assert len(names) == w.steps * FUSED_OPS_PER_TOKEN
    assert not [x for x in names if x.startswith(("S =", "A = P", "softmax"))]
    fused_ops = [i for i, op in enumerate(info.ops) if op.kind == "fused"]
    assert len(fused_ops) == w.steps
    b_r = w.n if not w.prefill else (w.tile_size if 0 < w.tile_size < w.n else w.n)
    for op in fused_ops:
        states = [s for s in trace if s.op_index == op]
        # the only writes are O_i, one per query block
        assert sum(s.phase == "writeback" for s in states) == math.ceil(w.n / b_r)


@pytest.mark.parametrize("kw", [c for c in CASES if c.get("prefill")])
def test_the_fused_traces_traffic_is_the_closed_form(kw):
    """Q in and O out once per query block, K and V once per (i, j) block:
    summed over the trace this is b(2Nd + 2Nd·T_r), the books' fused figure."""
    w, trace, info = fused_run(**kw)
    b = dtype_bytes(w.dtype)
    d = w.n
    moved = 0
    seen_rows = set()
    for blk in info.fused_blocks:
        rows, cols = blk.row1 - blk.row0, blk.col1 - blk.col0
        moved += 2 * cols * d  # K_j and V_j
        if (blk.op_index, blk.row0) not in seen_rows:
            seen_rows.add((blk.op_index, blk.row0))
            moved += 2 * rows * d  # Q_i in, O_i out
    books = attention_info(DEFAULT_PROFILE, w)
    assert b * moved == books.fused_bytes
    t = w.tile_size if 0 < w.tile_size < w.n else w.n
    assert books.fused_bytes == w.steps * attention_bytes(w.n, w.n, d, b, t)[1]


def test_the_blocks_compute_states_line_up_with_the_trace():
    _, trace, info = fused_run(N=4, prefill=True, tileSize=2)
    for blk in info.fused_blocks:
        s = trace[blk.state_index]
        assert s.phase == "compute" and s.op_index == blk.op_index
        assert s.k == blk.col1


def test_fused_and_unfused_runs_agree_on_the_numbers():
    for kw in (dict(N=4, steps=2, prefill=True, tileSize=2), dict(N=4, steps=2, tileSize=3)):
        w = Workload(kind="llm_decode", **kw)
        _, plain = simulate_llm(DEFAULT_PROFILE, w)
        _, fused = simulate_llm(DEFAULT_PROFILE, w.model_copy(update={"attention": "fused"}))
        assert fused.softmax_row == pytest.approx(plain.softmax_row, rel=1e-12)
        o_plain = next(op for op in reversed(plain.ops) if op.name == "O = A·Wo")
        o_fused = next(op for op in reversed(fused.ops) if op.name == "O = A·Wo")
        assert o_fused.a == o_plain.a  # A, display-rounded


def test_small_tiles_make_the_toy_move_more_bytes_fused():
    # the toy's on-chip block is the tile size: at T = 1 every query row
    # re-reads K and V, the 48 KB lesson in miniature
    w = Workload(kind="llm_decode", N=8, prefill=True, tileSize=1, attention="fused")
    small = attention_info(DEFAULT_PROFILE, w)
    assert small.fused_bytes > small.unfused_bytes
    big = attention_info(DEFAULT_PROFILE, w.model_copy(update={"tile_size": 0}))
    assert big.fused_bytes < big.unfused_bytes


def test_tensor_mode_lights_whole_sms_in_the_fused_op():
    w, trace, _ = fused_run(H100_SXM, N=8, prefill=True, tileSize=4, dtype="fp16",
                            execution="tensor")
    cps = H100_SXM.cores_per_sm.rows * H100_SXM.cores_per_sm.cols
    fused_compute = [s for s in trace if s.op_name == "attention (fused)" and s.phase == "compute"]
    assert fused_compute and all(s.mma and s.active_cores == cps for s in fused_compute)


def test_the_unfused_default_is_untouched_by_the_books_flag():
    w = Workload(kind="llm_decode", N=4, tileSize=2)
    a, _ = simulate_llm(DEFAULT_PROFILE, w)
    b, _ = simulate_llm(DEFAULT_PROFILE, w.model_copy(update={"attention_books": True}))
    assert a == b


# --- profiles and sources -------------------------------------------------------

def test_every_smem_figure_cites_a_source_listed_in_sources_json():
    listed = {e["url"] for e in json.loads((GPU_DIR / "sources.json").read_text())}
    for name, p in PROFILES.items():
        if p.smem_bytes_per_sm is None:
            assert name not in SMEM_SOURCES
            continue
        assert SMEM_SOURCES.get(name), f"{name} has no smem source"
        for url in SMEM_SOURCES[name]:
            assert url in listed, url
    assert PROFILES["Generic-128"].smem_bytes_per_sm is None


def test_profile_json_key_matches_the_frontend():
    assert "smemBytesPerSm" in H100_SXM.model_dump(by_alias=True)
    assert "smemBytesPerSm" in (GPU_DIR / "frontend/src/types.ts").read_text()


def test_attention_module_is_pure():
    tree = ast.parse((GPU_DIR / "backend/app/attention.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name in {"math"} for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.module in {"__future__"}


# --- API ------------------------------------------------------------------------

def post(workload: dict, profile=DEFAULT_PROFILE):
    return TestClient(app).post("/api/simulate", json={
        "profile": profile.model_dump(by_alias=True, mode="json"),
        "workload": workload,
    })


def test_api_fused_run_carries_books_and_blocks():
    res = post({"kind": "llm_decode", "N": 4, "prefill": True, "tileSize": 2,
                "attention": "fused"}, H100_SXM)
    assert res.status_code == 200
    body = res.json()
    att = body["summary"]["attention"]
    assert att["mode"] == "fused" and att["smemSourced"] is True
    assert att["smemBytesPerSm"] == 228 * KB
    assert body["llm"]["fusedBlocks"]
    assert body["macTotal"] == body["trace"][-1]["macDone"]


def test_api_unfused_leaves_the_new_keys_off_unless_asked():
    body = post({"kind": "llm_decode", "N": 4}).json()
    assert "attention" not in body["summary"]
    assert "fusedBlocks" not in body["llm"]
    asked = post({"kind": "llm_decode", "N": 4, "attentionBooks": True}).json()
    assert asked["summary"]["attention"]["mode"] == "unfused"
    assert asked["summary"]["attention"]["smemSourced"] is False
    assert asked["trace"] == body["trace"]


def test_api_matmul_ignores_attention():
    body = post({"kind": "matmul", "N": 4, "attention": "fused"}).json()
    assert "attention" not in body["summary"]
