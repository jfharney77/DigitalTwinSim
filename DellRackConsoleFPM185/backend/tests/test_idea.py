"""The FPM185's one idea: sixteen servers, one screen, one at a time."""

from itertools import product

from app.engine import ACT_PHASE, simulate, watch
from app.facts import FAR_PLACES, MINUTES_EACH, SERVERS, SILENT


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def _look(s, region):
    return next(k for k in s.looks if k.region_id == region)


def test_sixteen_servers_on_every_step():
    assert [[r.value for r in s.ledger.rows] for s in _act()] == [[0, 0, 16], [1, 0, 15], [1, 2, 13], [1, 2, 13], [1, 0, 15]]
    assert all(s.ledger.total == SERVERS == 16 for s in _act())


def test_never_more_than_one_at_the_rack_and_two_from_afar():
    for at_rack, people, network in product(range(4), range(8), (True, False)):
        rack, far, nobody = watch(SERVERS, at_rack, people, FAR_PLACES, network)
        assert rack <= 1 and far <= 2 and nobody >= 13 and rack + far + nobody == SERVERS


def test_without_a_network_only_the_drawer_is_left():
    for people in range(8):
        assert watch(SERVERS, 1, people, FAR_PLACES, False) == (1, 0, 15)
    before, after = _act()[-2:]
    assert _look(before, "screen").text == _look(after, "screen").text == f"server {SILENT}"


def test_the_yellow_square_is_server_seven_and_the_blue_ones_three_and_twelve():
    tones = [c.tone for c in _look(_act()[2], "servers").cells]
    assert [i + 1 for i, t in enumerate(tones) if t == "on"] == [7]
    assert [i + 1 for i, t in enumerate(tones) if t == "second"] == [3, 12]


def test_people_waiting():
    waits = [next(r.value for r in s.readouts if r.label == "people waiting") for s in _act()]
    assert waits == ["0", "0", "0", "1", "3"]


def test_a_round_of_all_servers_takes_eighty_minutes():
    assert SERVERS * MINUTES_EACH == 80
