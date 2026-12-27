"""The menu as Dell's page and AMD's pages list it (read 2026-12-19), and the
figures the catalog item (DCI-322) quoted, pinned beside what was read."""

from __future__ import annotations

from app import menu
from app.menu import (
    AMD_URLS,
    CPU_BY_ID,
    DEFAULT_HEATSINK_LIMIT_W,
    F_SERIES,
    LIQUID_COOLING_USD,
    MENU,
    PSU_WATTS,
    STARTING_PRICE_USD,
    fits_default_heatsink,
)
from twinkit.testing import assert_engine_is_pure

#: Cores and TDP as the catalog item listed them from the stored copy of 2026-12-11.
SPEC_CORES_TDP = {
    "9015": (8, 125), "9115": (16, 125), "9135": (16, 200), "9175f": (16, 320), "9255": (24, 200),
    "9275f": (24, 320), "9335": (32, 210), "9355p": (32, 280), "9375f": (32, 320), "9455": (48, 300),
    "9475f": (48, 400), "9535": (64, 300), "9555p": (64, 360), "9575f": (64, 400), "9655p": (96, 400),
    "9745": (128, 400), "9825": (144, 390), "9845": (160, 390),
}


def test_menu_module_is_pure():
    assert_engine_is_pure(menu)


def test_eighteen_processors_with_cores_and_tdp_exactly_as_dell_lists_them():
    assert len(MENU) == 18 == len(CPU_BY_ID)
    assert {c.id: (c.cores, c.tdp_w) for c in MENU} == SPEC_CORES_TDP
    assert menu.READ_ON == "2026-12-19"


def test_the_page_read_today_agrees_with_the_catalog_items_figures():
    assert STARTING_PRICE_USD == 11_899.01
    assert LIQUID_COOLING_USD == 851.96
    assert DEFAULT_HEATSINK_LIMIT_W == 240
    assert PSU_WATTS == (800, 1100, 1400, 1500, 2400, 3200)
    assert len(menu.FAN_TIERS) == 3
    assert menu.DIMM_SIZES_GB == (16, 32, 64, 96, 128) and menu.DIMM_MTS == 6400


def test_five_parts_fit_the_default_heat_sink_and_thirteen_do_not():
    fit = [c.id for c in MENU if fits_default_heatsink(c)]
    assert fit == ["9015", "9115", "9135", "9255", "9335"]
    assert len(MENU) - len(fit) == 13


def test_five_f_parts_at_320_to_400_w():
    assert F_SERIES == ("9175f", "9275f", "9375f", "9475f", "9575f")
    assert {CPU_BY_ID[i].tdp_w for i in F_SERIES} == {320, 400}


def test_threads_are_two_per_core_and_the_default_part_costs_nothing_extra():
    assert all(c.threads == 2 * c.cores for c in MENU)
    assert MENU[0].id == "9015" and MENU[0].price_delta_usd == 0
    assert all(c.price_delta_usd > 0 for c in MENU[1:])


def test_amd_clocks_are_ordered_base_all_core_max():
    for c in MENU:
        assert c.base_ghz <= c.all_core_ghz <= c.max_ghz, c.id


def test_the_fastest_all_core_clock_is_the_9175f_and_the_slowest_the_9845():
    assert max(MENU, key=lambda c: c.all_core_ghz).id == "9175f"
    assert min(MENU, key=lambda c: c.all_core_ghz).id == "9845"
    assert (CPU_BY_ID["9175f"].all_core_ghz, CPU_BY_ID["9575f"].all_core_ghz) == (4.55, 4.5)


def test_every_part_has_its_own_amd_page():
    assert set(AMD_URLS) == set(CPU_BY_ID)
    assert len(set(AMD_URLS.values())) == 18
    for c in MENU:
        assert c.amd_url.endswith(f"amd-epyc-{c.id}.html")
