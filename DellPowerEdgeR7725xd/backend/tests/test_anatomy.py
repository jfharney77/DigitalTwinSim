"""Geometry that carries the lesson."""

from app.anatomy import ANATOMY

R = {r.id: r for r in ANATOMY.regions}
BAYS = [r for r in ANATOMY.regions if r.kind == "storage"]


def overlap(a, b):
    return a.x < b.x + b.w and b.x < a.x + a.w and a.y < b.y + b.h and b.y < a.y + a.h


def test_regions_fit_and_do_not_overlap():
    regions = ANATOMY.regions
    for i, a in enumerate(regions):
        assert a.x >= 0 and a.y >= 0
        assert a.x + a.w <= ANATOMY.width and a.y + a.h <= ANATOMY.height
        for b in regions[i + 1:]:
            assert not overlap(a, b), (a.id, b.id)


def test_twenty_four_bays_in_one_row_spanning_the_front():
    assert len(BAYS) == 24
    assert len({(r.y, r.h, r.w) for r in BAYS}) == 1
    assert min(r.x for r in BAYS) <= 2 and max(r.x + r.w for r in BAYS) >= ANATOMY.width - 2.5
    # The front is the bottom of the map: nothing lies below the drives.
    assert all(r.y + r.h <= BAYS[0].y for r in ANATOMY.regions if r.kind != "storage")


def test_nothing_sits_between_the_drives_and_the_fans():
    fans = R["fans"]
    assert fans.y + fans.h <= BAYS[0].y
    assert fans.x <= BAYS[0].x and fans.x + fans.w >= BAYS[-1].x + BAYS[-1].w
    for r in ANATOMY.regions:
        if r.id != "fans" and r.kind != "storage":
            assert r.y + r.h <= fans.y, r.id


def test_no_region_stands_for_the_undecided_wiring():
    assert not [r.id for r in ANATOMY.regions if "lane" in r.id or "switch" in r.id or "backplane" in r.id]


def test_every_source_says_how_it_was_read_or_is_dells_blog():
    for s in ANATOMY.sources:
        assert any(w in s.label for w in ("summariser", "search excerpt", "not reopened")), s.label
