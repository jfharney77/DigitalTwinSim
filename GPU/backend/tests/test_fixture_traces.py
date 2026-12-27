"""DCI-390: the frontend's fixture traces are the engine's, and say what the
C grid's replay assumes.

``frontend/tests/fixtures/traces.json`` is written by
``scripts/dump_fixture_traces.py``. The node tests replay it in the browser's
own code (``cellDepths``, ``rankSlice``, ``systolic``). This file keeps the
fixture honest: an engine change that alters any of those traces fails here
until the fixture is refreshed and the frontend tests are run again.

It also checks the identity on the Python side, written independently of the
TypeScript: the sum of per-cell depths, replayed the way the C grid does it,
equals ``mac_done`` at every cursor.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

from app.engine import effective_tile_size, resolve_dims, simulate
from app.models import Workload
from app.profiles import PROFILES

BACKEND = pathlib.Path(__file__).resolve().parent.parent


def _dump():
    spec = importlib.util.spec_from_file_location(
        "dump_fixture_traces", BACKEND / "scripts" / "dump_fixture_traces.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DUMP = _dump()


def test_checked_in_fixture_matches_the_engine():
    assert DUMP.FIXTURE.exists(), "run scripts/dump_fixture_traces.py"
    assert DUMP.FIXTURE.read_text() == DUMP.render(), (
        "frontend/tests/fixtures/traces.json is stale: run "
        "`.venv/bin/python scripts/dump_fixture_traces.py` in GPU/backend, "
        "then `npm test` in GPU/frontend"
    )


def test_fixture_is_plain_json_with_the_documented_columns():
    doc = json.loads(DUMP.FIXTURE.read_text())
    assert doc["columns"] == DUMP.COLUMNS
    assert [f["id"] for f in doc["fixtures"]] == [w[0] for w in DUMP.WORKLOADS]
    for f in doc["fixtures"]:
        assert all(len(row) == len(doc["columns"]) for row in f["states"])


def test_fixture_covers_serial_pipelined_tensor_rectangular_and_ragged():
    ws = [(PROFILES[p], Workload(**a)) for _, p, a in DUMP.WORKLOADS]
    assert any(w.double_buffer for _, w in ws)
    assert any(w.execution == "tensor" and w.double_buffer for _, w in ws)
    assert any(w.m or w.k_dim for _, w in ws)
    assert any(w.tile_size and w.n % w.tile_size for _, w in ws)
    # A tensor row must really take the MMA path (Generic-128 would fall back).
    for p, w in ws:
        if w.execution == "tensor":
            assert any(s.mma for s in simulate(p, w))


@pytest.mark.parametrize("fid,profile_name,args", DUMP.WORKLOADS, ids=lambda v: str(v)[:24])
def test_depth_sum_equals_mac_done_at_every_cursor(fid, profile_name, args):
    workload = Workload(**args)
    m, k, n = resolve_dims(workload)
    t = effective_tile_size(max(m, k, n), workload.tile_size)
    depth = [[0] * n for _ in range(m)]
    for cursor, s in enumerate(simulate(PROFILES[profile_name], workload)):
        if s.tile_row is not None and s.tile_col is not None:
            rows = range(s.tile_row * t, min(s.tile_row * t + t, m))
            cols = range(s.tile_col * t, min(s.tile_col * t + t, n))
            if s.phase in ("compute", "writeback"):
                d = min(s.k, k) if s.phase == "compute" else k
                for i in rows:
                    for j in cols:
                        depth[i][j] = d
        assert sum(map(sum, depth)) == s.mac_done, (fid, cursor, s.phase)
    assert all(d == k for row in depth for d in row)
