"""Geometry/data invariants for the KM746 map."""

import json
import pathlib
from typing import get_args

import pytest

from app import cell
from app.anatomy import ANATOMY, PRICE, UNITS_PER_VOLT
from app.engine import CHARGE_PATH, USE_PATH, cell_figures, simulate
from app.models import RegionKind

EXPECTED_KINDS = set(get_args(RegionKind))
BY_ID = {r.id: r for r in ANATOMY.regions}


def _of(kind: str):
    return [r for r in ANATOMY.regions if r.kind == kind]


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


def test_zones_are_supply_keyboard_desk():
    assert {r.zone for r in ANATOMY.regions} == {"supply", "keyboard", "desk"}
    assert [r.id for r in _zone("supply")] == ["usb-source"]
    assert {r.id for r in _zone("desk")} == {"mouse", "receiver"}


def test_the_cell_is_two_bands_whose_heights_are_its_two_voltage_spans():
    """The geometry lesson: the usable band is 1.7 V tall and the floor is
    1.0 V tall, on one scale, stacked with the cut-off as the line between."""
    top, floor = BY_ID["cell"], BY_ID["cell-floor"]
    assert [r.id for r in _of("store")] == ["cell", "cell-floor"]
    assert (top.x, top.w) == (floor.x, floor.w)
    assert top.y + top.h == floor.y
    assert top.h == pytest.approx((cell.V_MAX - cell.V_CUT) * UNITS_PER_VOLT)
    assert floor.h == pytest.approx(cell.V_CUT * UNITS_PER_VOLT)
    # 37% of the height holds 14% of the energy.
    assert floor.h / (top.h + floor.h) == pytest.approx(cell.V_CUT / cell.V_MAX)


def test_charge_enters_at_the_floor_and_the_converter_draws_from_the_band_above():
    into_cell = [l for l in ANATOMY.links if l.b in ("cell", "cell-floor")]
    assert [(l.a, l.b, l.kind) for l in into_cell] == [("charge-circuit", "cell-floor", "charge")]
    out = [l for l in ANATOMY.links if l.a in ("cell", "cell-floor")]
    assert {(l.a, l.b, l.kind) for l in out} == {
        ("cell", "boost", "discharge"), ("cell-floor", "leak", "leak"),
    }


def test_the_energy_path_runs_left_to_right():
    order = ["usb-source", "usb-c", "charge-circuit", "cell", "boost", "controller"]
    for a, b in zip(order, order[1:]):
        assert BY_ID[a].x + BY_ID[a].w <= BY_ID[b].x, (a, b)
    for l in ANATOMY.links:
        if l.kind in ("charge", "discharge", "power"):
            assert BY_ID[l.a].x + BY_ID[l.a].w <= BY_ID[l.b].x, (l.a, l.b)


def test_the_leak_sits_under_the_cell_and_nothing_feeds_it_but_the_cell():
    leak, floor = BY_ID["leak"], BY_ID["cell-floor"]
    assert (leak.x, leak.w) == (floor.x, floor.w) and leak.y >= floor.y + floor.h
    assert [l.a for l in ANATOMY.links if l.b == "leak"] == ["cell-floor"]


def test_the_converter_feeds_all_three_electronics_blocks():
    fed = {l.b for l in ANATOMY.links if l.a == "boost"}
    assert fed == {"keys", "controller", "radio"}
    assert [(l.b, l.kind) for l in ANATOMY.links if l.a == "radio"] == [("receiver", "radio")]


def test_links_join_real_regions():
    for l in ANATOMY.links:
        assert l.a in BY_ID and l.b in BY_ID, (l.a, l.b)


def test_the_engines_paths_are_regions_on_the_map():
    assert set(CHARGE_PATH) | set(USE_PATH) <= set(BY_ID)
    lit = {rid for s in simulate() for rid in s.active_regions}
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
    assert by_label["Keyboard run time (Dell)"] == "Up to 3 months"
    assert by_label["Turbo charge (Dell)"] == "5 seconds for a full day's use"
    assert by_label["Charging (Dell)"].endswith("700 to 820 mA")
    assert by_label["Cell the 3 months implies (the twin's estimate)"].startswith("About 223 F")
    assert by_label["Capacitance, cell voltage, leakage, power draw"].startswith("Not published")
    assert by_label["Full-charge time"] == "Not published"
    assert by_label[f"Dell Price, US, read {cell.READ_ON} (Dell)"] == PRICE == "$94.99"
    for label in by_label:
        if "estimate" not in label and label not in (
            "Capacitance, cell voltage, leakage, power draw", "Full-charge time",
            "The year in the drawer",
        ):
            assert "(Dell" in label, label


def test_both_mouse_run_times_are_stated():
    by_label = {s.label: s.value for s in ANATOMY.stats}
    assert by_label["Mouse run time (Dell, marketing copy)"] == "1.5 months"
    assert by_label["Mouse run time (Dell, specification table)"] == "2 months"
    assert "tbd in P3" in by_label["Mouse charging (Dell)"]
    assert "1.5 months" in BY_ID["mouse"].description and "2 months" in BY_ID["mouse"].description


def test_the_numbers_in_the_region_descriptions_are_the_engines():
    fig = cell_figures()
    cut = simulate()[3]
    no_leak = cell.runtime_days(fig.capacitance_f, fig.load_uw / 1e6, cell.BOOST_ETA, None)
    assert f"about {fig.capacitance_f:.0f} F" in BY_ID["cell"].description
    assert f"about {fig.usable_full_j:.0f} J" in BY_ID["cell"].description
    share = fig.usable_full_j / (fig.usable_full_j + fig.below_cutoff_full_j)
    assert f"{100 * share:.0f}% of the energy" in BY_ID["cell"].description
    assert f"about {fig.below_cutoff_full_j:.0f} J" in BY_ID["cell-floor"].description
    assert "14% of the cell's energy" in BY_ID["cell-floor"].description
    assert f"about {cut.leaked_j:.0f} J" in BY_ID["leak"].description
    assert f"about {no_leak:.0f} days" in BY_ID["leak"].description
    assert "0.19 Wh" in {s.label: s.value for s in ANATOMY.stats}[
        "Cell the 3 months implies (the twin's estimate)"]
    assert f"{fig.usable_full_wh:.2f}" == "0.19"


def test_estimates_in_the_descriptions_are_called_estimates():
    for rid in ("charge-circuit", "cell-floor", "leak", "boost", "keys"):
        assert "twin's estimate" in BY_ID[rid].description, rid
    assert "publishes no capacitance" in BY_ID["cell"].description
    assert "does not publish the voltage" in BY_ID["controller"].description
    assert "does not say whether" in BY_ID["usb-c"].description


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
