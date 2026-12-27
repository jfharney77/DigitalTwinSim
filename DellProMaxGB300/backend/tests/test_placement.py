"""DCI-154: fill the HBM by bytes read per token. The greedy fill is checked
against brute force, the engine's own split comes back at zero context, and
the spec's table is pinned."""

from __future__ import annotations

import itertools
import random

import pytest
from fastapi.testclient import TestClient

from app.engine import DECODE_TPS, HBM_GB_PER_TOKEN, LPDDR_GB_PER_TOKEN, simulate
from app.main import app
from app.placement import (
    CONTEXTS,
    ZIPF_S,
    Item,
    decode_tps,
    marginal_expert_density,
    place,
    placement_response,
    run_case,
)
from twinkit.testing import assert_engine_is_pure


def _brute_best_hbm_read(items: list[Item], room: float) -> float:
    """Every vertex of the fractional knapsack: a set of whole items plus at
    most one partial item filling what is left."""
    best = 0.0
    n = len(items)
    for k in range(n + 1):
        for whole in itertools.combinations(range(n), k):
            used = sum(items[i].gb for i in whole)
            if used > room + 1e-12:
                continue
            read = sum(items[i].read_gb_per_token for i in whole)
            best = max(best, read)
            for j in set(range(n)) - set(whole):
                frac = min(1.0, (room - used) / items[j].gb)
                best = max(best, read + frac * items[j].read_gb_per_token)
    return best


def test_greedy_equals_brute_force_on_random_instances():
    rng = random.Random(154)
    for _ in range(200):
        n = rng.randint(1, 7)
        items = [
            Item(f"i{i}", "expert", rng.uniform(0.5, 10), rng.uniform(0, 5))
            for i in range(n)
        ]
        room = rng.uniform(0, sum(it.gb for it in items) * 1.2)
        p = place(items, hbm_gb=room, reserve_gb=0)
        assert p.read("hbm") == pytest.approx(_brute_best_hbm_read(items, room), abs=1e-9)
        # Nothing lost or invented.
        assert p.stored("hbm") + p.stored("lpddr") == pytest.approx(sum(it.gb for it in items))
        assert p.stored("hbm") <= room + 1e-9


def test_zero_context_is_the_engines_split():
    c = run_case(0)
    assert c.placement.read("hbm") == pytest.approx(HBM_GB_PER_TOKEN)
    assert c.placement.read("lpddr") == pytest.approx(LPDDR_GB_PER_TOKEN)
    assert c.placement.stored("hbm") == pytest.approx(220)
    assert int(c.tokens_per_second) == DECODE_TPS == 64
    assert ZIPF_S == pytest.approx(0.312, abs=0.001)


# context: (tokens/s KV in HBM, tokens/s KV in LPDDR5X), from the spec's table
TABLE = {
    0: (64.8, 64.8),
    8_000: (63.8, 53.2),
    32_000: (61.1, 34.6),
    128_000: (52.3, 14.4),
    320_000: (40.5, 6.7),
}


@pytest.mark.parametrize("ctx", sorted(TABLE))
def test_the_table(ctx):
    hbm, lpddr = TABLE[ctx]
    assert run_case(ctx, True).tokens_per_second == pytest.approx(hbm, abs=0.051)
    assert run_case(ctx, False).tokens_per_second == pytest.approx(lpddr, abs=0.051)


def test_no_space_kept_free():
    assert run_case(0, reserve_gb=0).tokens_per_second == pytest.approx(72.5, abs=0.051)
    assert run_case(128_000, True, reserve_gb=0).tokens_per_second == pytest.approx(57.3, abs=0.051)
    assert run_case(128_000, False, reserve_gb=0).tokens_per_second == pytest.approx(14.8, abs=0.051)


def test_rate_falls_with_context_and_kv_in_hbm_is_never_slower():
    for s in (ZIPF_S, 0.0):
        prev_h = prev_l = float("inf")
        for ctx in sorted(set(CONTEXTS) | {64_000, 500_000}):
            h = run_case(ctx, True, s=s).tokens_per_second
            lo = run_case(ctx, False, s=s).tokens_per_second
            assert h <= prev_h + 1e-9 and lo <= prev_l + 1e-9
            assert h >= lo - 1e-9
            prev_h, prev_l = h, lo


def test_the_kv_cache_outranks_every_expert():
    d = marginal_expert_density()
    assert d == pytest.approx(0.0133, abs=0.0005)
    assert 1 / d == pytest.approx(75, abs=2)
    # At 128k the KV cache is wholly in HBM and the evicted bytes are experts.
    p = run_case(128_000).placement
    assert p.stored("hbm", "kv") == pytest.approx(12.8)
    assert p.stored("hbm", "expert") == pytest.approx(199.2)


def test_decode_tps_matches_the_engine():
    assert int(decode_tps(HBM_GB_PER_TOKEN, LPDDR_GB_PER_TOKEN)) == DECODE_TPS


def test_response_and_route():
    r = placement_response()
    assert len(r.cases) == 2 * len(CONTEXTS)
    for c in r.cases + r.variants:
        assert c.hbm_dense_gb + c.experts_in_hbm_gb + c.hbm_kv_gb + c.hbm_free_gb == pytest.approx(252, abs=0.05)
        assert c.experts_in_hbm_gb + c.lpddr_experts_gb == pytest.approx(472, abs=0.05)
        assert c.hbm_kv_gb + c.lpddr_kv_gb == pytest.approx(c.kv_cache_gb, abs=0.02)
    client = TestClient(app)
    for level in (1, 3, 5):
        body = client.get(f"/api/placement?level={level}").json()
        assert "estimate" in body["summary"].lower()
        assert body["estimates"]


def test_default_trace_unchanged():
    assert [s.tokens_per_second for s in simulate()][-1] == 64


def test_placement_module_is_pure():
    import app.placement as m

    assert_engine_is_pure(m)
