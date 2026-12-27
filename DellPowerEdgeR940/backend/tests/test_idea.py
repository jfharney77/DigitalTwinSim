"""The R940's one idea: the third and fourth processors, and half the memory slots, are upstairs."""

from app.anatomy import ANATOMY, LIVE_PICTURES
from app.engine import ACT_PHASE, FULL_RESTART_SECONDS, simulate
from app.machine import C, FULL, SLOTS_PER_CPU
from twinkit.poweredge import poweron_seconds


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def test_the_module_takes_the_slots_from_24_to_48():
    totals = [s.ledger.total for s in _act().values()]
    assert totals == [C.dimms, FULL.dimms, FULL.dimms, FULL.dimms] == [24, 48, 48, 48]
    assert FULL.dimms == FULL.sockets * SLOTS_PER_CPU


def test_the_module_goes_in_with_the_power_off():
    assert _act()["The second floor is lowered in"].power_watts == 0


def test_four_processors_take_longer_to_start_than_two():
    assert FULL_RESTART_SECONDS > poweron_seconds(C)


def test_each_of_dells_pictures_hides_the_other_floor():
    seen = {p.id: {s.region_id for s in p.hotspots} for p in LIVE_PICTURES}
    assert {"cpu3", "cpu4", "pem"} <= seen["four"] and not {"cpu1", "cpu2"} & seen["four"]
    assert {"cpu1", "cpu2"} <= seen["two"] and not {"cpu3", "cpu4", "pem"} & seen["two"]
    assert {r.id for r in ANATOMY.regions if r.kind == "cpu"} == {"cpu1", "cpu2", "cpu3", "cpu4"}


def test_the_trace_promises_no_field_upgrade():
    """Not checked with Dell. The step that fits the module says so at every authored level."""
    from app.catalog import CATALOG
    from app.leveling import leveled_all

    text = " ".join([ANATOMY.overview, *(s.description for s in simulate()), *(o.details for c in CATALOG for o in c.options)]).lower()
    assert "upgrade" not in text
    for level, words in ((1, "a question for dell"), (3, "was not checked"), (5, "not checked")):
        step = next(s for s in leveled_all(simulate(), level) if s.label == "The second floor is lowered in")
        assert words in step.description.lower()
