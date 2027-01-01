"""The one idea: a place that is set too low drops what is large, and every small test says all is well."""

from app.engine import ACT_PHASE, SMALL_PING, journey, packets, passes, ping_size, simulate
from app.facts import FILE_MB, LARGE, NEW_DEFAULT, OLD_DEFAULT, SMALL


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_the_file_is_the_total_on_every_step():
    assert all(s.ledger.total == FILE_MB for s in _act().values())


def test_the_small_ping_comes_back_on_every_step():
    for s in _act().values():
        assert next(k.text for k in s.looks if k.region_id == "small-ping") == "comes back"
    assert passes(SMALL_PING, OLD_DEFAULT, NEW_DEFAULT)


def test_the_figures_of_the_story():
    assert _rows("Both bridges are high enough") == [1000, 0, 0]
    assert _rows("One switch is replaced, and nobody sets it") == [500, 0, 500]
    assert _rows("The ping works, and the file does not") == _rows("A ping as large as the file's packets") == [0, 0, 1000]
    assert _rows("The server makes itself small") == [0, 1000, 0]


def test_a_way_is_as_high_as_its_lowest_place():
    for place in range(4):
        limits = [NEW_DEFAULT] * 4
        limits[place] = OLD_DEFAULT
        assert not passes(LARGE, *limits) and passes(SMALL, *limits)


def test_no_packet_is_ever_cut():
    # What is too large is gone as a whole. Nothing of it arrives in small packets.
    assert journey(LARGE, (OLD_DEFAULT, OLD_DEFAULT)) == (0, 0, FILE_MB)


def test_the_large_ping_is_exactly_as_large_as_a_packet_of_the_file():
    assert ping_size(LARGE) == 8972


def test_small_packets_take_six_times_as_many():
    assert (packets(LARGE), packets(SMALL)) == (111_608, 684_932)
    assert round(packets(SMALL) / packets(LARGE), 1) == 6.1
    # The newspaper's 20 TB.
    assert (round(packets(LARGE, 20_000_000) / 1e9, 1), round(packets(SMALL, 20_000_000) / 1e9, 1)) == (2.2, 13.7)
