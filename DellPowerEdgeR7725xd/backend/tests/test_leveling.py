"""The reading levels: something is registered, the ends differ the right way
round, and level 3 is the text as written."""

import app.anatomy  # noqa: F401  (registers on import)
import app.catalog  # noqa: F401
import app.tour  # noqa: F401
import app.usecases  # noqa: F401
import app.views  # noqa: F401
from app.engine import simulate
from app.ingest import COPIES, NETWORKS
from app.leveling import LEVELS, leveled, registry, resolve


def test_something_is_registered_at_both_ends():
    variants = registry()
    assert variants
    assert any(1 in v for v in variants.values())
    assert any(5 in v for v in variants.values())


def test_standard_is_the_text_as_written_and_resolution_is_total():
    for standard, variants in registry().items():
        assert resolve(standard, 3) == standard
        for level in LEVELS:
            assert resolve(standard, level).strip()
        assert all(v.strip() for v in variants.values())


def test_adjacent_variants_differ_and_the_scale_is_not_inverted():
    for variants in registry().values():
        levels = sorted(variants)
        for a, b in zip(levels, levels[1:]):
            assert variants[a] != variants[b], variants[a]
        if 1 in variants and 5 in variants:
            assert len(variants[1]) > len(variants[5]), variants[1]


def test_leveling_changes_prose_and_no_number():
    for state in simulate():
        novice, expert = leveled(state, 1), leveled(state, 5)
        a, b = novice.model_dump(), expert.model_dump()
        assert a.pop("description") != b.pop("description")
        assert a == b


def test_ingest_prose_is_leveled_and_its_numbers_are_not():
    for copies in COPIES:
        for network in NETWORKS:
            response = app.views.ingest_response(copies, network)
            a = leveled(response, 1).model_dump()
            b = leveled(response, 5).model_dump()
            assert a.pop("intro") != b.pop("intro")
            assert a.pop("path_note") != b.pop("path_note")
            assert a.pop("drive_note") != b.pop("drive_note")
            for x, y in zip(a.pop("trace"), b.pop("trace")):
                assert x.pop("description") != y.pop("description")
                assert x == y
            assert a == b
