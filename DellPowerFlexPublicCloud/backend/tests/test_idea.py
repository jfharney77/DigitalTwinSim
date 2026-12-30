"""PowerFlex in three zones: two copies, never in one zone, and an empty third to make them again."""

from app.engine import (ACT_PHASE, RENTED_TB, WHAT_IF, ZONE_TB, lose, on_lost, on_server, place, rebuild, rebuild_minutes, simulate)
from app.facts import DATA_TB, REBUILD_MB_S, SERVER_TB, SERVERS_PER_ZONE, ZONES


def _rows():
    return {s.label: [r.value for r in s.ledger.rows] for s in simulate() if s.phase == ACT_PHASE}


def test_what_is_rented_is_the_total_on_every_step():
    assert all(sum(r) == RENTED_TB == 180 for r in _rows().values())
    assert list(_rows().values()) == [[0, 60, 120, 0], [120, 60, 0, 0], [80, 40, 0, 60], [120, 0, 0, 60], [120, 60, 0, 0]]


def test_no_block_has_both_copies_in_one_zone():
    assert all(a[0] != b[0] for a, b in place(DATA_TB))


def test_whichever_zone_is_lost_every_block_can_be_read_and_gets_its_second_copy_back():
    for zone in range(ZONES):
        left = lose(place(DATA_TB), zone)
        assert min(map(len, left)) == 1
        made = rebuild(left, zone)
        for pair, new in zip(left, made):
            zones = [p[0] for p in pair] + ([new[0]] if new else [])
            assert len(zones) == len(set(zones)) == 2 and zone not in zones


def test_copies_are_spread_evenly_and_no_server_is_overfull():
    pairs = place(DATA_TB)
    spots = [(z, s) for z in range(ZONES) for s in range(SERVERS_PER_ZONE)]
    assert {on_server([p for pair in pairs for p in pair], spot) for spot in spots} == {20}
    left = lose(pairs, 0)
    now = [p for pair in left for p in pair] + [p for p in rebuild(left, 0) if p]
    assert {on_server(now, spot) for spot in spots if spot[0] != 0} == {SERVER_TB}


def test_the_two_hours_are_terabytes_over_the_measured_rate():
    assert on_lost(DATA_TB) == 40
    assert rebuild_minutes(40) == round(40e6 / REBUILD_MB_S / 60) == 123


def test_60_tb_is_the_most_that_survives_a_zone_with_six_servers():
    knob = WHAT_IF.knobs[0].options
    tones = {knob[int(c.key.split("-")[0])]: c.tone for c in WHAT_IF.cells if c.key.endswith("-0-1")}
    assert [t for t in knob if tones[t] == "good"] == ["30 TB", "45 TB", "60 TB"]


def test_the_test_system_saves_what_the_page_says():
    # one zone: two copies and one server's worth kept free
    data = (RENTED_TB - SERVER_TB) / 2
    assert data == 75 and RENTED_TB / data == 2.4 and ZONE_TB == 60
