"""The drawing, and Dell's live picture beside it."""

from app.anatomy import ANATOMY
from app.leveling import leveled
from twinkit.poweredge_checks import assert_live_pictures, assert_map


def test_the_map_holds_together():
    assert_map(ANATOMY)


def test_the_live_picture_is_dells_and_its_outlines_are_real_parts():
    assert_live_pictures(ANATOMY)


def test_every_block_is_readable_at_level_one():
    for plain, novice in zip(ANATOMY.regions, leveled(ANATOMY, 1).regions):
        assert plain.description != novice.description, plain.id


def test_camel_case_on_the_wire():
    wire = ANATOMY.model_dump(by_alias=True)["livePictures"][0]
    assert {"imageUrl", "pageUrl", "pageLabel", "hotspots"} <= set(wire)
    assert {"regionId", "points", "callout", "vendorName"} <= set(wire["hotspots"][0])
