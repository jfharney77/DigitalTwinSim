"""The map, where its numbers come from, and Dell's own pictures beside it."""

from app.anatomy import ANATOMY
from app.engine import simulate
from app.leveling import registry
from twinkit.oneidea_checks import assert_facts, assert_live_pictures, assert_map, assert_prose


def test_the_map_holds_together():
    assert_map(ANATOMY)


def test_every_number_says_where_it_came_from():
    assert_facts(ANATOMY)


def test_live_pictures_are_dells_and_outline_real_blocks():
    assert_live_pictures(ANATOMY)


def test_prose_is_written_for_newcomers_and_specialists():
    assert_prose(simulate(), ANATOMY, registry())
