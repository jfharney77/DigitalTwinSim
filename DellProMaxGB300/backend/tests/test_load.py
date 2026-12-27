"""DCI-279: the map stage's 240 s is a loader's pace, not the drives'."""

from __future__ import annotations

import json
import re

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import load as load_module
from app.engine import LPDDR_GB, MODEL_GB, WEIGHTS_HBM_GB, simulate
from app.leveling import resolve
from app.load import (
    BUFFERED_PARALLEL_EFF,
    DRIVE_SEQ_READ_GBPS,
    GEN5_X4_LINK_GBPS,
    LAYOUTS,
    LOADERS,
    MMAP_FAULT_GBPS,
    OS_RESERVE_GB,
    bound_by,
    case_id,
    layout_gbps,
    load_response,
    load_seconds,
    lpddr_peak_gb,
    staging_seconds,
)
from app.main import app

TRACE = simulate()
BY_PHASE = {s.phase: s for s in TRACE}
RESPONSE = load_response(TRACE)
CASES = {c.id: c for c in RESPONSE.cases}
POST_S = BY_PHASE["post"].elapsed_seconds - BY_PHASE["power"].elapsed_seconds
BOOT_S = BY_PHASE["boot"].elapsed_seconds - BY_PHASE["post"].elapsed_seconds
MAP_S = BY_PHASE["map"].elapsed_seconds - BY_PHASE["boot"].elapsed_seconds


def test_the_module_is_pure():
    assert_engine_is_pure(load_module)


def test_the_trace_stages_the_panel_compares_against():
    assert (POST_S, BOOT_S, MAP_S) == (72, 90, 240)
    assert BY_PHASE["map"].storage_read_gb == MODEL_GB == 480


def test_the_default_reproduces_the_traces_240_seconds():
    """480 GB at 2.0 GB/s, plus 220 GB staged across C2C at 900 GB/s."""
    assert staging_seconds() == pytest.approx(WEIGHTS_HBM_GB / 900)
    assert staging_seconds() == pytest.approx(0.244, abs=0.001)
    seconds = load_seconds(MODEL_GB, "mmap-faults", "one-drive")
    assert seconds == pytest.approx(240.24, abs=0.01)
    assert round(seconds) == MAP_S
    default = CASES[RESPONSE.default_id]
    assert RESPONSE.default_id == "mmap-faults.one-drive.drop"
    assert default.load_seconds == 240.2 and default.load_bound_by == "loader"
    # The default's clocks are the trace's own.
    assert [(s.phase, s.ends_at_seconds) for s in default.stages] == [
        (s.phase, s.elapsed_seconds) for s in TRACE[1:6]
    ]
    assert default.first_token_seconds == BY_PHASE["prefill"].elapsed_seconds == 407
    assert (default.longest_stage, default.longest_seconds) == ("map", 240)


def test_the_link_is_gen5_arithmetic_and_the_drive_is_under_it():
    """Dell's page (read 2026-12-19) lists PCIe Gen5 x4 drives."""
    assert GEN5_X4_LINK_GBPS == pytest.approx(15.75, abs=0.01)
    assert DRIVE_SEQ_READ_GBPS <= GEN5_X4_LINK_GBPS
    assert layout_gbps("one-drive") == 12.0 and layout_gbps("four-striped") == 48.0
    # A drive faster than its link is held to the link.
    assert layout_gbps("one-drive", drive_gbps=20.0) == pytest.approx(GEN5_X4_LINK_GBPS)


def test_parallel_readers_make_the_boot_the_longest_wait():
    one = CASES[case_id("parallel-buffered", "one-drive", True)]
    four = CASES[case_id("parallel-direct", "four-striped", True)]
    assert (one.rate_gbps, one.load_seconds, one.load_bound_by) == (11.4, 42.3, "one-drive")
    assert (four.rate_gbps, four.load_seconds, four.load_bound_by) == (45.6, 10.8, "four-drives")
    for c in (one, four):
        assert c.shorter_than_boot and c.shorter_than_post
        assert (c.longest_stage, c.longest_seconds) == ("boot", BOOT_S)
    # The clocks after the map move by exactly what the load saves.
    assert one.first_token_seconds == 407 - (240 - 42) == 209
    assert four.first_token_seconds == 407 - (240 - 11) == 178


def test_the_page_fault_loader_is_bound_by_itself_on_any_layout():
    for layout in LAYOUTS:
        assert bound_by("mmap-faults", layout) == "loader"
        assert load_seconds(MODEL_GB, "mmap-faults", layout) == pytest.approx(240.24, abs=0.01)
    # A drive slower than the loader would bind instead.
    assert bound_by("mmap-faults", "one-drive", drive_gbps=1.5) == "one-drive"


