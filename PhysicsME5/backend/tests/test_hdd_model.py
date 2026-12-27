"""DCI-278: the drive model's served tables, pinned three ways.

1. The pinned tables are what ``twinkit.hdd`` computes (a sample rebuilt
   exactly; the model is deterministic).
2. An independent implementation, ``tools/hdd_stripe_tables.py`` (standard
   library only, its own random numbers, layout walk and quadrature), agrees:
   exactly on the layout, within 0.1% on the closed forms and within 2% on
   the simulated rates.
3. The spec's own figures are pinned beside the real ones where they differ.

Nothing here touches the engine: ``test_trace_pins.py`` and the golden
digests show every existing trace is unchanged.
"""

from __future__ import annotations

import importlib.util
import random
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import hddmodel
from app.constants import CONSTANTS
from app.hddmodel import DRIVE, DRIVE_MODEL, PINNED_CHUNKS, PINNED_DEGRADED, PINNED_IOPS
from app.main import app
from twinkit import hdd
from twinkit.hdd import KIB, MIB, StripeSet
from twinkit.testing import assert_engine_is_pure

TOOL_PATH = Path(__file__).resolve().parents[3] / "tools" / "hdd_stripe_tables.py"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("hdd_stripe_tables", TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BY = {(c, s, r): (m, h) for c, s, r, m, h in PINNED_CHUNKS}


# --- 1. The pins are the model's own output ---------------------------------

def test_the_module_is_pure():
    assert_engine_is_pure(hddmodel, also_ban=("random",))


def test_pinned_iops_are_recomputed_exactly():
    assert hddmodel.recompute_iops() == PINNED_IOPS


@pytest.mark.parametrize("cell", [
    (2 * MIB, 64 * KIB, 16), (2 * MIB, MIB, 16), (2 * MIB, 64 * KIB, 1), (4 * MIB, MIB, 2)])
def test_pinned_chunk_cells_are_recomputed_exactly(cell):
    assert hddmodel.recompute_cell(*cell) == BY[cell]


def test_a_pinned_degraded_cell_is_recomputed_exactly():
    strip, readers, failed, mbs, half = PINNED_DEGRADED[10]
    assert (strip, readers, failed) == (MIB, 16, 1)
    assert hddmodel.recompute_cell(2 * MIB, strip, readers, failed) == (mbs, half)


def test_the_grid_is_complete():
    assert len(PINNED_CHUNKS) == 2 * 2 * 7
    assert len(PINNED_DEGRADED) == 2 * 2 * 3
    # The healthy rows of the degraded table are the grid's own cells.
    for strip, readers, failed, mbs, _ in PINNED_DEGRADED:
        if failed == 0:
            assert BY[(2 * MIB, strip, readers)][0] == mbs


# --- 2. The independent implementation agrees --------------------------------

def test_the_tool_shares_no_code_with_the_model(tool):
    source = TOOL_PATH.read_text()
    assert "twinkit" not in source.replace("``twinkit/hdd.py``", "")
    assert "import app" not in source and "from app" not in source


def test_layout_agrees_exactly(tool):
    rnd = random.Random(11)
    for strip in (64 * KIB, 256 * KIB, MIB):
        for failed in (0, 1, 2):
            s = StripeSet(DRIVE, 12, 2, strip, failed)
            for _ in range(150):
                start = rnd.randrange(0, 10**13)
                size = rnd.randrange(1, 9 * MIB)
                ours = {p.drive: (p.offset, p.offset + p.span)
                        for p in hdd.chunk_parts(s, start, size)}
                theirs = tool.reads_for_chunk(12, strip, start, size, tuple(range(failed)))
                assert ours == theirs


def test_closed_forms_agree_with_the_tools_quadrature(tool):
    d = tool.Drive()
    assert tool.mean_seek_s(d, 300) * 1000 == pytest.approx(hdd.mean_seek_ms(DRIVE), rel=1e-3)
    assert tool.mean_seek_uniform_arm_s(d, 300) * 1000 == pytest.approx(
        hdd.mean_seek_uniform_stroke_ms(DRIVE), rel=1e-3)
    assert tool.streaming_bps(d, 4000) / 1e6 == pytest.approx(hdd.streaming_mbs(DRIVE), rel=1e-6)
    assert d.bps_of_byte(d.size) / 1e6 == pytest.approx(hdd.streaming_mbs(DRIVE, 1.0))


def test_single_drive_iops_agree(tool):
    d = tool.Drive()
    for size, row in PINNED_IOPS.items():
        for queue, pinned in zip(hddmodel.QUEUES, row):
            if queue in (1, 16):
                theirs = tool.single_drive_iops(d, size, queue, seed=5, served=8000, warm=800)
                assert theirs == pytest.approx(pinned, rel=0.02)


@pytest.mark.parametrize("cell", [
    (2 * MIB, 64 * KIB, 1), (2 * MIB, 64 * KIB, 16), (2 * MIB, MIB, 1),
    (2 * MIB, MIB, 16), (4 * MIB, 64 * KIB, 64), (4 * MIB, MIB, 4)])
def test_chunk_rates_agree(tool, cell):
    """The full 10-seed grids agree within 0.6% (spec_hdd_positioning.md);
    one seed of 2,000 chunks is held to 2%."""
    chunk, strip, readers = cell
    theirs = tool.chunk_rate_bps(tool.Drive(), 12, strip, chunk, readers, seed=3,
                                 measured=2000, warm=400) / 1e6
    assert theirs == pytest.approx(BY[cell][0], rel=0.02)


def test_degraded_rates_agree(tool):
    for strip, readers, failed, mbs, _ in PINNED_DEGRADED:
        if failed and readers == 16:
            theirs = tool.chunk_rate_bps(tool.Drive(), 12, strip, 2 * MIB, readers, seed=3,
                                         measured=2000, warm=400,
                                         dead=tuple(range(failed))) / 1e6
            assert theirs == pytest.approx(mbs, rel=0.02)


# --- 3. The findings, and the spec's figures beside the real ones ------------

def test_the_two_findings():
    small = {r: BY[(2 * MIB, 64 * KIB, r)][0] for r in hddmodel.GRID_READERS}
    big = {r: BY[(2 * MIB, MIB, r)][0] for r in hddmodel.GRID_READERS}
    assert small[1] > big[1]                      # one reader: small strips win
    assert big[2] > small[2]                      # the crossover is before two
    assert DRIVE_MODEL.crossover_readers == 2
    assert big[16] / small[16] == pytest.approx(2.3, abs=0.05)
    for series in (small, big):                   # more readers never read less
        assert list(series.values()) == sorted(series.values())
    assert DRIVE_MODEL.streaming.set_mbs == 2066
    assert DRIVE_MODEL.streaming.set_mbs / small[16] == pytest.approx(8.8, abs=0.05)


def test_spec_figures_beside_the_real_ones():
    """The spec used a 270 MB/s outer rate and a uniform-arm mean seek. The
    Exos X20 datasheet says 285 MB/s, and random bytes crowd the outer tracks."""
    spec = {"mean_seek_ms": 8.77, "qd1_iops": 77, "set_gbs": 1.96,
            "chunk_2m_64k_16": 236, "chunk_2m_1m_16": 540, "streaming_mean": 196}
    assert hdd.mean_seek_uniform_stroke_ms(DRIVE) == pytest.approx(spec["mean_seek_ms"], abs=0.005)
    assert hdd.mean_seek_ms(DRIVE) == pytest.approx(8.63, abs=0.005)
    assert hdd.iops_qd1(DRIVE, 4 * KIB) == pytest.approx(78.0, abs=0.05)
    assert round(1000 / (spec["mean_seek_ms"] + 60000 / 7200 / 2)) == spec["qd1_iops"]
    assert hdd.streaming_mbs(hdd.SPEC_SCRATCH) == pytest.approx(spec["streaming_mean"], abs=0.3)
    assert 10 * hdd.streaming_mbs(hdd.SPEC_SCRATCH) / 1000 == pytest.approx(spec["set_gbs"], abs=0.005)
    assert BY[(2 * MIB, 64 * KIB, 16)][0] == pytest.approx(spec["chunk_2m_64k_16"], rel=0.01)
    assert BY[(2 * MIB, MIB, 16)][0] == pytest.approx(spec["chunk_2m_1m_16"], rel=0.01)
    # The spec says a 2 MiB chunk touches ten drives; it touches twelve.
    assert DRIVE_MODEL.chunks[0].drives_touched == 12.0


def test_datasheet_figures_are_reproduced_within_fifteen_percent():
    checks = {c.published: c for c in DRIVE_MODEL.datasheet}
    assert set(checks) == {168, 212}
    assert checks[168].model == 162.7 and checks[168].diff_pct == -3.2
    assert checks[212].model == 198.5 and checks[212].diff_pct == -6.4
    assert all(abs(c.diff_pct) < 15 for c in checks.values())
    assert DRIVE.rpm == 7200 and DRIVE.r_out_mbs == 285.0


def test_the_engines_constants_are_untouched_and_shown_beside_the_model():
    assert CONSTANTS["hdd_72k_iops"].value == 80
    assert CONSTANTS["hdd_72k_latency_ms"].value == 10.0
    iops, latency = DRIVE_MODEL.twin_constants
    assert (iops.constant, iops.derived, iops.diff_pct) == (80, 78.0, 2.6)
    assert (latency.constant, latency.derived, latency.diff_pct) == (10.0, 12.82, -22.0)


def test_the_fits_report_their_error():
    exps = {q.size_bytes: (q.exponent, q.fit_worst_pct) for q in DRIVE_MODEL.queue}
    assert exps == {4 * KIB: (0.266, 1.1), 256 * KIB: (0.228, 1.2), MIB: (0.174, 2.2)}
    # The two-limit closed form is good at one reader and poor elsewhere.
    for c in DRIVE_MODEL.chunks:
        if c.readers == 1:
            assert abs(c.estimate_error_pct) <= 2.0
        assert c.estimate_error_pct > -1.0
    assert DRIVE_MODEL.estimate_worst_pct == 53.7


def test_full_read_days():
    cell = next(c for c in DRIVE_MODEL.chunks
                if (c.chunk_bytes, c.strip_bytes, c.readers) == (2 * MIB, 64 * KIB, 16))
    assert cell.full_read_days == pytest.approx(200e12 / 235.8e6 / 86400, abs=0.005)
    assert cell.full_read_days == 9.82
    assert DRIVE_MODEL.streaming.full_read_days == 1.12


# --- The route ----------------------------------------------------------------

def test_the_route_serves_the_model_at_every_level():
    client = TestClient(app)
    texts = set()
    for level in range(1, 6):
        r = client.get(f"/api/drive-model?level={level}")
        assert r.status_code == 200
        body = r.json()
        assert len(body["chunks"]) == 28
        assert body["chunks"][4]["mbs"] == 235.8
        assert body["twinConstants"][0]["diffPct"] == 2.6
        texts.add(body["summary"])
    assert len(texts) == 5
    assert client.get("/api/drive-model").json()["summary"] == DRIVE_MODEL.summary
