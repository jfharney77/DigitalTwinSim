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
    "default": "0a832bd21a082e1e",
    "guided:controller-failover": "32304aa57ae13f04",
    "guided:mirror-rebuild": "fa872105fb838d88",  # new with DCI-046
    "guided:flash-ceiling": "1554f426514b699a",
    "guided:rebuild-20tb": "9c1ddb748a71f2ee",
    "guided:second-failure": "5c5fb80901bcb6a0",
    "guided:write-penalty": "6516d882c4a39766",
    "lab-gaming:close-the-window:24 bays of 7.2k that do not fit": "730b8ec0f690d4f6",
    "lab-gaming:close-the-window:buy SSDs": "d4333d837d84bea3",
    "lab-gaming:close-the-window:fail the drive at the end": "ef95716c53c82ae8",
    "lab-gaming:close-the-window:idle through the rebuild, load later": "49a3d7438d4d6350",
    "lab-gaming:close-the-window:no failure": "2ef1f02a3a368785",
    "lab-gaming:close-the-window:no spare, so nothing to wait for": "eefc06210ed75c47",
    "lab-gaming:close-the-window:short run": "87dbb45164e88ff9",
    "lab-gaming:close-the-window:small drives, no capacity": "cb1800cd27e3c56b",
    "lab-gaming:close-the-window:zero load": "91429b3c40bc2c16",
    "lab-gaming:pay-the-write-tax:10k drives that do not exist": "4fd7ea9e30b3da58",
    "lab-gaming:pay-the-write-tax:all reads": "570c18d1e8268634",
    "lab-gaming:pay-the-write-tax:buy SSDs": "d4da1ae64dd278bc",
    "lab-gaming:pay-the-write-tax:drop the spare": "8dcb20d2cd62db03",
    "lab-gaming:pay-the-write-tax:overdrive a saturated array": "3f0f759215237940",
    "lab-gaming:pay-the-write-tax:short run": "a02baec45c14e5e8",
    "lab-gaming:pay-the-write-tax:zero load": "845360b8f4e9917e",
    "lab-gaming:size-for-the-worst-day:all reads": "f042fc5679ec6553",
    "lab-gaming:size-for-the-worst-day:idle through the failures, load later": "b0c6bfae53dd0f70",
    "lab-gaming:size-for-the-worst-day:no failures at all": "f1b9fcf27c47e3e1",
    "lab-gaming:size-for-the-worst-day:one spare": "05536ed3816ea4a4",
    "lab-gaming:size-for-the-worst-day:raid 10 for cheap writes": "d33e5e0b7585cb3c",
    "lab-gaming:size-for-the-worst-day:raid 5 for capacity": "90e795a92697debc",
    "lab-gaming:size-for-the-worst-day:restore the controller at once": "ce2bbcd1f1f05ac9",
    "lab-gaming:size-for-the-worst-day:second failure after the first rebuild": "f4ce6b9afd7546bf",
    "lab-gaming:size-for-the-worst-day:single controller from the start": "081586567958a3e8",
    "lab-gaming:size-for-the-worst-day:size for the healthy day": "0f1c38896317527e",
    "lab-gaming:size-for-the-worst-day:zero load": "14a7d9f00fafc2cd",
    "lab-reference:close-the-window": "1522630af7615514",
    "lab-reference:pay-the-write-tax": "2a3ad9e32c181581",
    "lab-reference:size-for-the-worst-day": "a081cd6a0b42d443",
    "lab-start:close-the-window": "347b41bd88512517",
    "lab-start:pay-the-write-tax": "9f6e4333ee2a7d58",
    "lab-start:size-for-the-worst-day": "2220197f99580276",
    # New with DCI-089 (ADAPT) and DCI-094 (read cache), pinned when added.
    "guided:cache-failover": "4368327467ebf775",
    "guided:distributed-rebuild": "4c55492309d1c614",
    "lab-gaming:close-the-window:allocate almost nothing": "b9170c842167fcab",
    "lab-gaming:smallest-read-cache:a cache over Dell's 4 TB": "4f75e2c6a7c8b8af",
    "lab-gaming:smallest-read-cache:a hotter workload": "e2a2510eea7f3bff",
    "lab-gaming:smallest-read-cache:a second read-cache group": "2cf981387b2f44c9",
    "lab-gaming:smallest-read-cache:a smaller hot volume": "074138f8ee1f46a3",
    "lab-gaming:smallest-read-cache:all flash": "2c4133fe3f1ce661",
    "lab-gaming:smallest-read-cache:mirror for cheap writes": "33f87c1d3ac83c04",
    "lab-gaming:smallest-read-cache:mostly writes": "2778a17f110a5c74",
    "lab-gaming:smallest-read-cache:raid 5": "539252016a50a5b0",
    "lab-gaming:smallest-read-cache:turn the load down": "f61aa39a4c3da0ae",
    "lab-gaming:smallest-read-cache:zero load": "5022589db677462f",
    "lab-reference:smallest-read-cache": "93c74a8eae0130dc",
    "lab-start:smallest-read-cache": "49129d748ac122b5",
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
