"""The other order of work, as a scenario of ``/api/capacity``. Pure.

The default trace fits the cache SSD first. The scenario fits the ten hard
drives first and reruns the same engine; it does not change the default
trace. The numbers in the ``ScenarioInfo`` are read off the scenario's own
run.
"""

from __future__ import annotations

from .engine import DRIVES_BEFORE_CACHE, simulate
from .leveling import L
from .models import ScenarioInfo

SCENARIOS = (DRIVES_BEFORE_CACHE,)


def _drives_step():
    return next(s for s in simulate(DRIVES_BEFORE_CACHE) if s.phase == "drives")


_S = _drives_step()
_AFTER = next(s for s in simulate(DRIVES_BEFORE_CACHE) if s.phase == "cache")

TITLES = {DRIVES_BEFORE_CACHE: "The hard drives go in before the cache SSD"}

SUMMARIES = {
    DRIVES_BEFORE_CACHE: L(
        novice=(
            f"The same box and the same parts, fitted in the other order. Ten "
            f"hard drives go in first, and the space you may use does not "
            f"change at all: {_S.allowed_tb} TB, with {_S.raw_tb} TB of disk "
            f"in the box. Then one small fast drive goes in, and "
            f"{_AFTER.allowed_tb} TB is allowed at once."
        ),
        plain=(
            f"Ten hard drives arrive while slot 3 is still empty. The box "
            f"holds {_S.raw_tb} TB and Dell still allows {_S.allowed_tb}. "
            f"When the cache SSD follows, the allowance goes straight to "
            f"{_AFTER.allowed_tb} TB."
        ),
        standard=(
            f"The ten hard drives are fitted while slot 3 is still a filler. "
            f"Raw goes to {_S.raw_tb} TB, the allowance stays at "
            f"{_S.allowed_tb} and {_S.idle_drives} drives sit idle. The cache "
            f"SSD then takes the allowance to {_AFTER.allowed_tb} TB with no "
            f"change in raw. It is Dell's rule applied as written; what the "
            f"appliance shows in between is not documented on the pages read."
        ),
        technical=(
            f"HDDs before the slot 3 SSD: raw {_S.raw_tb} TB, allowed "
            f"{_S.allowed_tb} TB, {_S.idle_drives} idle; then "
            f"{_AFTER.allowed_tb} TB allowed when the SSD is fitted."
        ),
        expert=f"HDDs first: {_S.raw_tb}/{_S.allowed_tb}, {_S.idle_drives} idle until slot 3.",
    ),
}

INTROS = {
    DRIVES_BEFORE_CACHE: (
        L(
            novice="Ten new hard drives, and not one more terabyte to use until a small drive follows",
            plain="Fit the ten hard drives first, and the allowance does not move",
            standard="Ten drives fitted before the cache SSD add nothing to the allowance",
            technical="HDDs before slot 3: 120 TB added, allowance unchanged at 24 TB",
            expert="HDDs before slot 3: +120 raw, +0 allowed",
        ),
        SUMMARIES[DRIVES_BEFORE_CACHE],
    ),
}


def simulate_scenario(scenario: str):
    assert scenario in SCENARIOS
    return simulate(scenario)


def scenario_infos() -> list[ScenarioInfo]:
    return [
        ScenarioInfo(
            id=s, title=TITLES[s], summary=SUMMARIES[s],
            idle_drives=_S.idle_drives, raw_tb=_S.raw_tb, allowed_tb=_S.allowed_tb,
        )
        for s in SCENARIOS
    ]
