"""Digest pins: the traces that existed before DCI-046 and DCI-008.

Both specs add optional fields (which drives a rebuild reads; the durability
read-out) and neither may move a number an existing scenario already emitted.
Each digest below was taken from the engine *before* those edits, over the
fields that existed then, so a change to any old number fails here by name.

The new fields are left out of the digest on purpose: they are additions.
To re-pin after a deliberate change, run this file with ``PIN_PRINT=1`` and
copy the printed table; say in the commit which numbers moved.
"""

from __future__ import annotations

import hashlib
import json
import os

import pytest

from app.engine import simulate
from app.labs import GAMING_ATTEMPTS, LABS, REFERENCE_SOLUTIONS
from app.models import Scenario
from app.presets import GUIDED_SCENARIOS, OLTP

# Fields added after the pins were taken. They are not part of the old trace.
NEW_STATE_FIELDS = {
    "rebuild_target", "rebuild_replaces", "rebuild_reads",
    # DCI-089 (ADAPT) and DCI-094 (read cache): additions, zero or None on
    # every build that uses neither.
    "rebuild_distributed", "spare_space_drives",
    "cache_hit_ratio", "cache_warm_pct", "cache_promote_mbps",
    "cache_read_kiops", "read_latency_ms",
    # TI-141 (write cache): additions. TI-141 also moved latency_ms and
    # peak_latency_ms on purpose, so those pins were taken again.
    "write_latency_ms", "write_cache_mode", "cache_dirty_pct",
}
NEW_SUMMARY_FIELDS = {"durability", "adapt", "read_cache"}


def _cases() -> dict[str, Scenario]:
    cases = {"default": Scenario(workload=OLTP)}
    for g in GUIDED_SCENARIOS:
        cases[f"guided:{g.id}"] = g.scenario
    for lab in LABS:
        cases[f"lab-start:{lab.id}"] = Scenario.model_validate(
            lab.start if isinstance(lab.start, dict) else lab.start.model_dump()
        )
    for lab_id, sc in REFERENCE_SOLUTIONS.items():
        cases[f"lab-reference:{lab_id}"] = sc
    for lab_id, attempts in GAMING_ATTEMPTS.items():
        for trick, sc in attempts.items():
            cases[f"lab-gaming:{lab_id}:{trick}"] = sc
    return cases


