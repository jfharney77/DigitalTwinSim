"""The traces this twin can play, and the three restart paths side by side.

Pure data built on the engine: scenario descriptions, and stage totals that are
computed from the traces' own stamps (nothing here types a duration)."""

from __future__ import annotations

from .engine import COLD_BOOT, DIMM_SWAP, WARM_REBOOT, simulate, stage_totals
from .leveling import L
from .models import (
    RebootComparison,
    RebootPath,
    ScenarioInfo,
    SourceLink,
    StageTotal,
)

_MANUAL = SourceLink(
    label="Dell PowerEdge R760 Installation and Service Manual, Memory Settings",
    url="https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/memory-settings?guid=guid-97b9ac16-cdfc-4dd5-b38d-0c401300f78f&lang=en-us",
)
_SELF_HEALING = SourceLink(
    label="Dell article 000053203, memory self-healing (written about DDR4 Xeon servers)",
    url="https://www.dell.com/support/kbdoc/en-aw/000053203/what-is-ddr4-self-healing-on-dell-poweredge-servers-with-intel-xeon-scalable-processors?lang=en",
)

SCENARIOS = [
    ScenarioInfo(
        id=COLD_BOOT,
        name="Cold boot from AC",
        summary=L(
            novice=(
                "The server starts from nothing: the cords go in and it works its "
                "way up to a running operating system."
            ),
            standard="AC connected to a running OS, the twin's main power-on trace.",
            expert="AC to OS.",
        ),
        basis=L(
            novice="Every time shown is a guess that shows the shape, not a measurement.",
            standard="All durations are estimates.",
            expert="Durations estimated.",
        ),
    ),
    ScenarioInfo(
        id=WARM_REBOOT,
        name="Warm reboot after a patch",
        summary=L(
            novice=(
                "A restart where the power stays on. The server skips the early "
                "steps and reuses the memory settings it saved, as long as nothing "
                "about its memory has changed."
            ),
            plain=(
                "A restart with the power left on and saved memory settings reused. "
                "It only stays this short while the memory is unchanged and "
                "training is set to Fast."
            ),
            standard=(
                "A warm reboot with rails and iDRAC up, on the condition that the "
                "memory configuration is unchanged and Memory Training is Fast."
            ),
            technical=(
                "Host reset, rails and BMC up; conditional on Fast mode, unchanged "
                "memory, and nothing scheduling a retrain."
            ),
            expert="Warm reset, saved training. Conditional.",
        ),
        basis=L(
            novice=(
                "Dell's manual confirms that saved memory settings are reused when "
                "nothing has changed. A logged memory fault can make the server do "
                "the long tuning again. An update to its start-up software might "
                "too, but we have not confirmed when. What the fans do is assumed, "
                "and every time is a guess."
            ),
            standard=(
                "Documented: Fast mode reuses saved training while the memory is "
                "unchanged, and Dell's self-healing article says logged memory "
                "errors schedule retraining and force a cold reboot. Assumed: that "
                "a firmware update can also bring retraining back (check the "
                "release notes), and how fans and drives behave. All durations are "
                "estimates."
            ),
            expert=(
                "Sourced: Fast reuse; error-triggered retrain. Assumed: firmware "
                "retrain, fans, spindles. Times estimated."
            ),
        ),
        sources=[_MANUAL, _SELF_HEALING],
    ),
    ScenarioInfo(
        id=DIMM_SWAP,
        name="Restart after a DIMM swap",
        summary=L(
            novice=(
                "Changing a memory module means pulling the cords, so the server "
                "goes through the whole cold start and tunes its memory again."
            ),
            plain=(
                "A memory change needs the cords out, then the full cold start "
                "including one fresh round of memory training."
            ),
            standard=(
                "Power off, AC pulled, DIMM changed, then the full cold path with "
                "one forced memory training pass. Hands-on time is not counted."
            ),
            technical=(
                "AC-removed service, cold path, auto-armed retrain. Hands-on time "
                "excluded."
            ),
            expert="AC cycle plus forced retrain; hands-on excluded.",
        ),
        basis=L(
            novice=(
                "Dell's manual confirms that changing memory makes the server tune "
                "it again once. Every time shown is a guess, and the technician's "
                "own time is left out."
            ),
            standard=(
                "Documented: a memory configuration change enables Retrain at Next "
                "boot automatically. All durations are estimates."
            ),
            expert="Sourced: auto retrain on config change. Times estimated.",
        ),
        sources=[_MANUAL],
    ),
]

SCENARIO_IDS = [s.id for s in SCENARIOS]

_STAGE_LABELS = {
    "shutdown": "OS shutdown",
    "off": "AC out",
    "management": "standby and iDRAC",
    "power": "host power and reset",
    "training": "memory training",
    "post": "rest of POST",
    "boot": "boot and OS load",
    "os": "settling into service",
}

_NOTE = L(
    novice=(
        "Each bar is one way of getting the server running again, drawn to the "
        "same time scale, so a bar half as long means half the waiting. The "
        "seconds are guesses. Compare the lengths, then time your own server "
        "before you plan an outage around them."
    ),
    plain=(
        "Three ways back into service on one time scale. The seconds are "
        "estimates: read the ratios first, and measure your own host before "
        "sizing a maintenance window."
    ),
    standard=(
        "Time out of service on one scale, computed from each trace's stamps. "
        "The seconds are estimates, so compare ratios and measure your own host "
        "before planning a window."
    ),
    technical=(
        "Stage totals from trace stamps, common scale. Estimates: use the ratios, "
        "then measure."
    ),
    expert="Common scale, estimated stamps. Ratios, then measure.",
)


def comparison() -> RebootComparison:
    """All three paths with their stage totals."""
    paths = []
    for scenario in SCENARIOS:
        trace = simulate(scenario.id)
        total = trace[-1].elapsed_seconds
        paths.append(
            RebootPath(
                id=scenario.id,
                name=scenario.name,
                out_of_service_seconds=total,
                stages=[
                    StageTotal(
                        id=stage,
                        label=_STAGE_LABELS[stage],
                        seconds=seconds,
                        share=seconds / total,
                    )
                    for stage, seconds in stage_totals(trace)
                ],
            )
        )
    return RebootComparison(note=_NOTE, paths=paths)
