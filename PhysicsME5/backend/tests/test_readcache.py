"""DCI-094: the SSD read cache — Che's approximation, the warm-up after a
failover, the engine's ledger with a cache term, and Dell's rules.

The tables are pinned at this module's own values. The spec's tables were
computed with a different script and sit 0.3 to 1.5 points lower; the
rank-by-rank sum agrees with this module to about 2e-6 (see
``test_buckets_match_the_rank_by_rank_sum``), so the module's numbers stand.
"""

from __future__ import annotations

import bisect
import math
import random
from collections import OrderedDict

import pytest

from app.constants import value as C
from app.engine import simulate
from app.models import ArrayConfig, Scenario, SimEvent, Workload
from app.presets import CACHED_R6, GUIDED_SCENARIOS
from app.readcache import (
    MIB,
    characteristic_time,
    che_hit_ratio,
    fill_seconds,
    occupancy,
    pages_in,
    warm_cache_pages,
    zipf_buckets,
)
from app.validation import validate

PAGE = 4 * MIB
HOT = pages_in(20, 4)          # 20 TB of 4 MiB pages: 4,768,371
BUDGET = 200e6                 # the illustrative promotion budget, bytes/s


# --- Che's approximation ------------------------------------------------------

def _lru_hit_ratio(n: int, alpha: float, cache: int, seed: int) -> float:
    """A seeded LRU simulation of the same Zipf stream (tests only)."""
    rng = random.Random(seed)
    weights = [i ** -alpha for i in range(1, n + 1)]
    cum = []
    total = 0.0
    for w in weights:
        total += w
        cum.append(total)
    lru: OrderedDict[int, None] = OrderedDict()
    hits = 0
    warm, measured = 100_000, 300_000
    for k in range(warm + measured):
        page = bisect.bisect_left(cum, rng.random() * total)
        if page in lru:
            lru.move_to_end(page)
            if k >= warm:
                hits += 1
        else:
            lru[page] = None
            if len(lru) > cache:
                lru.popitem(last=False)
    return hits / measured


@pytest.mark.parametrize("alpha", [0.8, 1.0, 1.2])
def test_che_matches_a_seeded_lru_simulation_within_two_points(alpha):
    n = 10_000
    buckets = zipf_buckets(n, alpha)
    for cache in (100, 1_000, 3_000):
        che, _ = che_hit_ratio(buckets, cache)
        sim = _lru_hit_ratio(n, alpha, cache, seed=cache)
        assert abs(che - sim) <= 0.02, (alpha, cache, che, sim)


def test_buckets_match_the_rank_by_rank_sum():
    n, alpha, cache = 200_000, 1.0, 4_000
    p = [i ** -alpha for i in range(1, n + 1)]
    total = sum(p)
    p = [x / total for x in p]
    t = characteristic_time(zipf_buckets(n, alpha), cache)
    exact = sum(q * -math.expm1(-q * t) for q in p)
    assert abs(che_hit_ratio(zipf_buckets(n, alpha), cache)[0] - exact) < 1e-4


def test_the_characteristic_time_solves_the_occupancy_equation():
    for alpha in (0.0, 0.8, 1.0, 1.2):
        buckets = zipf_buckets(HOT, alpha)
        for tb in (0.4, 1.6, 4.0):
            c = pages_in(tb, 4)
            t = characteristic_time(buckets, c)
            assert abs(occupancy(buckets, t) - c) <= 1e-9 * c, (alpha, tb)


def test_uniform_reads_hit_in_proportion_to_the_cache():
    n = 50_000
    for c in (500, 5_000, 25_000):
        h, _ = che_hit_ratio(zipf_buckets(n, 0.0), c)
        assert h == pytest.approx(c / n, rel=1e-9)


def test_the_hit_ratio_rises_with_cache_size_and_with_skew():
    for alpha in (0.6, 0.8, 1.0, 1.2):
        b = zipf_buckets(HOT, alpha)
        hs = [che_hit_ratio(b, pages_in(tb, 4))[0] for tb in (0.2, 0.4, 1.6, 4.0)]
        assert hs == sorted(hs) and len(set(hs)) == len(hs), alpha
    for tb in (0.4, 1.6, 4.0):
        c = pages_in(tb, 4)
        hs = [che_hit_ratio(zipf_buckets(HOT, a), c)[0] for a in (0.6, 0.8, 1.0, 1.2)]
        assert hs == sorted(hs), tb


