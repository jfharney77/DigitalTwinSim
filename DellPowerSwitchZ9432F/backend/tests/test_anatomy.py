"""Geometry/data invariants for the Z9432F-ON chassis map."""

import pathlib
from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


def _one(rid: str):
    return next(r for r in ANATOMY.regions if r.id == rid)


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds_and_sized():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x or b.x + b.w <= a.x
                or a.y + a.h <= b.y or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described_and_kinds_expected():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_seven_equal_fans_between_two_mirrored_supplies():
    fans = sorted(_of("fan"), key=lambda r: r.x)
    assert [r.id for r in fans] == [f"fan-{i}" for i in range(1, 8)]
    assert len({(r.w, r.h, r.y) for r in fans}) == 1
    a, b = sorted(_of("supply"), key=lambda r: r.x)
    assert (a.w, a.h, a.y) == (b.w, b.h, b.y)
    assert abs(a.x + a.w / 2 + b.x + b.w / 2 - ANATOMY.width) < 1e-9
    assert a.x + a.w <= fans[0].x and fans[-1].x + fans[-1].w <= b.x
    assert abs(fans[0].x + fans[-1].x + fans[-1].w - ANATOMY.width) < 1e-9


def test_the_optics_are_at_one_end_of_the_airstream():
    """The air bands are the outermost rows; the cages touch one of them and
    everything that makes heat lies between the cages and the other."""
    rear, front, ports = _one("psu-side-air"), _one("io-side-air"), _one("ports")
    assert rear.y + rear.h <= min(r.y for r in ANATOMY.regions if r.kind != "air")
    assert front.y >= max(r.y + r.h for r in ANATOMY.regions if r.kind != "air")
    for kind in ("fan", "supply", "asic", "cpu"):
        for r in _of(kind):
            assert rear.y + rear.h <= r.y and r.y + r.h <= ports.y, r.id


def test_the_gaps_are_open_questions_and_none_is_resolved():
    titles = " ".join(q.title for q in ANATOMY.open_questions)
    details = " ".join(q.detail for q in ANATOMY.open_questions)
    for word in ("reverse-airflow threshold", "which four ports", "5.2 Bpps",
                 "1,404 W maximum", "one supply's wattage"):
        assert word in titles, word
    for figure in ("162.5 Mpps", "288 bytes", "595 bytes", "19.0 Bpps", "924 W", "904 W"):
        assert figure in details, figure
    assert "HTTP 403" in details and "estimate" in details


def test_every_source_says_whether_it_was_read():
    for src in ANATOMY.sources:
        assert "read 2026-12-18" in src.label or "refused 403 on 2026-12-18" in src.label
    assert sum("refused" in s.label for s in ANATOMY.sources) == 2


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()


def test_quoted_figures_say_so():
    for stat in ANATOMY.stats:
        if any(w in stat.value for w in ("1,404 W", "20 W on", "6+1", "1+1")):
            assert "not re-read" in stat.value, stat.label
    for rid in ("psu-1", "fan-1", "ports"):
        assert "not re-read" in _one(rid).description, rid


def test_no_stat_names_a_part_the_twin_did_not_read():
    text = " ".join(s.value for s in ANATOMY.stats) + ANATOMY.overview
    for unread in ("C3758", "850 ns", "9.98", "32 GB"):
        assert unread not in text, unread
