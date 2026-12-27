"""The R7515's one idea: one processor's 128 lanes pay for everything."""

from app.anatomy import ANATOMY
from app.engine import ACT_PHASE, simulate
from app.machine import DRIVES, LANES, LANES_PER_CARD, LANES_PER_DRIVE, C


def _act():
    return {s.label: s.ledger for s in simulate() if s.phase == ACT_PHASE}


def test_the_ledger_is_always_the_whole_processor():
    assert {b.total for b in _act().values()} == {LANES} == {128}


def test_the_drives_and_the_cards_spend_it_exactly():
    rows = {r.label: r.value for r in _act()["Two cards take the rest"].rows}
    assert rows == {"24 NVMe drives": DRIVES * LANES_PER_DRIVE, "Cards": 2 * LANES_PER_CARD, "Free": 0}


def test_there_is_one_processor_on_the_map_and_no_second_socket():
    assert C.sockets == 1
    assert [r.id for r in ANATOMY.regions if r.kind == "cpu"] == ["cpu1"]