def test_empty_and_whole_volume_caches():
    b = zipf_buckets(1_000, 1.0)
    assert che_hit_ratio(b, 0)[0] == 0.0
    assert che_hit_ratio(b, 1_000)[0] == 1.0


# --- The two tables, at the illustrative constants ------------------------------

# (cache TB, alpha) -> (hit ratio, read latency ms at light load, no queueing).
HIT_TABLE = {
    (0.4, 0.8): (0.302, 4.46), (1.6, 0.8): (0.462, 3.54), (4.0, 0.8): (0.613, 2.68),
    (0.4, 1.0): (0.677, 2.31), (1.6, 1.0): (0.783, 1.70), (4.0, 1.0): (0.858, 1.27),
    (0.4, 1.2): (0.929, 0.86), (1.6, 1.2): (0.960, 0.68), (4.0, 1.2): (0.976, 0.59),
}


@pytest.mark.parametrize("tb,alpha", sorted(HIT_TABLE))
def test_the_hit_ratio_table(tb, alpha):
    h, _ = che_hit_ratio(zipf_buckets(HOT, alpha), pages_in(tb, 4))
    want_h, want_ms = HIT_TABLE[(tb, alpha)]
    assert round(h, 3) == want_h
    latency = C("ctrl_overhead_ms") + h * C("ssd_latency_ms") + (1 - h) * C("hdd_latency_ms")
    assert round(latency, 2) == want_ms


# cache TB -> (hours to fill, hit at 15 min, 1 h, 3 h, full), alpha = 1.0.
WARM_TABLE = {
    0.4: (0.6, 0.618, 0.677, 0.677, 0.677),
    1.6: (2.2, 0.618, 0.721, 0.783, 0.783),
    4.0: (5.6, 0.618, 0.721, 0.807, 0.858),
}


@pytest.mark.parametrize("tb", sorted(WARM_TABLE))
def test_the_warm_up_table(tb):
    b = zipf_buckets(HOT, 1.0)
    cap = pages_in(tb, 4)
    fill_h, *hits = WARM_TABLE[tb]
    assert round(fill_seconds(cap, BUDGET, PAGE) / 3600, 1) == fill_h
    got = [
        round(che_hit_ratio(b, warm_cache_pages(s, BUDGET, PAGE, cap))[0], 3)
        for s in (900, 3600, 10800)
    ] + [round(che_hit_ratio(b, cap)[0], 3)]
    assert got == hits


def test_the_constants_are_the_ones_the_tables_use():
    assert C("cache_page_mib") == 4 and C("cache_promote_mbps") == 200


# --- The engine -----------------------------------------------------------------

def test_no_cache_leaves_every_cache_field_at_zero():
    trace, _, summary = simulate(Scenario())
    assert summary.read_cache is None
    for s in trace:
        assert (s.cache_hit_ratio, s.cache_warm_pct, s.cache_promote_mbps,
                s.cache_read_kiops, s.read_latency_ms) == (0.0, 0.0, 0.0, 0.0, None)


def _cache_failover():
    return next(g for g in GUIDED_SCENARIOS if g.id == "cache-failover").scenario


