"""Geometry/data invariants for the mouse map."""

import json
import pathlib
from typing import get_args

from app import mouse
from app.anatomy import ANATOMY, PRICE
from app.engine import WIRED_PATH, WIRELESS_PATH, simulate
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _zone(zone: str):
    return [r for r in ANATOMY.regions if r.zone == zone]


def test_region_ids_unique():
    ids = [r.id for r in ANATOMY.regions]
    assert len(ids) == len(set(ids))


def test_regions_within_bounds():
    for r in ANATOMY.regions:
        assert 0 <= r.x and r.x + r.w <= ANATOMY.width, r.id
        assert 0 <= r.y and r.y + r.h <= ANATOMY.height, r.id


def test_regions_positive_size():
    for r in ANATOMY.regions:
        assert r.w > 0 and r.h > 0, r.id


def test_regions_do_not_overlap():
    rs = ANATOMY.regions
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            disjoint = (
                a.x + a.w <= b.x
                or b.x + b.w <= a.x
                or a.y + a.h <= b.y
                or b.y + b.h <= a.y
            )
            assert disjoint, f"{a.id} overlaps {b.id}"


def test_every_region_described():
    for r in ANATOMY.regions:
        assert r.description.strip(), r.id


def test_kinds_are_expected_set():
    assert {r.kind for r in ANATOMY.regions} == EXPECTED_KINDS


def test_every_kind_is_one_the_shared_palette_already_knows():
    """A kind the palette has never seen is drawn grey; the palette file is
    generated repo-wide, so this twin uses kinds that are already in it."""
    palette = pathlib.Path(__file__).resolve().parents[3] / (
        "packages/twin-ui/src/components/legend/palette.json"
    )
    known = json.loads(palette.read_text())["kinds"]
    assert EXPECTED_KINDS <= set(known), EXPECTED_KINDS - set(known)


def test_zones_are_mouse_desk_computer():
    assert {r.zone for r in ANATOMY.regions} == {"mouse", "desk", "computer"}
    assert {r.id for r in _zone("desk")} == {"dongle", "cable"}
    assert [r.id for r in _zone("computer")] == ["host"]


def test_the_press_runs_left_to_right_on_both_ways_out():
    for order in (
        ["switch", "controller", "radio", "dongle", "host"],
        ["sensor", "controller", "usb-c", "cable", "host"],
    ):
        for a, b in zip(order, order[1:]):
            assert BY_ID[a].x + BY_ID[a].w <= BY_ID[b].x, (a, b)
    for l in ANATOMY.links:
        if l.kind in ("signal", "radio", "usb"):
            assert BY_ID[l.a].x + BY_ID[l.a].w <= BY_ID[l.b].x, (l.a, l.b)


def test_the_two_ways_out_are_drawn_as_two_rows():
    assert BY_ID["radio"].y == BY_ID["dongle"].y
    assert BY_ID["usb-c"].y == BY_ID["cable"].y
    assert BY_ID["radio"].y + BY_ID["radio"].h <= BY_ID["usb-c"].y
    host = BY_ID["host"]
    assert host.y <= BY_ID["dongle"].y and BY_ID["cable"].y + BY_ID["cable"].h <= host.y + host.h


def test_the_interval_sits_under_the_mouse_and_spans_it():
    bar = BY_ID["interval"]
    others = [r for r in _zone("mouse") if r.id != "interval"]
    assert all(r.y + r.h <= bar.y for r in others)
    assert bar.x == min(r.x for r in others)
    assert bar.x + bar.w == max(r.x + r.w for r in others)


def test_the_cell_powers_the_controller_and_is_charged_from_the_port():
    assert ("cell", "controller", "power") in {(l.a, l.b, l.kind) for l in ANATOMY.links}
    assert ("usb-c", "cell", "charge") in {(l.a, l.b, l.kind) for l in ANATOMY.links}


