"""Port security's one idea: a socket knows a device by the name it says, and by nothing else."""

from app.engine import ACT_PHASE, RULES, admitted, names, simulate
from app.facts import PHONES, SOCKETS, STRANGERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_story_is_the_one_told():
    assert [[r.value for r in s.ledger.rows] for s in _act().values()] == [[56, 0, 4, 0], [48, 8, 0, 4], [56, 0, 0, 4], [54, 2, 0, 4], [55, 1, 1, 3], [56, 0, 0, 4]]
    assert all(s.ledger.total == SOCKETS + PHONES + STRANGERS == 60 for s in _act().values())


def test_no_list_holds_more_names_than_it_has_room_for():
    assert names("one") == SOCKETS
    assert names("phones") == (SOCKETS - PHONES) + 2 * PHONES


def test_a_higher_limit_never_shuts_out_one_of_ours():
    for phones in range(SOCKETS + 1):
        assert admitted("phones", phones)[1] <= admitted("one", phones)[1]


def test_every_copied_name_gets_in_and_pushes_out_its_owner():
    for copied in range(STRANGERS + 1):
        _, out, alien, _ = admitted("phones", copied=copied)
        assert out == alien == copied
        assert admitted("proof", copied=copied)[2] == 0


def test_the_switch_notices_nothing():
    before, after = _act()["Two names where there is a phone"], _act()["A stranger says our number"]
    for block in ("sockets", "rule", "known"):
        assert [k for k in before.looks if k.region_id == block] == [k for k in after.looks if k.region_id == block]
    assert next(k for k in after.looks if k.region_id == "log").text == "nothing new"
    assert set(RULES) == {"off", "one", "phones", "proof"}
