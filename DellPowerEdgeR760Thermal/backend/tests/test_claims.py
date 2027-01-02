"""The map's words about the two processors, checked on the trace (DCI-100).

CPU 2's description once said that it "inhales air the drive bay and DIMM bank
have already warmed", which a reader took to mean that CPU 2 runs warmer than
CPU 1. The engine gives both sockets one air temperature and one die
temperature, so that was held here as a known-false claim. The sentence now
says what the engine does (IMP-1189), and these tests hold the two together.
"""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import simulate
from app.presets import GUIDED_SCENARIOS


def test_the_map_says_both_sockets_share_one_temperature():
    cpu2 = next(r for r in ANATOMY.regions if r.id == "cpu2")
    assert "one air temperature and one die temperature" in cpu2.description


def test_the_two_sockets_are_equal_in_every_guided_scenario():
    """If the engine ever gives CPU 2 its own temperature, this fails and the
    sentence above must be rewritten with it."""
    for guided in GUIDED_SCENARIOS:
        trace = simulate(guided.scenario)[0]
        assert all(s.region_temps["cpu2"] == s.region_temps["cpu1"] for s in trace), guided.id


def test_the_inlet_to_the_processors_is_warmer_than_the_room_under_load():
    for guided in GUIDED_SCENARIOS:
        for s in simulate(guided.scenario)[0][1:]:
            if not s.powered_on:
                continue  # a server that tripped off cools to the room
            assert s.region_temps["cpu1"] > s.inlet_effective_c, (guided.id, s.t)
