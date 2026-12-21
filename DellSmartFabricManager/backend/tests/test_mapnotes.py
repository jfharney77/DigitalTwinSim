"""The words on the map's reading marks (DCI-351, app/mapnotes.py)."""

from __future__ import annotations

import re

import app.mapnotes as mapnotes_module
from app.leveling import LEVELS, leveled
from app.main import get_mapnotes
from app.mapnotes import MAP_NOTES, STALE_TAG_MAX_CHARS
from twinkit.testing import assert_engine_is_pure

PLACEHOLDERS = {
    "stale_tag": set(),
    "stale_detail": set(),
    "ghost": {"leaf", "leafPort", "readSpine", "readPort"},
    "notch": {"spine", "port", "leaf"},
    "halo_known": {"leaf", "spine"},
    "halo_unknown": {"leaf", "spine"},
    "halo_port_down": {"leaf", "spine"},
    "hint": set(),
}
# The unverified note may name the old reading or not, by level; it must
# always name the cable and where it is now.
UNVERIFIED_REQUIRED = {"leaf", "leafPort", "spine", "port"}
UNVERIFIED_ALLOWED = UNVERIFIED_REQUIRED | {"readSpine", "readPort"}


def _fields(text: str) -> set[str]:
    return set(re.findall(r"\{(\w+)\}", text))


def test_the_module_is_pure():
    assert_engine_is_pure(mapnotes_module)


def test_every_level_keeps_every_placeholder():
    for level in LEVELS:
        notes = leveled(MAP_NOTES, level)
        for field, want in PLACEHOLDERS.items():
            assert _fields(getattr(notes, field)) == want, (level, field)
        got = _fields(notes.unverified)
        assert UNVERIFIED_REQUIRED <= got <= UNVERIFIED_ALLOWED, level


def test_the_tag_fits_the_validation_block_at_every_level():
    # FabricView draws it at 1.2 units a line inside a 30-unit block; at about
    # 0.62 of the font size a character, 38 characters is 28.3 units.
    for level in LEVELS:
        tag = leveled(MAP_NOTES, level).stale_tag
        assert 0 < len(tag) <= STALE_TAG_MAX_CHARS, (level, tag)
        assert STALE_TAG_MAX_CHARS * 0.62 * 1.2 < 30 - 1.6


def test_every_field_differs_between_the_ends_of_the_scale():
    novice, expert = leveled(MAP_NOTES, 1), leveled(MAP_NOTES, 5)
    for field in type(MAP_NOTES).model_fields:
        assert len(getattr(novice, field)) > len(getattr(expert, field)), field


def test_the_route_serves_the_standard_text_by_default():
    assert get_mapnotes(level=3) == MAP_NOTES
    assert get_mapnotes(level=1) != MAP_NOTES
    dumped = get_mapnotes(level=3).model_dump(by_alias=True)
    assert set(dumped) == {
        "staleTag", "staleDetail", "ghost", "unverified", "notch",
        "haloKnown", "haloUnknown", "haloPortDown", "hint",
    }
