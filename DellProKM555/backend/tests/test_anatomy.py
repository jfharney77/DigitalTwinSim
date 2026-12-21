"""Geometry/data invariants for the KM555 map."""

import json
import pathlib
from typing import get_args

from app import cells, load
from app.anatomy import ANATOMY, PRICE
from app.engine import KB_PATH, KB_MONTHS, LINK, MOUSE_MONTHS, MOUSE_PATH, figures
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


def test_zones_are_keyboard_mouse_desk():
    assert {r.zone for r in ANATOMY.regions} == {"keyboard", "mouse", "desk"}
    assert [r.id for r in _zone("keyboard")] == KB_PATH
    assert [r.id for r in _zone("mouse")] == MOUSE_PATH
    assert {r.id for r in _zone("desk")} == {*LINK, "host-bt"}


def test_the_keyboard_is_the_top_row_and_the_mouse_the_bottom_row():
    kb_bottom = max(r.y + r.h for r in _zone("keyboard"))
    mouse_top = min(r.y for r in _zone("mouse"))
    assert kb_bottom + 4 <= mouse_top


def test_each_row_reads_left_to_right_from_its_cells():
    for path in (["kb-cells", "kb-controller", "kb-keys"],
                 ["mouse-cell", "mouse-boost", "mouse-controller", "mouse-sensor"]):
        xs = [BY_ID[i].x for i in path]
        assert xs == sorted(xs) and len(set(xs)) == len(xs), path


def test_the_rows_differ_by_the_boost_converter_and_the_sensor():
    kinds = lambda zone: [r.kind for r in _zone(zone)]
    assert "dcdc" in kinds("mouse") and "dcdc" not in kinds("keyboard")
    assert "sensor" in kinds("mouse") and "input" in kinds("keyboard")
    links = {(l.a, l.b) for l in ANATOMY.links}
    assert ("mouse-cell", "mouse-boost") in links and ("mouse-boost", "mouse-controller") in links
    assert ("kb-cells", "kb-controller") in links


def test_both_radios_reach_both_hosts_and_the_receiver_is_on_usb():
    links = {(l.a, l.b): l.kind for l in ANATOMY.links}
    for radio in ("kb-radio", "mouse-radio"):
        assert links[(radio, "receiver")] == "radio" and links[(radio, "host-bt")] == "radio"
    assert links[("receiver", "host-rf")] == "usb"


def test_links_join_real_regions():
    for link in ANATOMY.links:
        assert link.a in BY_ID and link.b in BY_ID, (link.a, link.b)


def test_the_engines_paths_are_regions_on_the_map():
    for rid in (*KB_PATH, *MOUSE_PATH, *LINK):
        assert rid in BY_ID, rid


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
    assert by_label["Battery life (Dell)"].startswith("Up to 36 months")
    assert by_label["Batteries in the box (Dell)"] == "2 x AAA for the keyboard, 1 x AA for the mouse"
    assert "Apr 2024" in by_label["Basis of that figure (Dell)"]
    assert by_label["Average current 36 months implies (the twin's estimate)"] == (
        "Keyboard 41.8 µA, mouse 95.1 µA at the cells")
    assert by_label["The default desk here (the twin's estimate)"] == (
        f"Keyboard {KB_MONTHS:.1f} months, mouse {MOUSE_MONTHS:.1f} months")
    assert by_label["Cell capacity, currents, usage pattern"].startswith("Not published")
    assert by_label["Low-battery threshold"] == "Not published"
    assert by_label[f"Dell Price, US, read {cells.READ_ON} (Dell)"] == PRICE == "$49.99"
    for label in by_label:
        if "estimate" not in label and label not in (
            "Cell capacity, currents, usage pattern", "Low-battery threshold",
        ):
            assert "(Dell)" in label, label


def test_both_recycled_plastic_figures_are_stated():
    """Dell's copy says up to 64%; its footnote and table say 70% and 54%."""
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Recycled plastic, marketing copy (Dell)"] == "Up to 64% post-consumer"
    assert by_label["Recycled plastic, footnote and table (Dell)"] == "Keyboard 70%, mouse 54% post-consumer"


def test_the_numbers_in_the_region_descriptions_are_the_models():
    fig = figures()
    assert f"{fig.kb_implied_ua:.1f} µA" in BY_ID["kb-cells"].description
    assert f"{KB_MONTHS:.1f} months" in BY_ID["kb-cells"].description
    assert f"{fig.mouse_implied_ua:.1f} µA" in BY_ID["mouse-cell"].description
    assert f"{MOUSE_MONTHS:.1f} months" in BY_ID["mouse-cell"].description
    assert f"{load.keyboard_awake_h_for():.1f} hours" in BY_ID["kb-controller"].description
    assert "45,000 keystrokes" in BY_ID["kb-radio"].description
    assert f"{100 * fig.keystroke_share_of_battery:.1f}%" in BY_ID["kb-radio"].description
    assert f"{load.boost_factor():.2f} mAh" in BY_ID["mouse-boost"].description
    assert f"{load.mouse_move_h_for() * 60:.0f} minutes" in BY_ID["mouse-sensor"].description
    assert load.MOUSE_MOVE_UA / load.MOUSE_IDLE_UA == 36  # "36 times" in the sensor's text
    assert "36 times" in BY_ID["mouse-sensor"].description


def test_estimates_in_the_descriptions_are_called_estimates():
    for rid in ("kb-cells", "kb-controller", "kb-radio", "mouse-cell", "mouse-boost",
                "mouse-controller", "mouse-sensor", "mouse-radio"):
        assert "twin's estimate" in BY_ID[rid].description, rid
    assert "no chemistry or capacity" in BY_ID["kb-cells"].description
    assert "does not describe the mouse's circuit" in BY_ID["mouse-boost"].description
    assert "does not say whether" in BY_ID["host-bt"].description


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
