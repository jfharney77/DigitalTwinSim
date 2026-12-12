"""The traces that existed before the flash write-amplification model
(DCI-023) are pinned here, digest by digest.

The flash model is an optional scenario input (``Scenario.flash``) that is
off unless a scenario asks for it, so every scenario that predates it must
keep its numbers. The digest covers the field set ``SimState`` had before
the model was added (``OLD_FIELDS``): new fields may appear beside them, but
no old value may move. The digests in ``trace_digests.json`` were written
from the engine as it stood before the first flash edit.

To regenerate after a deliberate, reported change:
``python3 PhysicsStorage/backend/tests/test_trace_digests.py --write``
(from the repo root, with the backend on the path as pytest has it).
"""

from __future__ import annotations

import hashlib
import json
import pathlib

from app.engine import simulate
from app.labs import GAMING_ATTEMPTS, LABS, REFERENCE_SOLUTIONS
from app.models import Scenario
from app.presets import CONFIG_PRESETS, GUIDED_SCENARIOS, WORKLOAD_PRESETS

HERE = pathlib.Path(__file__).resolve().parent
DIGESTS = HERE / "trace_digests.json"

#: SimState as it was before DCI-023, in wire (camelCase) names.
OLD_FIELDS = (
    "tH", "online", "rawTb", "usableTb", "effectiveTb", "usedTb",
    "snapshotTb", "usedPct", "reductionRatio", "capacityAlert",
    "iopsCapacityK", "iopsDeliveredK", "iopsDemandK", "throughputGbs",
    "latencyMs", "p99Ms", "utilizationPct", "cacheHitPct", "saturated",
    "unitsOnline", "rebuilding", "rebuildPct", "rebuildHoursLeft",
    "exposure", "lastRebuildH", "srdfLatencyMs", "rpoSeconds",
    "poolUtilPct", "gpuIdleDueToDataPct", "regionLoad",
)

OLD_SUMMARY_FIELDS = (
    "peakLatencyMs", "steadyLatencyMs", "minDeliveredRatio", "hoursSaturated",
    "rebuildHours", "finalUsedPct", "dataSurvived",
)

#: Labs that existed before the model. Later labs turn the model on and are
#: pinned by their own tests.
OLD_LABS = ("size-for-the-survivor", "burst-fits-the-pipe", "win-the-rebuild-race")
OLD_GUIDED = (
    "find-the-knee", "controller-failover", "snapshot-bill", "sync-distance",
    "async-rpo", "scale-out-rebuild", "network-is-the-array",
    "immutable-bucket", "right-size-the-mix",
)


#: Config presets that existed before the model. Later presets (DCI-087's
#: PowerStore 3200Q pair) are additive and pinned by their own tests.
OLD_PRESETS = ("powerstore", "powermax", "powerscale", "objectscale",
               "powerflex", "exascale")


def pinned_scenarios() -> dict[str, Scenario]:
    out: dict[str, Scenario] = {}
    guided = {g.id: g for g in GUIDED_SCENARIOS}
    old_presets = [cp for cp in CONFIG_PRESETS if cp.id in OLD_PRESETS]
    for gid in OLD_GUIDED:
        out[f"guided/{gid}"] = guided[gid].scenario
    for cp in old_presets:
        for wp in WORKLOAD_PRESETS:
            out[f"preset/{cp.id}/{wp.id}"] = Scenario(
                config=cp.config, workload=wp.workload, duration_h=168)
    # A long fill: the run where a fill-dependent ceiling would show most.
    for cp in old_presets:
        wl = WORKLOAD_PRESETS[0].workload.model_copy(
            update={"ingest_tb_day": 100.0, "snapshots_per_day": 24})
        out[f"fill/{cp.id}"] = Scenario(config=cp.config, workload=wl, duration_h=2160)
    labs = {lab.id: lab for lab in LABS}
    for lid in OLD_LABS:
        out[f"lab/{lid}/start"] = Scenario.model_validate(labs[lid].start)
        out[f"lab/{lid}/reference"] = REFERENCE_SOLUTIONS[lid]
        for name, scn in GAMING_ATTEMPTS[lid].items():
            out[f"lab/{lid}/gaming/{name}"] = scn
    return out


def digest(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    payload = {
        "trace": [
            {k: v for k, v in s.model_dump(by_alias=True).items() if k in OLD_FIELDS}
            for s in trace
        ],
        "log": [e.model_dump(by_alias=True) for e in log],
        "summary": {
            k: v for k, v in summary.model_dump(by_alias=True).items()
            if k in OLD_SUMMARY_FIELDS
        },
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def test_old_fields_are_all_still_on_the_state():
    trace, _, _ = simulate(Scenario(duration_h=6))
    dumped = trace[0].model_dump(by_alias=True)
    assert set(OLD_FIELDS) <= set(dumped)


def test_every_trace_that_predates_the_flash_model_is_byte_identical():
    pinned = json.loads(DIGESTS.read_text(encoding="utf-8"))
    scenarios = pinned_scenarios()
    assert set(pinned) == set(scenarios), "the pinned set and the scenario set differ"
    assert len(pinned) >= 80
    moved = [name for name, scn in scenarios.items() if digest(scn) != pinned[name]]
    assert not moved, f"traces that predate the flash model changed: {moved}"


def test_scenarios_that_predate_the_model_leave_it_off():
    for name, scn in pinned_scenarios().items():
        assert scn.flash is None, name


if __name__ == "__main__":
    import sys

    if "--write" in sys.argv:
        DIGESTS.write_text(
            json.dumps({k: digest(v) for k, v in pinned_scenarios().items()},
                       indent=1, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(f"wrote {DIGESTS}")
