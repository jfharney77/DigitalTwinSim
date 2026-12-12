"""Geometry invariants for the Pro 7 Webcam map."""

from typing import get_args

from app.anatomy import ANATOMY
from app.models import RegionKind

BY_ID = {r.id: r for r in ANATOMY.regions}


def test_region_ids_unique_and_every_kind_used():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))
    assert {r.kind for r in ANATOMY.regions} == set(get_args(RegionKind))


def test_regions_within_bounds_and_do_not_overlap():
    rs = ANATOMY.regions
    for r in rs:
        assert r.w > 0 and r.h > 0 and r.description.strip(), r.id
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width and 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            assert a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y, (a.id, b.id)


def test_the_light_path_runs_left_to_right():
    order = ["face", "lens", "sensor", "isp", "usb", "host"]
    xs = [BY_ID[i].x for i in order]
    assert xs == sorted(xs)


def test_no_unpublished_claim_about_binning_ir_or_sensor_size():
    text = " ".join([ANATOMY.overview] + [r.description for r in ANATOMY.regions] + [s.value for s in ANATOMY.stats]).lower()
    assert "infrared" not in text and " ir " not in text
    assert "size not published" in text
    assert "bins" not in text.replace("whether binned", "")


def test_sources_cite_dell():
    assert any("dell.com" in s.url for s in ANATOMY.sources)
