"""``twinkit.mount``: the shared monitor mount record (DCI-405)."""

from __future__ import annotations

import dataclasses
from datetime import date

import pytest

import twinkit.mount as mount
from twinkit.mount import RECORDS, MountSpec, fits_vesa, in_range, lb_to_kg, problems
from twinkit.testing import assert_engine_is_pure


def test_the_first_row_is_the_u2724d():
    """Dell's U2724D page prints 9.90 lb and 14.46 lb, and 100 x 100."""
    u = RECORDS["U2724D"]
    assert (u.panel_kg, u.with_stand_kg) == (4.49, 6.56)
    assert u.vesa_mm == ((100, 100),)
    assert u.kg_converted and "9.90 lb" in u.printed and "14.46 lb" in u.printed
    assert u.read_on == date(2026, 12, 17)
    assert fits_vesa(u, (100, 100)) is True
    assert fits_vesa(u, (200, 200)) is False
    assert in_range(u, 2.2, 10.0) is True


def test_in_range_includes_both_ends():
    u = RECORDS["U2724D"]
    assert in_range(u, 4.49, 4.49)
    assert not in_range(u, 4.5, 10.0)
    assert not in_range(u, 2.2, 4.48)


def test_a_monitor_can_list_several_patterns():
    u52 = RECORDS["U5226KW"]
    assert u52.vesa_mm == ((100, 100), (200, 100), (200, 200))
    assert fits_vesa(u52, (100, 100)) and fits_vesa(u52, (200, 200))
    assert not fits_vesa(u52, (75, 75))


def test_none_means_not_stated_and_never_false():
    up = RECORDS["UP3221Q"]
    assert up.with_stand_kg is None and up.vesa_mm is None
    assert fits_vesa(up, (100, 100)) is None
    assert problems(up) == []


@pytest.mark.parametrize("model", sorted(RECORDS))
def test_every_record_is_clean_and_keyed_by_its_model(model):
    r = RECORDS[model]
    assert r.model == model
    assert problems(r) == []
    assert r.printed.strip(), "the page's own words"
    assert r.diagonal_in and r.diagonal_in > 0
    assert r.read_on <= date(2026, 12, 19)


@pytest.mark.parametrize("model", sorted(RECORDS))
def test_converted_kilograms_are_the_printed_pounds(model):
    """A converted record's kilograms are a pound figure in ``printed``."""
    r = RECORDS[model]
    if not r.kg_converted:
        assert f"({r.panel_kg} kg)" in r.printed or f"({r.panel_kg:.2f} kg)" in r.printed
        return
    import re

    pounds = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?) lbs?\b", r.printed)]
    assert r.panel_kg in {lb_to_kg(p) for p in pounds}
    if r.with_stand_kg is not None:
        assert r.with_stand_kg in {lb_to_kg(p) for p in pounds}


def test_lb_to_kg():
    assert lb_to_kg(9.90) == 4.49
    assert lb_to_kg(22.0) == 9.98
    assert lb_to_kg(28.55) == 12.95


# --- problems(): the negative cases -------------------------------------------

GOOD = RECORDS["U2724D"]


def test_a_panel_heavier_than_panel_plus_stand_is_refused():
    bad = dataclasses.replace(GOOD, panel_kg=7.0)
    assert any("more than with_stand_kg" in p for p in problems(bad))


@pytest.mark.parametrize(
    "url",
    [
        "https://www.manualslib.com/manual/1/Dell-U2724d.html",
        "https://dell.com.example.org/u2724d",
        "https://notdell.com/u2724d",
        "http://www.dell.com/en-us/shop/u2724d",
        "",
    ],
)
def test_a_source_that_is_not_dells_is_refused(url):
    bad = dataclasses.replace(GOOD, source_url=url)
    assert any("source" in p for p in problems(bad))


@pytest.mark.parametrize(
    "url",
    [
        "https://www.dell.com/en-us/shop/x",
        "https://dl.dell.com/x.pdf",
        "https://www.delltechnologies.com/asset/x.pdf",
        "https://dell.com/x",
    ],
)
def test_dells_hosts_are_accepted(url):
    assert problems(dataclasses.replace(GOOD, source_url=url)) == []


def test_other_bad_records_are_refused():
    assert problems(dataclasses.replace(GOOD, panel_kg=0))
    assert problems(dataclasses.replace(GOOD, with_stand_kg=-1))
    assert problems(dataclasses.replace(GOOD, vesa_mm=()))
    assert problems(dataclasses.replace(GOOD, vesa_mm=((100,),)))
    assert problems(dataclasses.replace(GOOD, read_on="2026-12-17"))
    assert problems("not a record")


def test_the_module_is_pure():
    assert_engine_is_pure(mount)
