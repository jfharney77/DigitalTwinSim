"""One idea: a switch has two limits, and small packets meet the one that isn't on the box."""

from app.engine import ACT_PHASE, AVERAGE, PIPE_CELLS, PIPES, RATE, SN, WHAT_IF, Z, carried, limit, looked_at, on_the_cable, pipes, simulate, smallest_full, wanted
from app.facts import CABLES_GBPS, SMALLEST


def _act():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_the_cables_are_the_total_on_every_step():
    assert CABLES_GBPS == 25_600 and all(sum(rows) == 25_600 for rows in _act().values())


def test_the_steps_have_the_numbers_of_the_spec():
    act = _act()
    assert act["Large packets: no difference"] == act["Short messages on the SN5400"] == [25_600, 0]
    assert act["The same messages on the Z9664F-ON"] == [12_077, 13_523]
    assert act["The smallest packets on the SN5400"] == [22_378, 3_222]
    assert act["The smallest packets on the Z9664F-ON"] == [6_854, 18_746]


def test_the_load_is_the_smaller_of_the_two_limits():
    for switch in RATE:
        for size in range(SMALLEST, 9_001, 7):
            by_packets = RATE[switch] * on_the_cable(size)
            assert carried(size, switch) == round(min(CABLES_GBPS, by_packets))
            assert limit(size, switch) == ("packets" if by_packets < CABLES_GBPS else "cables")
            assert looked_at(size, switch) <= RATE[switch]


def test_the_switches_part_below_294_bytes_and_not_above():
    assert round(smallest_full(SN)) == 76 and round(smallest_full(Z)) == 294
    assert all(carried(n, SN) == carried(n, Z) for n in range(294, 9_001))
    assert all(carried(n, SN) > carried(n, Z) for n in range(SMALLEST, 293))


def test_both_makers_count_a_packet_once():
    # NVIDIA's SN2700: 32 ports of 100 Gb/s, line rate at all sizes, 4.76 billion a second.
    assert round(3_200 / on_the_cable(SMALLEST), 2) == 4.76
    # Arista's rating for the same ports and buffer as the Z9664F-ON holds from 295 bytes.
    assert abs(smallest_full(Z) - 295) < 2


def test_an_ordinary_mixture_fills_both():
    assert round(AVERAGE) == 362 and carried(AVERAGE, SN) == carried(AVERAGE, Z) == CABLES_GBPS


def test_every_pipe_is_drawn_alike():
    assert sum(n for _, n in pipes(128, Z)) == PIPES * PIPE_CELLS and pipes(128, Z)[0] == ("good", 15)


def test_backups_need_a_fraction_of_a_billion():
    assert round(wanted(9_000), 1) == 0.4


def test_at_a_quarter_load_even_the_smallest_packets_get_through():
    said = {c.key: c.headline for c in WHAT_IF.cells}
    assert said["0-1-0"].startswith("Everything") and said["0-1-3"].startswith("The Z9664F-ON runs out")
