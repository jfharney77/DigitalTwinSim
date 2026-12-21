"""The contrast with the R6715 is that twin's own numbers. Its engine is read
in a separate interpreter, because both backends call their package ``app``."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

from app import product
from app.engine import contrast

REPO = pathlib.Path(__file__).resolve().parents[3]
PROGRAM = """
import json
from app.engine import CHANNEL_COUNT, ONE_DPC_MTS, RDIMMS, SLOTS_TOTAL, evaluate, slots_for
row = lambda p: [p.capacity_gb, p.bus_mts, p.bandwidth_gbps]
print(json.dumps({
    "channels": CHANNEL_COUNT, "slots": SLOTS_TOTAL, "one": ONE_DPC_MTS,
    "two": {gb: d.two_dpc_mts for gb, d in RDIMMS.items()},
    "one_rows": [row(evaluate(slots_for(CHANNEL_COUNT), gb)) for gb in sorted(RDIMMS)],
    "two_rows": [row(evaluate(slots_for(SLOTS_TOTAL), gb)) for gb in sorted(RDIMMS)],
}))
"""


def _r6715() -> dict:
    backend = REPO / "DellPowerEdgeR6715" / "backend"
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(backend), str(REPO)])}
    out = subprocess.run([sys.executable, "-c", PROGRAM], cwd=backend, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_the_successors_constants_and_rows_have_not_drifted():
    theirs = _r6715()
    assert theirs["channels"] == product.SUCCESSOR_CHANNELS and theirs["slots"] == product.SUCCESSOR_SLOTS
    assert theirs["one"] == product.SUCCESSOR_ONE_DPC_MTS
    assert {int(k): v for k, v in theirs["two"].items()} == product.SUCCESSOR_TWO_DPC_MTS
    lines = {ln.id: [[p.capacity_gb, p.mts, p.ceiling_gbs] for p in ln.points] for ln in contrast().lines}
    assert lines["r6715-one"] == theirs["one_rows"] and lines["r6715-two"] == theirs["two_rows"]


def test_1536_gb_three_ways():
    at = {ln.id: p.ceiling_gbs for ln in contrast().lines for p in ln.points if p.capacity_gb == 1536}
    assert at == {"r6615": 460.8, "r6715-one": 499.2, "r6715-two": 384.0}


def test_this_servers_line_is_flat():
    line = contrast().lines[0]
    assert {p.ceiling_gbs for p in line.points} == {460.8} and len(line.points) == 6


def test_the_link_is_the_registered_port():
    ports = json.loads((REPO / "ports.json").read_text())
    flat = json.dumps(ports)
    assert all(ln.twin_port == 5287 for ln in contrast().lines[1:]) and '"frontend": 5287' in flat
