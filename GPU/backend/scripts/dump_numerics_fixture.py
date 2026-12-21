"""DCI-388: rounded replays as fixtures for the frontend's lookup tests.

Runs the real engine and the real replay on a short list of workloads and
writes ``frontend/tests/fixtures/numerics.json``: the reduced trace, the
operands, the per-cell partial sums and the per-state wrong-cell counts.
``frontend/tests/numerics.test.mjs`` rebuilds the counts from the partials
and the C grid's own depths, so what the page shows in C is checked against
what the replay counted.

    cd GPU/backend && .venv/bin/python scripts/dump_numerics_fixture.py          # rewrite
    cd GPU/backend && .venv/bin/python scripts/dump_numerics_fixture.py --check  # compare

``tests/test_numerics.py`` fails when the checked-in file is stale.
"""

from __future__ import annotations

import json
import pathlib
import sys

BACKEND = pathlib.Path(__file__).resolve().parent.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.engine import effective_tile_size, resolve_dims, simulate  # noqa: E402
from app.matrices import make_operands  # noqa: E402
from app.models import Workload  # noqa: E402
from app.numerics import replay  # noqa: E402
from app.profiles import PROFILES  # noqa: E402

FIXTURE = BACKEND.parent / "frontend" / "tests" / "fixtures" / "numerics.json"

# (id, profile, workload arguments, accumulator, chunk_sum)
CASES: list[tuple[str, str, dict, str, bool]] = [
    ("n16-t4-bf16", "Generic-128", dict(n=16, tile_size=4, dtype="bf16"), "bf16", False),
    ("n12-ragged-db-bf16", "Generic-128",
     dict(n=12, m=10, k_dim=20, tile_size=8, double_buffer=True, dtype="bf16"), "bf16", False),
    ("n16-fp16-exact", "Generic-128", dict(n=16, tile_size=8, dtype="fp16"), "fp16", False),
    ("n32-t8-tensor-chunk", "H100-SXM",
     dict(n=32, tile_size=8, dtype="bf16", execution="tensor"), "bf16", True),
    ("n32-tensor-running", "H100-SXM",
     dict(n=32, dtype="bf16", execution="tensor"), "bf16", False),
]


def build() -> dict:
    fixtures = []
    for fid, profile_name, args, acc, chunk_sum in CASES:
        workload = Workload(**args)
        m, k, n = resolve_dims(workload)
        t = effective_tile_size(max(m, k, n), workload.tile_size)
        trace = simulate(PROFILES[profile_name], workload)
        a, b = make_operands(workload.n, workload.seed, m=workload.m, k=workload.k_dim)
        r = replay(trace, a, b, t, workload.dtype, acc, chunk_sum)
        fixtures.append({
            "id": fid, "acc": acc, "chunkSum": chunk_sum, "m": m, "k": k, "n": n,
            "tileSize": t, "a": a, "b": b,
            "chunkEnds": r["chunk_ends"], "partials": r["partials"],
            "wrongCells": r["wrong_cells"], "wrongCellsFinal": r["wrong_cells_final"],
            "worstCell": list(r["worst_cell"]) if r["worst_cell"] else None,
            "states": [[s.phase, s.k, s.tile_row, s.tile_col] for s in trace],
        })
    return {"columns": ["phase", "k", "tileRow", "tileCol"], "fixtures": fixtures}


def render() -> str:
    return json.dumps(build(), separators=(",", ":")) + "\n"


def main(argv: list[str]) -> int:
    text = render()
    if "--check" in argv:
        if not FIXTURE.exists() or FIXTURE.read_text() != text:
            print(f"stale: {FIXTURE} (rerun without --check, then npm test)")
            return 1
        print(f"fresh: {FIXTURE}")
        return 0
    FIXTURE.write_text(text)
    print(f"wrote {FIXTURE} ({len(text)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