def test_the_specs_gen4_figures_beside_the_gen5_ones():
    """The spec assumed PCIe Gen4 x4 drives at 7.0 GB/s (link 7.88 GB/s): about
    72 s from one drive and about 18 s from four. Dell's page lists Gen5 x4,
    so the twin uses that; the lesson holds on either."""
    gen4_link = 16 * 4 * (128 / 130) / 8
    assert gen4_link == pytest.approx(7.88, abs=0.005)
    one = load_seconds(MODEL_GB, "parallel-buffered", "one-drive", drive_gbps=7.0, link_gbps=gen4_link)
    four = load_seconds(MODEL_GB, "parallel-direct", "four-striped", drive_gbps=7.0, link_gbps=gen4_link)
    assert one == pytest.approx(72.4, abs=0.05) and four == pytest.approx(18.3, abs=0.05)
    # Raw drive time, as the spec's title quotes it: about 69 s and 17 s.
    assert MODEL_GB / 7.0 == pytest.approx(68.6, abs=0.05)
    assert MODEL_GB / 28.0 == pytest.approx(17.1, abs=0.05)
    # On Gen4 one drive is shorter than the boot but not the 72 s POST.
    assert one < BOOT_S and one > POST_S and four < POST_S


def test_lpddr_peaks_and_which_loaders_fit():
    assert OS_RESERVE_GB == 16 and LPDDR_GB == 496
    peaks = {
        (loader, drop): lpddr_peak_gb(loader, drop)
        for loader in LOADERS for drop in (True, False)
    }
    assert peaks == {
        ("mmap-faults", True): 276,
        ("mmap-faults", False): 496,
        ("parallel-buffered", True): 276,
        ("parallel-buffered", False): 756,
        ("parallel-direct", True): 276,
        ("parallel-direct", False): 276,
    }
    for c in RESPONSE.cases:
        assert c.lpddr_peak_gb == peaks[(c.loader, c.drop_after_copy)]
        assert c.fits == (c.lpddr_peak_gb <= LPDDR_GB)
        assert c.lpddr_margin_gb == LPDDR_GB - c.lpddr_peak_gb
    misfits = [c.id for c in RESPONSE.cases if not c.fits]
    assert misfits == [
        "parallel-buffered.one-drive.keep",
        "parallel-buffered.four-striped.keep",
    ]
    # The page-fault loader that keeps every page fills the pool exactly.
    assert CASES["mmap-faults.one-drive.keep"].lpddr_margin_gb == 0


def test_every_pair_reports_a_bound_and_a_peak():
    assert len(RESPONSE.cases) == len(LOADERS) * len(LAYOUTS) * 2 == 12
    assert len(CASES) == 12
    for c in RESPONSE.cases:
        assert c.load_bound_by in {"loader", "one-drive", "four-drives"}
        assert c.load_bound_label and c.lpddr_peak_gb > 0
        assert c.load_seconds == pytest.approx(MODEL_GB / c.rate_gbps + staging_seconds(), abs=0.06)
        assert c.rate_gbps <= c.drives_gbps
        assert c.stages[-1].ends_at_seconds == c.first_token_seconds


def test_the_efficiency_estimate_does_not_change_the_lesson():
    for eff in (0.7, 0.8, 0.9, 1.0):
        for drive in (5.0, 7.0, 12.0, 14.0):
            assert MODEL_GB / (eff * drive) + staging_seconds() < MAP_S
    # One drive beats the 90 s boot whenever it delivers more than 5.35 GB/s.
    assert MODEL_GB / (BOOT_S - staging_seconds()) == pytest.approx(5.35, abs=0.01)
    assert BUFFERED_PARALLEL_EFF * DRIVE_SEQ_READ_GBPS > 5.35
    assert MMAP_FAULT_GBPS < 5.35


def test_the_route_serves_every_level_and_the_trace_is_untouched():
    client = TestClient(app)
    before = client.get("/api/inference").json()
    bodies = [client.get(f"/api/load?level={n}") for n in range(1, 6)]
    assert all(b.status_code == 200 for b in bodies)
    summaries = [b.json()["summary"] for b in bodies]
    assert len(set(summaries)) == 5
    assert len(summaries[0]) > len(summaries[4])
    assert bodies[2].json()["summary"] == RESPONSE.summary == resolve(RESPONSE.summary, 3)
    assert {k: v for k, v in bodies[0].json().items() if k not in ("summary", "memoryNote")} == {
        k: v for k, v in bodies[4].json().items() if k not in ("summary", "memoryNote")
    }
    assert client.get("/api/inference").json() == before
    assert all(s["explicitCopiesGb"] == 0 for s in before["trace"])


def test_no_catalog_or_load_text_blames_the_drives_for_minutes():
    client = TestClient(app)
    bad = re.compile(r"minutes to read|bounded by these drives|even from four drives", re.I)
    for route in ("catalog", "load"):
        for level in range(1, 6):
            text = json.dumps(client.get(f"/api/{route}?level={level}").json(), ensure_ascii=False)
            assert not bad.search(text), (route, level)
            assert "Gen4" not in text, (route, level)
