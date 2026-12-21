"""Geometry and data invariants for the PowerEdge R5715 block map."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.product import INFOHUB_URL, PERC_GUIDE_URL, PRODUCT_URL_IN, PRODUCT_URL_US

REGIONS = {r.id: r for r in ANATOMY.regions}


def test_every_region_fits_the_map_and_ids_are_unique():
    assert len(REGIONS) == len(ANATOMY.regions)
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_no_two_regions_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            apart = a.x + a.w <= b.x or b.x + b.w <= a.x or a.y + a.h <= b.y or b.y + b.h <= a.y
            assert apart, f"{a.id} overlaps {b.id}"


def test_one_bay_block_one_processor_two_dimm_banks_two_ocp_slots():
    assert [r.id for r in ANATOMY.regions if r.kind == "storage"] == ["bays"]
    assert [r.id for r in ANATOMY.regions if r.kind == "cpu"] == ["cpu"]
    assert [r.id for r in ANATOMY.regions if r.kind == "dimm"] == ["dimms-a", "dimms-b"]
    assert [r.id for r in ANATOMY.regions if r.kind == "nic"] == ["ocp-1", "ocp-2"]
    assert [r.id for r in ANATOMY.regions if r.kind == "controller"] == ["perc"]


def test_the_stats_carry_dells_figures_and_mark_the_estimates():
    stats = {s.label: s.value for s in ANATOMY.stats}
    assert "86.80 x 482.00 x 802.40 mm" in stats["Form factor"] and "26.85 kg" in stats["Form factor"]
    assert "9015 (8 cores, 125 W)" in stats["Processors"] and "9335 (32 cores, 210 W)" in stats["Processors"]
    assert "24 DDR5 RDIMM slots, 1.5 TB" in stats["Memory"]
    assert "288 TB raw" in stats["Front bays"]
    assert "12.1 minutes" in stats["Three clocks (estimates)"] and "6.87 days" in stats["Three clocks (estimates)"]
    assert "$8,298.99" in stats["Availability"]


def test_the_overview_quotes_the_three_times_and_calls_them_estimates():
    for text in (ANATOMY.overview,):
        assert "12.1 minutes" in text and "1.63 hours" in text and "6.87 days" in text
        assert "estimate" in text and "$3,393.59" in text
    assert "well below that model" in ANATOMY.overview


def test_sources_say_which_were_opened():
    urls = [s.url for s in ANATOMY.sources]
    assert urls[:3] == [PRODUCT_URL_IN, PRODUCT_URL_US, INFOHUB_URL]
    assert urls[-1] == PERC_GUIDE_URL and "not opened" in ANATOMY.sources[-1].label
    assert "quoted, not re-read" in ANATOMY.sources[-2].label
    assert len(set(urls)) == len(urls)
