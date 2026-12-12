"""DCI-199: pin once or pin per message.

The pin time is the twin's choice inside NVIDIA's bound and the buffer mix is
illustrative; what is pinned here is the arithmetic on them.
"""

from __future__ import annotations

import random
from collections import OrderedDict

import pytest
from fastapi.testclient import TestClient

from app import regcache
from app.engine import REGISTER_MS, simulate, transfer_ms
from app.main import app
from app.models import CacheInputs
from twinkit.testing import assert_engine_is_pure


def lru_hit_rate(probs: list[float], capacity: int, requests: int = 200_000, seed: int = 196) -> float:
    """A seeded LRU cache, run for real, to check Che against."""
    rng = random.Random(seed)
    cache: OrderedDict[int, None] = OrderedDict()
    hits = 0
    for key in rng.choices(range(len(probs)), weights=probs, k=requests):
        if key in cache:
            hits += 1
            cache.move_to_end(key)
            continue
        cache[key] = None
        if len(cache) > capacity:
            cache.popitem(last=False)
    return hits / requests


@pytest.mark.parametrize("alpha,capacity", [(0.8, 32), (0.8, 64), (1.0, 16)])
def test_che_matches_a_simulated_lru(alpha, capacity):
    probs = regcache.zipf(192, alpha)
    assert abs(regcache.che_hit_rate(probs, capacity) - lru_hit_rate(probs, capacity)) < 0.01


def test_no_cache_and_a_full_cache():
    assert round(regcache.link_share(1, 0.0) * 100, 1) == 55.6
    assert round(800 * regcache.link_share(1, 0.0)) == 444
    assert regcache.per_message_ms(1, 0.0) == transfer_ms(1) + REGISTER_MS == 18
    probs = regcache.zipf(192, 0.8)
    assert regcache.che_hit_rate(probs, 192) == 1.0
    assert regcache.link_share(1, 1.0) == 1.0


def test_pipelining_hides_the_pin_only_while_it_is_shorter_than_the_transfer():
    assert regcache.hidden_from_gb() == 0.8
    assert regcache.link_share(1, 0.0, pipelined=True) == 1.0
    assert regcache.link_share(0.8, 0.0, pipelined=True) == pytest.approx(1.0)
    assert regcache.link_share(0.5, 0.0, pipelined=True) == 5 / 8


#: cache, h and ms and share at alpha 0.8, h and share at alpha 1.0.
TABLE = [
    (0, 0.0, 18.0, 55.6, 0.0, 55.6),
    (16, 0.267, 15.9, 63.0, 0.422, 68.4),
    (32, 0.418, 14.7, 68.2, 0.573, 74.5),
    (64, 0.609, 13.1, 76.2, 0.733, 82.4),
    (128, 0.845, 11.2, 89.0, 0.902, 92.7),
    (192, 1.0, 10.0, 100.0, 1.0, 100.0),
]


def test_the_six_row_table():
    assert regcache.capacities(192) == [row[0] for row in TABLE]
    for alpha, pick in ((0.8, lambda r: (r[1], r[3])), (1.0, lambda r: (r[4], r[5]))):
        rows = regcache.plan(CacheInputs(alpha=alpha)).table
        for want, got in zip(TABLE, rows):
            hit, share = pick(want)
            assert got.hit_rate == hit, (alpha, want[0])
            assert round(got.link_share * 100, 1) == share, (alpha, want[0])
    for want, got in zip(TABLE, regcache.plan().table):
        assert round(got.per_message_ms, 1) == want[2]


def test_the_break_even_message():
    assert regcache.break_even_gb() == 1.2


def test_the_panel_names_what_it_is_showing():
    named = {
        ("pin-per-message"): CacheInputs(cache=0),
        ("cache"): CacheInputs(),
        ("pipelining"): CacheInputs(cache=0, pipelined=True),
        ("cache-and-pipelining"): CacheInputs(pipelined=True),
        ("register-once"): CacheInputs(cache=192),
    }
    for want, inputs in named.items():
        got = regcache.plan(inputs)
        assert got.strategy == want and got.strategy_label
    assert regcache.plan(CacheInputs(cache=1000)).hit_rate == 1.0


def test_the_labels_say_what_is_the_twins():
    basis = regcache.plan().basis
    assert "twin's choice inside NVIDIA's bound" in basis
    assert "illustrative" in basis


def test_purity_and_the_requests():
    assert_engine_is_pure(regcache, also_ban=("random",))
    client = TestClient(app)
    got = client.get("/api/regcache").json()
    assert got == client.post("/api/regcache", json={}).json()
    assert (got["strategy"], got["hitRate"], got["linkGbps"]) == ("cache", 0.609, 609)
    small = client.get("/api/regcache?msg_gb=0.5&cache=0&pipelined=true").json()
    assert small["linkShare"] == 0.625
    assert client.get("/api/regcache?msg_gb=9").status_code == 422


def test_the_default_trace_is_untouched():
    assert simulate()[-1].phase == "teardown"
