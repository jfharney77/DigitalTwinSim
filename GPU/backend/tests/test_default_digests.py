"""Pins the default traces and summaries byte for byte (DCI series).

Every DCI spec adds behaviour as an option that is off by default. This test is
how a later change proves it: the three default workloads, on the default die,
must serialise to exactly the JSON they serialised to before any DCI work.

The digest is the sha256 of the canonical JSON (camelCase aliases, sorted keys,
compact separators) of the engine output, which is what `/api/simulate` puts on
the wire in `trace` and `summary`.

If a spec legitimately adds an optional field to `SimState` or `Summary`, do
not regenerate the digests. Add the field's JSON key and its default to
`ADDED_SINCE_BASELINE`: the key is dropped only where it still holds that
default, so the pin keeps proving that nothing else moved.
"""

from __future__ import annotations

import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.engine import analyze, attach_energy, simulate
from app.llm import analyze_llm, simulate_llm
from app.mlp import analyze_mlp, simulate_mlp
from app.models import Workload
from app.profiles import DEFAULT_PROFILE

# JSON key -> default value, for optional fields added after the baseline.
ADDED_SINCE_BASELINE: dict[str, object] = {}


def _strip(node):
    if isinstance(node, dict):
        return {
            k: _strip(v)
            for k, v in node.items()
            if not (k in ADDED_SINCE_BASELINE and v == ADDED_SINCE_BASELINE[k])
        }
    if isinstance(node, list):
        return [_strip(v) for v in node]
    return node


def digest(payload) -> str:
    canonical = json.dumps(
        _strip(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=True
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _dump(model):
    return model.model_dump(by_alias=True, mode="json")


def _run(kind: str, **extra):
    workload = Workload(kind=kind, N=4, **extra)
    if kind == "mlp_step":
        trace, _ = simulate_mlp(DEFAULT_PROFILE, workload)
        summary = analyze_mlp(DEFAULT_PROFILE, workload)
    elif kind == "llm_decode":
        trace, _ = simulate_llm(DEFAULT_PROFILE, workload)
        summary = analyze_llm(DEFAULT_PROFILE, workload)
    else:
        trace = simulate(DEFAULT_PROFILE, workload)
        summary = analyze(DEFAULT_PROFILE, workload)
    summary = attach_energy(summary, trace)
    return workload, [_dump(s) for s in trace], _dump(summary)


# (case id, kind, extra Workload fields) -> (states, trace sha256, summary sha256)
# "defaults" is the Workload model's own defaults at N=4; "ui" is what the
# simulator page requests on first load (tile size 2).
PINNED: dict[str, tuple[str, dict, int, str, str]] = {
    "matmul-defaults": (
        "matmul", {}, 8,
        "430ce9b0eafe4814a97fb5e523ed898b2648b155286f362c37342bcec367d933",
        "398d93d93594c09b91a52dbb1942c05d5095d1ccc840e8a6ea4c226547491c4d",
    ),
    "matmul-ui": (
        "matmul", {"tileSize": 2}, 30,
        "ab281b56b2248506737f64fbc04a2358d5ded63c8839acf970c6d1286d333af4",
        "47583b670091bfaf0f3b71e2cab2c7143608478722a47ccfa266b5559e0c44a9",
    ),
    "mlp_step-defaults": (
        "mlp_step", {}, 35,
        "ce8bc617b4ad9b21ed64abb5638ca7fe8e906215792fd87f979f7f01eb8fbc2b",
        "43dbbbaed2f0b1bf3dc53a134c41c27beacb2839c253ff23650591cc86a08a78",
    ),
    "mlp_step-ui": (
        "mlp_step", {"tileSize": 2}, 145,
        "87f10a4469cda65b03b6b1604659298914adb8c9d942bba16ae32fcd5ae7c519",
        "16a95f6c5c8c3ca4c7ca117f0d9f1bf28cd2257b49d1eb6bdc44e410a37e4ab9",
    ),
    "llm_decode-defaults": (
        "llm_decode", {}, 79,
        "06d186059423d0a9eaf920dedd457b79d20a596af1beb639b2048cf3bca3b685",
        "ac7b7f3b00c18b29a70a0c4300a0a2c8759a1b35a821360c02901440a442ddbf",
    ),
    "llm_decode-ui": (
        "llm_decode", {"tileSize": 2}, 343,
        "49220cb057a2a52eb4800f3808e366cbf45df3b383ee53093e752696ce01edab",
        "51b01cd74a7e68e77b5dbeaefe64e6e650af4fb9f95d1dabf2b569640c1e7dde",
    ),
}


@pytest.mark.parametrize("case", sorted(PINNED))
def test_default_trace_and_summary_are_byte_identical(case: str) -> None:
    kind, extra, states, trace_sha, summary_sha = PINNED[case]
    _, trace, summary = _run(kind, **extra)
    assert len(trace) == states
    assert digest(trace) == trace_sha, f"{case}: the default trace changed"
    assert digest(summary) == summary_sha, f"{case}: the default summary changed"


@pytest.mark.parametrize("case", sorted(PINNED))
def test_the_api_serves_the_pinned_bytes(case: str) -> None:
    """The wire carries the same trace and summary the engine produced."""
    from app.main import app

    kind, extra, _, trace_sha, summary_sha = PINNED[case]
    workload = Workload(kind=kind, N=4, **extra)
    res = TestClient(app).post(
        "/api/simulate",
        json={"profile": _dump(DEFAULT_PROFILE), "workload": _dump(workload)},
    )
    assert res.status_code == 200
    body = res.json()
    assert digest(body["trace"]) == trace_sha
    assert digest(body["summary"]) == summary_sha


def test_the_strip_only_removes_a_field_still_at_its_default(monkeypatch) -> None:
    import sys

    module = sys.modules[__name__]
    monkeypatch.setattr(module, "ADDED_SINCE_BASELINE", {"newField": None})
    base = digest([{"cycle": 1}])
    assert digest([{"cycle": 1, "newField": None}]) == base
    assert digest([{"cycle": 1, "newField": 3}]) != base


def test_the_digest_notices_a_one_field_change() -> None:
    _, trace, _ = _run("matmul")
    moved = [dict(s) for s in trace]
    moved[-1]["cycle"] += 1
    assert digest(moved) != digest(trace)
