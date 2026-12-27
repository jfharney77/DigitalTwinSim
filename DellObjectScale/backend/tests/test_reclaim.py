"""TI-130: deleting objects gives space back only chunk by chunk.

The closed forms in ``app/reclaim.py`` are checked against hand figures and
against a seeded simulation of 100,000 chunks."""

from __future__ import annotations

import random
from math import sqrt

import pytest
from fastapi.testclient import TestClient

from app.leveling import leveled
from app.main import app as api
from app.reclaim import (
    DEFAULT_THRESHOLD,
    FORMER_THRESHOLD,
    FRACTIONS,
    NOTE,
    OBJECTS_PER_CHUNK,
    PATTERNS,
    chunk_counts,
    dead_pmf,
    merge_at_dead,
    reclaim,
    reclaim_table,
)
from app.usecases import USE_CASES
from twinkit.testing import assert_engine_is_pure

TABLE = reclaim_table()
SIM_CHUNKS = 100_000
SEED = 130


def test_the_bucket_is_the_traces_own():
    assert OBJECTS_PER_CHUNK == 32
    assert TABLE.chunks == 3_750_000
    assert TABLE.raw_tb == 640


def test_the_thresholds_are_half_now_and_two_thirds_before():
    assert DEFAULT_THRESHOLD == TABLE.default_threshold == 0.5
    assert merge_at_dead(0.5) == 16
    assert merge_at_dead(FORMER_THRESHOLD) == 22


def test_nothing_deleted_frees_and_copies_nothing():
    for row in (r for r in TABLE.rows if r.fraction == 0):
        assert (row.raw_freed_tb, row.copied_tb, row.raw_held_tb) == (0, 0, 640)


def test_everything_deleted_frees_everything():
    for row in (r for r in TABLE.rows if r.fraction == 1):
        assert (row.raw_freed_tb, row.copied_tb, row.raw_held_tb) == (640, 0, 0)


def test_oldest_first_quarter_frees_160_tb_and_copies_nothing():
    for threshold in (DEFAULT_THRESHOLD, FORMER_THRESHOLD):
        row = reclaim(0.25, "oldest-first", threshold)
        assert row.empty_chunks == 937_500
        assert row.raw_freed_tb == 160 == row.deleted_raw_tb
        assert row.copied_tb == 0 and row.copy_hours == 0 and row.stuck_raw_tb == 0


def test_a_part_dead_boundary_chunk_is_counted_once():
    # 40 objects: one whole chunk and eight of the next, below either line.
    assert chunk_counts(40 / 320, "oldest-first", 320) == {32: 1.0, 8: 1.0, 0: 8.0}


def test_random_quarter_leaves_no_chunk_empty():
    now = reclaim(0.25, "random")
    before = reclaim(0.25, "random", FORMER_THRESHOLD)
    assert now.empty_chunks == 0 and now.empty_share == pytest.approx(0.25**32)
    assert now.empty_share == pytest.approx(5.4e-20, rel=0.01)
    assert now.eligible_share == pytest.approx(0.0020, rel=0.01)
    assert now.raw_freed_tb == 0.66 and now.deleted_raw_tb == 160
    assert before.eligible_share == pytest.approx(2.4e-7, rel=0.01)
    assert before.merged_chunks == 1 and before.raw_freed_tb == 0


def test_the_specs_two_thirds_shares():
    assert reclaim(0.5, "random", FORMER_THRESHOLD).eligible_share == pytest.approx(0.025, abs=5e-4)
    assert reclaim(0.75, "random", FORMER_THRESHOLD).eligible_share == pytest.approx(0.846, abs=5e-4)


def test_freed_plus_held_is_the_raw_space_in_every_row():
    assert len(TABLE.rows) == len(FRACTIONS) * len(PATTERNS) * 2
    for r in TABLE.rows:
        assert r.raw_freed_tb + r.raw_held_tb == pytest.approx(640, abs=1e-9)
        assert r.raw_freed_tb + r.stuck_raw_tb == pytest.approx(r.deleted_raw_tb, abs=1e-9)
        assert 0 <= r.raw_freed_tb <= r.deleted_raw_tb


def test_more_deletion_never_frees_less_and_a_higher_line_never_frees_more():
    for pattern in PATTERNS:
        low = [reclaim(p / 20, pattern).raw_freed_tb for p in range(21)]
        high = [reclaim(p / 20, pattern, FORMER_THRESHOLD).raw_freed_tb for p in range(21)]
        assert low == sorted(low) and high == sorted(high)
        assert all(h <= lo for h, lo in zip(high, low))


@pytest.mark.parametrize("p", [0.5, 0.75])
@pytest.mark.parametrize("threshold", [DEFAULT_THRESHOLD, FORMER_THRESHOLD])
def test_the_closed_form_matches_a_seeded_simulation(p, threshold):
    rng = random.Random(SEED)
    need = merge_at_dead(threshold)
    dead = [sum(rng.random() < p for _ in range(32)) for _ in range(SIM_CHUNKS)]
    row = reclaim(p, "random", threshold)
    share = row.eligible_share
    se = sqrt(share * (1 - share) / SIM_CHUNKS)
    assert abs(sum(d >= need for d in dead) / SIM_CHUNKS - share) <= 3 * se
    # Dead objects given back per chunk, against the binomial's own moments.
    pmf = dead_pmf(p)
    mean = sum(k * pmf[k] for k in range(need, 33))
    var = sum(k * k * pmf[k] for k in range(need, 33)) - mean**2
    got = sum(d for d in dead if d >= need) / SIM_CHUNKS
    assert abs(got - mean) <= 3 * sqrt(var / SIM_CHUNKS)


def test_bad_inputs_are_refused():
    for call in (lambda: reclaim(1.5, "random"), lambda: reclaim(0.5, "newest"),
                 lambda: merge_at_dead(0)):
        with pytest.raises(ValueError):
            call()


def test_the_endpoint_serves_the_table_and_says_what_it_assumes():
    body = TestClient(api).get("/api/reclaim").json()
    assert body == TABLE.model_dump(by_alias=True)
    for phrase in ("no versioning and no Object Lock", "illustrative", "two thirds before"):
        assert phrase in NOTE


def test_the_card_quotes_the_computed_figures():
    card = next(u for u in USE_CASES if u.id == "deleting-a-quarter")
    for level in (1, 3, 5):
        text = " ".join(leveled(card, level).narrative)
        for figure in ("0.66", "160", "320"):
            assert figure in text or (figure == "320" and "of 320" in text), (level, figure)


def test_reclaim_module_is_pure():
    import app.reclaim as module

    assert_engine_is_pure(module, also_ban=["random"])
