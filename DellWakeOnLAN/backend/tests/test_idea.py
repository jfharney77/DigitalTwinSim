"""The one idea: a computer that was told to listen can't, if the setting next to it has put its ear to sleep."""

from itertools import product

from app.engine import ACT_PHASE, all_right, hears, night, simulate, socket_light
from app.facts import COMPUTERS


def _act():
    return {s.label: s for s in simulate() if s.phase == ACT_PHASE}


def _rows(label):
    return [r.value for r in _act()[label].ledger.rows]


def test_all_computers_are_the_total_on_every_step():
    assert all(s.ledger.total == COMPUTERS == 500 for s in _act().values())


def test_the_figures_of_the_story():
    assert [_rows(label) for label in _act()] == [[0, 300, 200], [300, 0, 200], [500, 0, 0], [400, 100, 0], [360, 140, 0]]


def test_with_deep_sleep_on_no_call_wakes_anything():
    for power, allowed, fast in product((True, False), repeat=3):
        assert not hears(power=power, wake_allowed=allowed, deep_sleep=True, fast_start=fast)


def test_without_mains_power_nobody_hears():
    for allowed, deep, fast in product((True, False), repeat=3):
        assert not hears(power=False, wake_allowed=allowed, deep_sleep=deep, fast_start=fast)


def test_a_dark_light_always_means_a_deaf_computer():
    for power, allowed, deep, fast in product((True, False), repeat=4):
        if not socket_light(power=power, deep_sleep=deep):
            assert not hears(power=power, wake_allowed=allowed, deep_sleep=deep, fast_start=fast)


def test_the_lights_the_evening_before_say_who_could_hear():
    lights = [s.readouts[0].value for s in _act().values()]
    assert lights == [f"{n} of 500" for n in (0, 500, 500, 400, 360)]


def test_every_computer_is_counted_once():
    for deep in (0, 100, 250, 300, 400, 500):
        for both in (True, False):
            for others in (0, 40, 200, 500):
                assert sum(map(sum, night(deep, both, others))) == COMPUTERS


def test_five_things_that_are_nearly_always_right():
    assert all_right() == 387 and COMPUTERS - all_right() == 113
