"""Geometry/data invariants for the S3248T-ON row map."""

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


def test_the_two_supplies_mirror_about_the_switch():
    (sw,) = _of("switch")
    a, b = sorted(_of("power"), key=lambda r: r.x)
    assert (a.w, a.h, a.y) == (b.w, b.h, b.y)
    assert a.x + a.w / 2 + b.x + b.w / 2 == ANATOMY.width == 2 * (sw.x + sw.w / 2)
    assert a.x + a.w <= sw.x and sw.x + sw.w <= b.x


def test_three_identical_racks_under_the_switch():
    racks = sorted(_of("rack"), key=lambda r: r.x)
    (sw,) = _of("switch")
    assert [r.id for r in racks] == ["rack-1", "rack-2", "rack-3"]
    assert len({(r.w, r.h, r.y) for r in racks}) == 1
    assert all(r.y >= sw.y + sw.h for r in racks)


def test_the_data_fabric_is_off_the_management_path():
    """Nothing on the path core -> uplinks -> switch -> racks shares a
    column with the data fabric at its height: it is drawn apart."""
    (fabric,), (core,), (up,) = _of("fabric"), _of("core"), _of("uplink")
    assert fabric.x >= core.x + core.w
    assert fabric.x >= up.x + up.w
    assert core.y + core.h <= up.y


def test_the_disagreements_are_open_questions_and_none_is_resolved():
    titles = " ".join(q.title for q in ANATOMY.open_questions)
    details = " ".join(q.detail for q in ANATOMY.open_questions)
    assert "two capacities and two forwarding rates" in titles
    assert "thermal output against watts" in titles and "supply efficiency" in titles
    for figure in ("576 Gb/s", "800 Mpps", "288 Gbps", "400 Mpps", "428.6 Mpps",
                   "349.06 BTU/hr", "723.4 BTU/hr", "102.3 W", "80% or better",
                   "80PLUS Platinum", "adds redundancy"):
        assert figure in details, figure
    assert "does not pick one" in details and "HTTP 403" in details


def test_the_thermal_mismatch_is_in_the_stats():
    stat = next(s for s in ANATOMY.stats if s.label == "Thermal output, maximum")
    assert "349.06" in stat.value and "723.4" in stat.value and "do not agree" in stat.value


def test_every_source_says_whether_it_was_read():
    for src in ANATOMY.sources:
        assert "read 2026-12-19" in src.label or "refused 403 on 2026-12-19" in src.label
    assert sum("refused" in s.label for s in ANATOMY.sources) == 1


def test_every_dell_stat_names_its_page_and_estimates_say_so():
    for stat in ANATOMY.stats:
        assert ("Dell product page" in stat.value or "Dell comparison page" in stat.value
                or "Dell blog" in stat.value or "computed" in stat.value), stat.label
    racks = next(s for s in ANATOMY.stats if s.label == "Racks per switch")
    assert "illustrative" in racks.value


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()