def digest(scenario: Scenario) -> str:
    trace, log, summary = simulate(scenario)
    payload = {
        "trace": [s.model_dump(exclude=NEW_STATE_FIELDS) for s in trace],
        "log": [e.model_dump() for e in log],
        "summary": summary.model_dump(exclude=NEW_SUMMARY_FIELDS),
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


PINS: dict[str, str] = {
    "default": "bfe2f675d5443a19",
    "guided:controller-failover": "762b5681db6172eb",
    "guided:mirror-rebuild": "d2a8595261625a6b",  # new with DCI-046
    "guided:flash-ceiling": "1554f426514b699a",
    "guided:rebuild-20tb": "e5d6fe814068896b",
    "guided:second-failure": "c75befa076419fbc",
    "guided:write-penalty": "81dbf269371f8977",
    "lab-gaming:close-the-window:24 bays of 7.2k that do not fit": "0a06baf3c1497f9e",
    "lab-gaming:close-the-window:buy SSDs": "35c574c2237342ba",
    "lab-gaming:close-the-window:fail the drive at the end": "fbc4d91088487e01",
    "lab-gaming:close-the-window:idle through the rebuild, load later": "53e903ca36e3b224",
    "lab-gaming:close-the-window:no failure": "f65228f8eb078711",
    "lab-gaming:close-the-window:no spare, so nothing to wait for": "a96c8d3eefbf9968",
    "lab-gaming:close-the-window:short run": "8d65876f6cc48283",
    "lab-gaming:close-the-window:small drives, no capacity": "9ce8081521334d03",
    "lab-gaming:close-the-window:zero load": "ca4fa275931421ef",
    "lab-gaming:pay-the-write-tax:10k drives that do not exist": "e9ac9262212daa8b",
    "lab-gaming:pay-the-write-tax:all reads": "570c18d1e8268634",
    "lab-gaming:pay-the-write-tax:buy SSDs": "7cda1090b535a7c9",
    "lab-gaming:pay-the-write-tax:drop the spare": "cb4763ab8fa821d0",
    "lab-gaming:pay-the-write-tax:overdrive a saturated array": "c879af7312b2b972",
    "lab-gaming:pay-the-write-tax:short run": "8eb5b98d99cfbdbf",
    "lab-gaming:pay-the-write-tax:zero load": "462dd9256dd30dd6",
    "lab-gaming:size-for-the-worst-day:all reads": "f042fc5679ec6553",
    "lab-gaming:size-for-the-worst-day:idle through the failures, load later": "54a4bb4012530e51",
    "lab-gaming:size-for-the-worst-day:no failures at all": "8261cf3346c5b7ef",
    "lab-gaming:size-for-the-worst-day:one spare": "595d5e1969aa8207",
    "lab-gaming:size-for-the-worst-day:raid 10 for cheap writes": "112d07cfeeb60dbd",
    "lab-gaming:size-for-the-worst-day:raid 5 for capacity": "a5cf40a6f1db41e6",
    "lab-gaming:size-for-the-worst-day:restore the controller at once": "011db8cb88e3789f",
    "lab-gaming:size-for-the-worst-day:second failure after the first rebuild": "ee0732c7e3666f90",
    "lab-gaming:size-for-the-worst-day:single controller from the start": "e241eb095ba0705e",
    "lab-gaming:size-for-the-worst-day:size for the healthy day": "fc28cca4008da829",
    "lab-gaming:size-for-the-worst-day:zero load": "ab2b7e4001b8e0b9",
    "lab-reference:close-the-window": "64739864c3d63031",
    "lab-reference:pay-the-write-tax": "ceb3a8efc0dee5c6",
    "lab-reference:size-for-the-worst-day": "2654421334ef3951",
    "lab-start:close-the-window": "acbc97bf8eaae8bf",
    "lab-start:pay-the-write-tax": "16c4fb744843b52a",
    "lab-start:size-for-the-worst-day": "4455e1170a0eb9e0",
    # New with DCI-089 (ADAPT) and DCI-094 (read cache), pinned when added.
    "guided:cache-failover": "3abf028d10793441",
    "guided:distributed-rebuild": "dae84e34fee340c2",
    "lab-gaming:close-the-window:allocate almost nothing": "b8660615e4eda8c1",
    # New with DCI-278 (queue depth), pinned when added.
    "lab-gaming:close-the-window:deep drive queues on the 20 TB drives": "bd25c2cd2ce7b31f",
    "lab-gaming:smallest-read-cache:a cache over Dell's 4 TB": "766c5c2ddc545c2e",
    "lab-gaming:smallest-read-cache:a hotter workload": "dec5369de3d126fe",
    "lab-gaming:smallest-read-cache:a second read-cache group": "8ef34845a18bee04",
    "lab-gaming:smallest-read-cache:a smaller hot volume": "c39cd5f7b9661ad5",
    "lab-gaming:smallest-read-cache:all flash": "a1ee78a0fc5eb8df",
    "lab-gaming:smallest-read-cache:mirror for cheap writes": "e2919d48ac2b17f5",
    "lab-gaming:smallest-read-cache:mostly writes": "ba81c165181860ba",
    "lab-gaming:smallest-read-cache:raid 5": "6599d737f35fbb52",
    "lab-gaming:smallest-read-cache:turn the load down": "350336fde3b49e3e",
    "lab-gaming:smallest-read-cache:zero load": "4bf9316d09f52968",
    "lab-reference:smallest-read-cache": "06277635c709f3df",
    "lab-start:smallest-read-cache": "58d3d9038c3cfc44",
}


@pytest.mark.parametrize("name", sorted(_cases()))
def test_old_fields_of_existing_traces_are_unchanged(name):
    got = digest(_cases()[name])
    if os.environ.get("PIN_PRINT"):
        print(f'    "{name}": "{got}",')
        return
    assert name in PINS, f"no pin for {name}: {got}"
    assert got == PINS[name], f"{name}: the pre-DCI trace moved ({got} != {PINS[name]})"


def test_every_pin_names_a_live_case():
    assert set(PINS) == set(_cases())
