"""Geometry/data invariants for the S5212F-ON tray map."""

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
    pa, pb = sorted(_of("power"), key=lambda r: r.x)
    assert pa.x + pa.w / 2 + pb.x + pb.w / 2 == ANATOMY.width


def test_the_pair_link_sits_between_the_switches_above_the_heartbeat():
    a, b = sorted(_of("switch"), key=lambda r: r.x)
    (link,), (hb,) = _of("interconnect"), _of("backup")
    for r in (link, hb):
        assert a.x + a.w <= r.x and r.x + r.w <= b.x, r.id
    assert link.y + link.h <= hb.y


def test_the_tray_spans_both_switches_and_their_power():
    (tray,) = _of("tray")
    for r in _of("switch") + _of("power"):
        assert tray.x <= r.x and r.x + r.w <= tray.x + tray.w, r.id
        assert r.y + r.h <= tray.y


def test_one_server_per_sfp28_port():
    assert len(_of("server")) == 12


def test_both_disagreements_are_open_questions():
    titles = " ".join(q.title for q in ANATOMY.open_questions)
    details = " ".join(q.detail for q in ANATOMY.open_questions)
    assert "packet rate" in titles and "switching capacity" in titles
    assert "880 Mpps" in details and "440" in details
    assert "1,200 Gb/s" in details and "1.08 Tbps" in details


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()


def test_unverified_figures_say_so():
    for stat in ANATOMY.stats:
        if "304 W" in stat.value or "Fixed" in stat.value:
            assert "unverified" in stat.value, stat.label
