"""DCI-390: engine traces as fixtures for the frontend's replay tests.

Runs the real engine on a fixed list of workloads and writes the reduced
traces to ``frontend/tests/fixtures/traces.json``. The node tests
(``cellDepths``, ``rankSlice``, ``systolic``) read that file, so what the
browser replays is checked against what the engine counted, not against a
trace typed by hand.

    cd GPU/backend && .venv/bin/python scripts/dump_fixture_traces.py          # rewrite
    cd GPU/backend && .venv/bin/python scripts/dump_fixture_traces.py --check  # compare

``tests/test_fixture_traces.py`` rebuilds the same document in memory and fails
when the checked-in file is stale. After refreshing it, run the frontend tests
again (``npm test`` in ``GPU/frontend``).
"""

from __future__ import annotations

import json
import pathlib
import sys

BACKEND = pathlib.Path(__file__).resolve().parent.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.engine import effective_tile_size, resolve_dims, simulate  # noqa: E402
from app.models import Workload  # noqa: E402
from app.profiles import PROFILES  # noqa: E402

FIXTURE = BACKEND.parent / "frontend" / "tests" / "fixtures" / "traces.json"

# (id, profile, workload arguments). Generic-128 has no tensor units, so the
# tensor rows run on H100-SXM at fp16 (a pair the die declares).
WORKLOADS: list[tuple[str, str, dict]] = [
    ("n8-whole", "Generic-128", dict(n=8)),
    ("n8-t4", "Generic-128", dict(n=8, tile_size=4)),
    ("n10-t4-ragged", "Generic-128", dict(n=10, tile_size=4)),
    ("m8-k16-n4-t4", "Generic-128", dict(n=4, m=8, k_dim=16, tile_size=4)),
    ("n16-t8-db", "Generic-128", dict(n=16, tile_size=8, double_buffer=True)),
    ("n8-t4-col-order", "Generic-128", dict(n=8, tile_size=4, tile_order="col")),
    ("n8-t4-host", "H100-SXM", dict(n=8, tile_size=4, operands="host")),
    ("n8-tensor", "H100-SXM", dict(n=8, dtype="fp16", execution="tensor")),
    ("n16-tensor", "H100-SXM", dict(n=16, dtype="fp16", execution="tensor")),
    ("n32-tensor", "H100-SXM", dict(n=32, dtype="fp16", execution="tensor")),
    ("n20-t8-tensor-ragged", "H100-SXM",
     dict(n=20, tile_size=8, dtype="fp16", execution="tensor")),
    ("n64-t16-tensor", "H100-SXM",
     dict(n=64, tile_size=16, dtype="fp16", execution="tensor")),
    ("n64-t16-tensor-db", "H100-SXM",
     dict(n=64, tile_size=16, dtype="fp16", execution="tensor", double_buffer=True)),
    ("n64-t8-tensor-db", "H100-SXM",
     dict(n=64, tile_size=8, dtype="fp16", execution="tensor", double_buffer=True)),
    ("n64-t32-tensor", "H100-SXM",
     dict(n=64, tile_size=32, dtype="fp16", execution="tensor")),
]

# One state is one row, in this column order (kept short: the file is read by
# tests, not by people).
COLUMNS = ["phase", "k", "macDone", "tileRow", "tileCol", "kTile", "ranksPerStep", "mma"]


def build() -> dict:
    fixtures = []
    for fid, profile_name, args in WORKLOADS:
        profile = PROFILES[profile_name]
        workload = Workload(**args)
        m, k, n = resolve_dims(workload)
        t = effective_tile_size(max(m, k, n), workload.tile_size)
        trace = simulate(profile, workload)
        fixtures.append(
            {
                "id": fid,
                "profile": profile_name,
                "execution": workload.execution,
                "doubleBuffer": workload.double_buffer,
                "m": m,
                "k": k,
                "n": n,
                "tileSize": t,
                "mmaM": profile.tensor.mma_m if profile.tensor else None,
                "mmaN": profile.tensor.mma_n if profile.tensor else None,
                "mmaK": profile.tensor.mma_k if profile.tensor else None,
                "macTotal": trace[-1].mac_total,
                "states": [
                    [s.phase, s.k, s.mac_done, s.tile_row, s.tile_col, s.k_tile,
                     s.ranks_per_step, s.mma]
                    for s in trace
                ],
            }
        )
    return {"columns": COLUMNS, "fixtures": fixtures}


def render() -> str:
    doc = build()
    lines = ['{', f'  "columns": {json.dumps(doc["columns"])},', '  "fixtures": [']
    for i, f in enumerate(doc["fixtures"]):
        states = f.pop("states")
        head = json.dumps(f)[:-1]
        rows = ",\n".join("      " + json.dumps(r, separators=(",", ":")) for r in states)
        tail = "" if i == len(doc["fixtures"]) - 1 else ","
        lines.append(f'    {head}, "states": [\n{rows}\n    ]}}{tail}')
    lines += ["  ]", "}"]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    text = render()
    if "--check" in argv:
        if not FIXTURE.exists() or FIXTURE.read_text() != text:
            print(f"stale: {FIXTURE} (rerun without --check, then npm test)")
            return 1
        print(f"fresh: {FIXTURE}")
        return 0
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(text)
    print(f"wrote {FIXTURE} ({len(text)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
