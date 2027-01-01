"""One idea: a node without drives helps with what has been asked for before, and with nothing else."""

from app.engine import ACT_PHASE, WHAT_IF, serve, simulate
from app.facts import NODE_DRIVES, NODES, REQUESTS


def _act():
    return [s for s in simulate() if s.phase == ACT_PHASE]


def test_the_five_seconds_are_the_specs_and_add_to_a_thousand():
    rows = [tuple(int(r.value) for r in s.ledger.rows) for s in _act()]
    assert rows == [(100, 500, 400), (100, 600, 300), (500, 500, 0), (0, 600, 400), (0, 750, 250)]
    assert all(sum(r) == REQUESTS for r in rows)


def test_the_room_is_the_same_before_and_after_the_pa110():
    room = [next(k for k in s.looks if k.region_id == "room") for s in _act()]
    assert room[0].fill == room[1].fill == room[2].fill == room[3].fill == 0.8 and room[4].fill == 1


def test_a_first_request_is_never_answered_from_memory_and_drives_keep_their_limit():
    for nodes in range(1, 9):
        for repeats in range(0, REQUESTS + 1, 50):
            for pa in (False, True):
                shelf, own, drives, waiting = serve(nodes, repeats, pa=pa, warm=True)
                assert shelf + own <= repeats and drives <= nodes * NODE_DRIVES and min(shelf, own, drives, waiting) >= 0
                assert shelf + own + drives + waiting == REQUESTS


def test_without_repeats_the_pa110_changes_nothing_at_four_nodes():
    assert serve(NODES, 0, pa=True, warm=True)[3] == serve(NODES, 0)[3] == 400


def test_the_better_box_changes_between_a_tenth_and_a_quarter_of_repeats():
    left = {r: (serve(NODES, r, pa=True, warm=True)[3], serve(NODES + 1, r)[3]) for r in (100, 250)}
    assert left[100][0] > left[100][1] and left[250][0] < left[250][1]
    assert "A quarter".lower() in WHAT_IF.intro.lower()
