"""Geometry/data invariants for the S5232F-ON row map."""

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


def test_four_identical_spines_evenly_spaced_and_symmetric():
    spines = sorted(_of("spine"), key=lambda r: r.x)
    assert [r.id for r in spines] == ["spine-a", "spine-b", "spine-c", "spine-d"]
    assert len({(r.w, r.h, r.y) for r in spines}) == 1
    gaps = {round(b.x - a.x, 6) for a, b in zip(spines, spines[1:])}
    assert len(gaps) == 1
    assert round(spines[0].x + spines[-1].x + spines[-1].w, 6) == ANATOMY.width


def test_sixteen_identical_leaf_pairs_under_the_spines():
    pairs = _of("leaf")
    assert [r.id for r in pairs] == [f"pair-{i:02d}" for i in range(1, 17)]
    assert len({(r.w, r.h) for r in pairs}) == 1
    assert len({r.y for r in pairs}) == 2
    floor = max(s.y + s.h for s in _of("spine"))
    assert all(r.y >= floor for r in pairs)
    # the first eight (the two-spine row) are the top row
    assert {r.y for r in pairs[:8]} == {min(r.y for r in pairs)}


def test_the_servers_are_under_everything():
    (servers,) = _of("server")
    assert servers.y >= max(r.y + r.h for r in _of("leaf"))


def test_the_three_packet_rates_are_an_open_question_and_none_is_picked():
    q = next(q for q in ANATOMY.open_questions if "three packet rates" in q.title)
    for figure in ("4.8 Bpps", "2.4 Bpps", "1.5 Bpps", "4.76 billion", "147 bytes", "247 bytes"):
        assert figure in q.detail, figure
    assert "does not pick one" in q.detail
    stat = next(s for s in ANATOMY.stats if s.label == "Packet rate")
    assert all(f in stat.value for f in ("4.8 Bpps", "2.4 Bpps", "1.5 Bpps"))


def test_the_other_open_questions():
    titles = " ".join(q.title for q in ANATOMY.open_questions)
    details = " ".join(q.detail for q in ANATOMY.open_questions)
    assert "capacity against the port sum" in titles and "Estimate" in titles
    assert "3,220 Gb/s" in details and "0.43 ms" in details and "0.85 ms" in details
    assert "HTTP 403" in details and "not modelled" in details


def test_every_source_says_whether_it_was_read():
    for src in ANATOMY.sources:
        assert "read 2026-12-19" in src.label or "refused 403 on 2026-12-19" in src.label
    assert sum("refused" in s.label for s in ANATOMY.sources) == 1


def test_every_stat_names_its_page_or_says_computed_or_quoted():
    for stat in ANATOMY.stats:
        assert ("Dell product page" in stat.value or "Dell comparison page" in stat.value
                or "Dell S Series page" in stat.value or "computed" in stat.value
                or "not re-read" in stat.value), stat.label
    for label in ("Power draw", "Supplies and fans"):
        assert "not re-read" in next(s for s in ANATOMY.stats if s.label == label).value
    assert "estimate" in next(s for s in ANATOMY.stats if s.label == "Incast before a drop").value


def test_photo_is_local_and_credited():
    assert ANATOMY.photo is not None and ANATOMY.photo.credit.strip()
    assert (PUBLIC / ANATOMY.photo.url.lstrip("/")).is_file()
