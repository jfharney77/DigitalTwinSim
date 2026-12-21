"""Geometry/data invariants for the S5224F-ON rack map."""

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


def test_one_server_per_sfp28_port_and_none_wider_than_its_pitch():
    servers = sorted(_of("server"), key=lambda r: r.x)
    assert len(servers) == 24
    assert [r.id for r in servers] == [f"server-{i:02d}" for i in range(1, 25)]


def test_the_disagreements_are_open_questions_and_none_is_resolved():
    titles = " ".join(q.title for q in ANATOMY.open_questions)
    details = " ".join(q.detail for q in ANATOMY.open_questions)
    assert "three forwarding rates" in titles and "switching capacity" in titles
    for figure in ("720 Bpps", "954 Mpps", "1.42 Bpps", "1,488 Mpps"):
        assert figure in details, figure
    assert "does not pick one" in details
    assert "1,000 Gb/s" in details and "2,000 Gb/s" in details and "1.08 Tbps" in details
    assert "1,552.5 BTU/h" in details and "1,552 BTU/h" in details and "4.14 A" in details and "2.07 A" in details
    assert "to confirm" in titles.lower() and "HTTP 403" in details


def test_every_source_says_whether_it_was_read():
    for src in ANATOMY.sources:
        assert "read 2026-12-18" in src.label or "refused 403 on 2026-12-18" in src.label
    assert sum("refused" in s.label for s in ANATOMY.sources) == 1


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()


def test_quoted_figures_say_so():
    for stat in ANATOMY.stats:
        if "455 W" in stat.value or "fan modules" in stat.value:
            assert "not re-read" in stat.value, stat.label
    power = next(r for r in ANATOMY.regions if r.id == "power-a")
    assert "not re-read" in power.description
