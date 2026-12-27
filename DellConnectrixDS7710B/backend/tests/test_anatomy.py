"""Geometry/data invariants for the DS-7710B two-fabric map."""

import pathlib
from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
PUBLIC = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "public"


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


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


def test_two_switches_mirrored_and_equal():
    a, b = sorted(_of("switch"), key=lambda r: r.x)
    assert (a.w, a.h, a.y) == (b.w, b.h, b.y)
    assert a.x + a.w / 2 + b.x + b.w / 2 == ANATOMY.width
    ua, ub = sorted(_of("power"), key=lambda r: r.x)
    assert ua.x + ua.w / 2 + ub.x + ub.w / 2 == ANATOMY.width


def test_the_absent_isl_sits_between_the_two_switches():
    a, b = sorted(_of("switch"), key=lambda r: r.x)
    (gap,) = _of("ghost")
    assert a.x + a.w <= gap.x and gap.x + gap.w <= b.x


def test_hosts_above_switches_above_arrays():
    top = max(r.y + r.h for r in _of("host"))
    sw = _of("switch")
    assert all(top <= r.y for r in sw)
    assert all(r.y >= max(s.y + s.h for s in sw + _of("license")) for r in _of("storage"))
    assert len(_of("host")) == 7 and len(_of("storage")) == 2


def test_open_questions_carry_both_dell_disagreements():
    text = " ".join(q.title + " " + q.detail for q in ANATOMY.open_questions)
    assert "Three integrated fans" in text and "single integrated power and fan unit" in text
    assert "32-ports" in text and "32Gb/s" in text


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()


def test_every_stat_names_its_source():
    for stat in ANATOMY.stats:
        assert "Dell" in stat.value, stat.label
