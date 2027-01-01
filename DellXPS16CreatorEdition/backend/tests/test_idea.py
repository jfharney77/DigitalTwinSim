"""The XPS 16 Creator Edition's one idea: one memory for everybody, whose size is chosen once."""

from app.engine import ACT_PHASE, place, pool, simulate, widest_share, words_a_second
from app.facts import CARD_GB, CARD_GBPS, DELIVERED_SHARE, MODEL_GB, POOL_GBPS, PRICE_32, PRICE_128, SIZES, WINDOWS_GB


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return tuple(r.value for r in _act()[label].ledger.rows)


def test_the_work_is_77_gb_on_every_step():
    assert all(s.ledger.total == MODEL_GB + WINDOWS_GB == 77 for s in _act().values())


def test_the_figures_of_the_story():
    assert [tuple(r.value for r in s.ledger.rows) for s in _act().values()] == [
        (12, 18, 14, 33), (12, 6, 14, 45), (32, 18, 14, 13), (63, 0, 14, 0), (16, 2, 14, 45)]


def test_nothing_is_put_where_there_is_no_memory():
    for size in SIZES:
        for share in range(size + 1):
            for model in (0, 8, 63, 200):
                p = place(model, WINDOWS_GB, *pool(size, share))
                assert min(p) >= 0 and p.graphics <= share and p.outside + p.windows <= size - share and sum(p) == model + WINDOWS_GB


def test_no_split_makes_room_that_is_not_there():
    for size in (32, 64):
        short = {place(MODEL_GB, WINDOWS_GB, *pool(size, s)).nowhere for s in range(DELIVERED_SHARE[size], widest_share(size) + 1)}
        assert short == {MODEL_GB + WINDOWS_GB - size}


def test_the_small_one_has_less_room_than_two_memories():
    assert _rows("This one with 32 GB")[3] > _rows("The ordinary laptop")[3]


def test_a_model_that_fits_the_card_is_quicker_there():
    assert all(words_a_second(m, CARD_GBPS) > words_a_second(m, POOL_GBPS) for m in range(1, CARD_GB + 1))
    assert (words_a_second(8, CARD_GBPS), words_a_second(8, POOL_GBPS)) == (84, 37)


def test_the_large_memory_costs_3200_dollars_more():
    assert round(PRICE_128 - PRICE_32) == 3200