def test_a_failover_empties_the_cache_and_it_refills_along_the_bound():
    sc = _cache_failover()
    trace, log, summary = simulate(sc)
    full = summary.read_cache.hit_ratio
    before = [s for s in trace if s.t < 60]
    assert all(s.cache_hit_ratio == full and s.cache_warm_pct == 100 for s in before)
    at = next(s for s in trace if s.t == 60)
    assert at.cache_hit_ratio == 0 and at.cache_warm_pct == 0
    assert at.cache_promote_mbps == C("cache_promote_mbps")
    b = zipf_buckets(pages_in(sc.config.hot_volume_tb, 4), sc.config.read_skew_alpha)
    cap = pages_in(sc.config.read_cache_tb, 4)
    for s in trace:
        if s.t <= 60:
            continue
        pages = warm_cache_pages((s.t - 60) * 60.0, BUDGET, PAGE, cap)
        assert s.cache_hit_ratio == round(che_hit_ratio(b, int(pages))[0], 4), s.t
    # At least 2.2 hours to refill 1.6 TB; full again before the run ends.
    warm_again = next(s.t for s in trace if s.t > 60 and s.cache_warm_pct == 100)
    assert warm_again - 60 >= 2.2 * 60
    assert trace[-1].cache_hit_ratio == full
    # The latency strip: the slow recovery is longer than the failover.
    worst = max(s.read_latency_ms for s in trace)
    assert worst == at.read_latency_ms and worst > 30
    assert any("Read cache emptied" in e.message for e in log)


def test_the_iops_ledger_has_a_cache_term():
    trace, _, _ = simulate(_cache_failover())
    for s in trace:
        assert s.cache_read_kiops == pytest.approx(s.served_read_kiops * s.cache_hit_ratio, abs=0.002)
        assert s.backend_disk_kiops == pytest.approx(
            (s.served_read_kiops - s.cache_read_kiops) * s.read_cost
            + s.served_write_kiops * s.write_penalty, abs=0.004)


def test_the_cache_lowers_read_latency_and_disk_load():
    wl = Workload(offered_kiops=2.0, read_pct=90, block_kb=8)
    plain = simulate(Scenario(config=CACHED_R6.model_copy(update={"read_cache_tb": 0.0}),
                              workload=wl, duration_min=60))[0][-1]
    cached = simulate(Scenario(config=CACHED_R6, workload=wl, duration_min=60))[0][-1]
    assert cached.latency_ms < plain.latency_ms / 3
    assert cached.backend_disk_kiops < plain.backend_disk_kiops
    assert cached.read_latency_ms < 3.0


def test_the_cache_ssds_take_enclosure_slots():
    st = simulate(Scenario(config=CACHED_R6, duration_min=10))[0][0]
    assert st.region_states["drive-22"] == st.region_states["drive-23"] == "read-cache"


def test_the_summary_curve_ends_at_dells_cap():
    _, _, summary = simulate(_cache_failover())
    rc = summary.read_cache
    assert rc.curve[-1].cache_tb == 4.0
    hs = [p.hit_ratio for p in rc.curve]
    assert hs == sorted(hs)
    assert rc.fill_hours == pytest.approx(2.22, abs=0.01)


# --- Dell's rules ----------------------------------------------------------------

def _rules(**update) -> dict[str, str]:
    cfg = CACHED_R6.model_copy(update=update)
    return {v.rule_id: v.message for v in validate(Scenario(config=cfg)) if v.level == "error"}


def test_a_cache_over_4_tb_is_rejected_in_dells_words():
    assert "maximum usable capacity of 4TB" in _rules(read_cache_tb=4.5)["read-cache-size"]


def test_a_second_read_cache_group_is_rejected_in_dells_words():
    msg = _rules(read_cache_groups=2)["read-cache-groups"]
    assert "Only a single read-cache disk group may exist within a pool" in msg


def test_a_read_cache_on_an_ssd_pool_is_rejected_in_dells_words():
    msg = _rules(drive_type="ssd", drive_tb=8)["read-cache-flash"]
    assert "If a virtual pool contains a flash tier, then read-cache is not allowed" in msg
    # And the engine leaves the cache out.
    sc = Scenario(config=CACHED_R6.model_copy(update={"drive_type": "ssd"}), duration_min=10)
    assert simulate(sc)[2].read_cache is None


def test_the_cache_needs_free_slots():
    assert "read-cache-slots" in _rules(drive_count=23)
    assert "read-cache-slots" not in _rules(drive_count=23, read_cache_ssds=1)


def test_the_preset_passes_every_rule():
    assert _rules() == {}


def test_the_read_cache_module_is_pure():
    import app.readcache as readcache_module
    from twinkit.testing import assert_engine_is_pure

    assert_engine_is_pure(readcache_module)