def test_links_join_real_regions():
    for l in ANATOMY.links:
        assert l.a in BY_ID and l.b in BY_ID, (l.a, l.b)


def test_every_region_is_lit_by_the_wireless_or_the_wired_trace():
    assert set(WIRELESS_PATH) | set(WIRED_PATH) <= set(BY_ID)
    lit = {rid for s in [*simulate(), *simulate(rate_hz=8000)] for rid in s.active_regions}
    assert lit == set(BY_ID), set(BY_ID) ^ lit


def test_no_photographs_ship():
    """None of the product is licensed for this repo, so the map and every
    region carry no photo."""
    assert ANATOMY.photo is None
    assert all(r.photo is None for r in ANATOMY.regions)


def test_stats_and_sources_nonempty():
    assert ANATOMY.stats
    assert ANATOMY.sources
    assert ANATOMY.overview.strip()


def test_dells_figures_are_labelled_as_dells_and_the_twins_as_the_twins():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Battery life (Dell)"] == "Up to 32 hours at 4 kHz or 120 hours at 1 kHz"
    assert by_label["Response times (Dell)"].startswith("0.25 ms at 4 kHz wireless")
    assert by_label["Average wait for the next report (the twin)"].startswith("0.125 ms at 4 kHz")
    assert by_label["Run time at any other rate"] == "An estimate from Dell's two figures"
    assert by_label["Battery capacity"].startswith("Not on the page read")
    assert by_label["Report format"].startswith("Not published")
    assert by_label["Debounce time"] == "Not published"
    assert by_label[f"Dell Price, US, read {mouse.READ_ON} (Dell)"] == PRICE == "$109.99"
    unlabelled = {
        "Run time at any other rate", "Battery capacity", "Report format", "Debounce time",
    }
    for label in by_label:
        if label not in unlabelled and "(the twin)" not in label:
            assert "(Dell" in label, label


def test_the_capacity_is_never_stated_as_a_fact():
    """Dell's page gives no capacity, so every mention is a bound."""
    cell = BY_ID["cell"].description
    assert "does not state its capacity" in cell and "bounds the cell at 2.5 Wh" in cell
    served = json.dumps(ANATOMY.model_dump(by_alias=True))
    assert "mAh" not in served


def test_the_numbers_in_the_region_descriptions_are_the_engines():
    assert f"{mouse.counts_per_second(650, 26_000) / 1e6:.1f} million counts" in BY_ID["sensor"].description
    assert f"{mouse.report_field_max():,} counts" in BY_ID["controller"].description
    at_1k = mouse.report_drain(1000) / mouse.drain_relative(1000)
    at_4k = mouse.report_drain(4000) / mouse.drain_relative(4000)
    assert f"about {100 * at_1k:.0f}% of the drain at 1 kHz" in BY_ID["radio"].description
    assert f"about {100 * at_4k:.0f}% at 4 kHz" in BY_ID["radio"].description
    assert f"{mouse.capacity_bounds(1.0).charge_wh:.3f} Wh" in BY_ID["cell"].description
    assert "twin assumes" in BY_ID["controller"].description
    assert "twin adds none" in BY_ID["switch"].description


def test_every_source_is_a_dell_page():
    for s in ANATOMY.sources:
        assert s.url.startswith("https://") and " " not in s.url
        assert "dell.com" in s.url


def test_sources_json_records_how_each_cited_page_was_read():
    path = pathlib.Path(__file__).resolve().parents[2] / "sources.json"
    entries = {e["url"]: e for e in json.loads(path.read_text())}
    for s in ANATOMY.sources:
        e = entries[s.url]
        assert e["howRead"] not in ("", "unrecorded") and e["dateAccessed"]
        assert e["supports"], s.url


def test_camel_case_wire_format():
    data = ANATOMY.model_dump(by_alias=True)
    assert "formFactor" in data
    assert "zone" in data["regions"][0]
    assert {"a", "b", "kind"} == set(data["links"][0])
