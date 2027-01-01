"""sFlow's one idea: a few samples say who fills the line, and never who knocked."""

from app.engine import ACT_PHASE, answer_cells, error, known, packets_a_second, seen, simulate, stream
from app.facts import RATE, STRANGER


def _rows():
    return [[r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE]


def test_all_the_traffic_is_the_total_on_every_step():
    assert all(s.ledger.total == 100 for s in simulate() if s.phase == ACT_PHASE)
    assert _rows() == [[0, 0, 100], [61.0, 21.0, 18.0], [67.2, 27.2, 5.6], [69.1, 29.1, 1.8], [69.1, 29.1, 1.8]]


def test_four_times_the_samples_halve_what_cannot_be_said():
    for n in (100, 400, 1_600, 6_400):
        assert abs(known(4 * n)[2] - known(n)[2] / 2) <= 0.2


def test_a_thousand_samples_take_half_a_minute():
    assert packets_a_second() == 1_250_000
    assert round(1_000 * RATE / packets_a_second()) == 26 and error(1_000) == 2.8


def test_a_visitor_is_found_by_their_own_packets_only():
    chances = [seen(n) for n in (1, 20, 200, 20_000)]
    assert chances == sorted(chances) and round(100 * seen(STRANGER), 2) == 0.06
    assert 1_600 < 1 / seen(STRANGER) < 1_680 and 190 < 1 / seen(STRANGER, 4_096) < 215


def test_the_strangers_step_changes_nothing_in_the_answer():
    rows, looks = _rows(), [next(k for k in s.looks if k.region_id == "answer") for s in simulate() if s.phase == ACT_PHASE]
    assert rows[-1] == rows[-2] and looks[-1] == looks[-2]


def test_the_dark_squares_get_fewer_with_every_step():
    dark = [dict(answer_cells(n))["off"] for n in (100, 1_000, 10_000)]
    assert dark == sorted(dark, reverse=True) and sum(n for _, n in answer_cells(1_000)) == 100


def test_the_drawn_packets_are_seven_in_ten_backup():
    tones = [t for t, _ in stream(looking=True)]
    assert abs(tones.count("on") / len(tones) - 0.7) < 0.01 and tones.count("good") == 1


def test_every_packet_goes_on():
    for s in simulate():
        if s.phase == ACT_PHASE:
            assert any(n.source == "stream" and n.target == "receivers" for n in s.lines)
