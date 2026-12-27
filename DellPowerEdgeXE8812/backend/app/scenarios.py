"""The traces ``GET /api/poweron`` can serve. Pure data, like the engine.

``nominal`` is the default bring-up. ``board-leak`` (TI-079) runs it to steady
and then takes one board out: a leak sensor trips, the board's power is cut
(36 NVL4 domains become 35, 144 GPUs become 140), its tray is unseated, its
branch is checked again and the board rejoins. Load is the full-load board
budget times the boards drawing it, through the engine's ``heat_ledger``, so
heat into liquid still equals IT load by construction.

What is read and what is assumed (2026-12-12):

- A cluster-software default that powers off a leaking tray: NVIDIA's
  Infrastructure Controller documentation (``LEAK_DOC``), about NVIDIA's
  rack-scale systems, not the XE8812.
- NVIDIA's service manual for its own DGX Vera Rubin NVL72 powers off all
  compute trays before one is removed (``SERVICE_DOC``). That is a different,
  larger rack, but it is why pulling one tray with the others running is
  labelled **the twin's reading** and not a capability of the XE8812.
- Dell states rack-level leak detection for the XE8812; it has published no
  service procedure, no boards per tray and no per-tray coolant shut-off.
- Assumed: one board per tray; rack coolant flow held at design while one
  branch is closed; every time and watt.
"""

from __future__ import annotations

from .anatomy import BOARDS_PER_RACK, GPUS_PER_BOARD, board_regions
from .engine import (
    _EVERYTHING_BUT_PLANT,
    _FULL,
    DESIGN_FLOW_LPM,
    PLANT,
    _state,
    simulate,
)
from .leveling import L
from .models import (
    Comparison,
    PowerOnResponse,
    PowerOnState,
    ScenarioInfo,
    SourceLink,
)
from .viz import VIZ
from twinkit.viz import ChartSpec, Viz

NOMINAL = "nominal"
BOARD_LEAK = "board-leak"

#: The drawn board that fails: the third of the four.
FAULT_BOARD = "b3"
BOARDS_LEFT = BOARDS_PER_RACK - 1

LEAK_DOC = "https://docs.nvidia.com/infra-controller/documentation/operations-day-2/leak-detection-handling"
SERVICE_DOC = "https://docs.nvidia.com/dgx/dgxvr-service-manual/compute-battery-replacement.html"
DELL_COVERAGE = "https://datacentrenews.uk/story/dell-unveils-poweredge-xe8812-for-ai-hpc-workloads"

SOURCES = [
    SourceLink(label="NVIDIA Infrastructure Controller: leak detection handling", url=LEAK_DOC),
    SourceLink(label="NVIDIA DGX VR NVL72 service manual: compute tray removal", url=SERVICE_DOC),
    SourceLink(label="DataCentreNews: Dell's XE8812 leak detection", url=DELL_COVERAGE),
]

SCENARIOS = [
    ScenarioInfo(
        id=NOMINAL,
        name=L(novice="Normal switch-on", standard="Nominal bring-up"),
        summary=L(
            novice="The rack is switched on and runs at full power. Nothing breaks.",
            plain="Dry rack to steady full load, with no faults.",
            standard="The default trace: fill, verify, power, fuse, full load.",
            technical="Default bring-up to steady state; no faults.",
            expert="Default trace.",
        ),
    ),
    ScenarioInfo(
        id=BOARD_LEAK,
        name=L(novice="One board springs a leak", standard="One board leaks"),
        summary=L(
            novice=(
                "At full power, one board's cooling leaks and that board is "
                "switched off. Four graphics chips are lost. The other 35 "
                "groups of four carry on."
            ),
            plain=(
                "A leak takes one board out under full load: 144 GPUs become "
                "140 and 36 NVL4 domains become 35."
            ),
            standard=(
                "One board out under full load: 4 GPUs lost, 35 domains carry "
                "on, and a rack-wide job restarts or waits."
            ),
            technical=(
                "Single-board leak at steady: 36 to 35 domains; rack-wide jobs "
                "lose a member."
            ),
            expert="Board leak: 36→35 domains, 144→140 GPUs.",
        ),
    ),
]

INTRO_TITLE = L(
    novice="One board leaks, and the rest of the rack keeps its groups",
    standard="One board out: four GPUs, not the rack's domains",
    expert="Board leak: 36 to 35 domains",
)

INTRO = L(
    novice=(
        "The rack switches on as usual and reaches full power. Then a sensor "
        "finds a leak on one board and that board is switched off. Because "
        "the graphics chips are only linked in groups of four, one group is "
        "lost and the other 35 are untouched. The price is that a single "
        "program using all 144 chips has lost four of them: it must go back "
        "to its last save point and continue on 140, or wait for the repair. "
        "This is a model: the machine is announced, not yet shipping."
    ),
    plain=(
        "After the normal bring-up, one board leaks under full load and is "
        "powered off. Four GPUs and one NVL4 domain are gone; the other 35 "
        "domains are unchanged. A job written for all 144 GPUs has to restart "
        "from its checkpoint on 140, or wait. Times and watts are estimates."
    ),
    standard=(
        "The nominal bring-up, then a leak on one drawn board: it is powered "
        "off (GPUs 144 to 140, domains 36 to 35, IT load down one board, heat "
        "to air still 0), serviced, re-verified and rejoined. A job spanning "
        "the rack restarts from its checkpoint on 140 GPUs or waits. Removing "
        "one tray with the rest running is the twin's reading; Dell has "
        "published no service procedure, and all values are illustrative."
    ),
    technical=(
        "Steady, leak, board power-off, tray service, branch re-verify, "
        "rejoin. 35 × 8,330 W, liquid = IT. Rack-wide jobs restart on 140 or "
        "wait. Live tray removal is assumed, unpublished."
    ),
    expert="Board leak: 291,550 W, 35 domains. Live tray swap assumed.",
)

COMPARISON = Comparison(
    text=L(
        novice=(
            "In the XE9712 twin's leak story, one shelf of a rack that links "
            "72 chips into one group is switched off, and the group goes from "
            "72 chips to 0 until the repair. That site chooses to wait for "
            "all 72. Here the loss is one group of four out of 36."
        ),
        standard=(
            "The XE9712 twin's coolant-fault scenario loses one tray of an "
            "NVL72 rack and its domain goes from 72 to 0 (that site's policy "
            "holds all 72 for repair). Here one domain of four goes and 35 "
            "remain."
        ),
        expert="XE9712 tray leak: domain 72→0 (site policy). Here: 1 of 36 domains.",
    ),
    link_label="XE9712 coolant fault",
    directory="DellPowerEdgeXE9712",
    port=5181,
    hash="#scenario=coolant-fault&phase=leak",
)

#: The shared charts, plus the count this scenario is about.
SCENARIO_VIZ: Viz = VIZ.model_copy(update={"charts": [
    *VIZ.charts,
    ChartSpec(fields=["gpusAvailable"], unit="GPUs", labels=["GPUs powered and in service"]),
]})

_WHOLE_RACK = PLANT + _EVERYTHING_BUT_PLANT
_FAULT_REGIONS = board_regions(FAULT_BOARD)
_WITHOUT_BOARD = [r for r in _WHOLE_RACK if r not in _FAULT_REGIONS]
_BRANCH_CHECK = [f"sensor-{FAULT_BOARD}", f"branch-{FAULT_BOARD}"]


def _step(
    *,
    boards: int,
    active: list[str],
    failed: list[str],
    **fields,
) -> PowerOnState:
    """One scenario step: ``boards`` boards at full load, the rest drawing nothing."""
    state = _state(
        step=0,
        per_board=_FULL,
        boards=boards,
        active=active,
        flow_lpm=DESIGN_FLOW_LPM,
        fused=True,
        fabric=True,
        **fields,
    )
    return state.model_copy(
        update={"gpus_available": boards * GPUS_PER_BOARD, "failed_regions": failed}
    )


def board_leak() -> list[PowerOnState]:
    """The bring-up to steady, then one board out and back."""
    bring_up = []
    gpus_up = False
    for s in simulate():
        gpus_up = gpus_up or s.phase == "gpuinit"
        available = BOARDS_PER_RACK * GPUS_PER_BOARD if gpus_up else 0
        bring_up.append(s.model_copy(update={"gpus_available": available}))

    fault = [
        _step(
            phase="leak",
            label="A leak sensor trips on one board",
            description=L(
                novice=(
                    "The rack is running flat out when a moisture sensor on "
                    "one board's tray reports that it is wet. The board is "
                    "still on at this moment, so the counters have not moved "
                    "yet. Dell says the rack's management software detects "
                    "leaks. It has not said what this particular rack does "
                    "next, or how quickly."
                ),
                plain=(
                    "At steady full load a leak sensor trips on one board's "
                    "tray. The board is still powered, so nothing has moved "
                    "yet. Dell states leak detection for the rack; it has not "
                    "published the response or its timing."
                ),
                standard=(
                    "At steady full load, the leak sensor on one board's tray "
                    "trips. Dell states automated leak detection across the "
                    "rack but has not published the XE8812's response or its "
                    "timing. The board is still powered at this step: 144 "
                    "GPUs, 36 domains, and the load unchanged."
                ),
                technical=(
                    "Leak sensor asserts at steady. Board still powered: 144 "
                    "GPUs, 36 domains. Response and timing unpublished for "
                    "XE8812."
                ),
                expert="Leak sensor on one tray. Not yet cut.",
            ),
            boards=BOARDS_PER_RACK,
            active=_WHOLE_RACK,
            failed=[f"sensor-{FAULT_BOARD}"],
            elapsed=90_000,
            cost=2,
        ),
        _step(
            phase="boardoff",
            label="The board is powered off: four GPUs gone, 35 domains carry on",
            description=L(
                novice=(
                    "That board's power is cut. Its four graphics chips are "
                    "gone for now, so the rack has 140 instead of 144, and 35 "
                    "groups of four instead of 36. Every other group still "
                    "has all four. The power going in drops by exactly one "
                    "board's worth, the heat going into the liquid drops by "
                    "the same amount, and the heat into the air is still "
                    "zero. A program that was using all 144 chips has lost "
                    "four of them: it has to go back to its last save point "
                    "and carry on with 140, if it can be divided that way, or "
                    "wait for the board. Programs running on other boards "
                    "are assumed to continue."
                ),
                plain=(
                    "The board is powered off. 144 GPUs become 140 and 36 "
                    "domains become 35; every remaining domain still has four. "
                    "IT load and coolant heat fall by one board, and air heat "
                    "stays zero. A job written for the whole rack restarts "
                    "from its checkpoint on 140 GPUs or waits; work that did "
                    "not use this board is assumed to carry on."
                ),
                standard=(
                    "The tray's power is cut (NVIDIA's Infrastructure "
                    "Controller documents powering off a leaking tray as the "
                    "default for its rack-scale systems; Dell's behaviour here "
                    "is unpublished). GPUs 144 to 140, domains 36 to 35, IT "
                    "load 299,880 to 291,550 W, all of it still into liquid. "
                    "Coolant still flows: no per-tray shut-off is claimed. A "
                    "job written for all 144 GPUs restarts from its last "
                    "checkpoint on 140 or waits; the other 35 boards are "
                    "assumed to have work that does not need this one."
                ),
                technical=(
                    "Tray power-off (NVIDIA controller default; Dell "
                    "unpublished). 140 GPUs, 35 domains, 291,550 W = 35 × "
                    "8,330, liquid = IT. Rack-wide jobs restart from "
                    "checkpoint or wait."
                ),
                expert="Board off: 140 GPUs, 35 domains, 291,550 W.",
            ),
            boards=BOARDS_LEFT,
            active=_WITHOUT_BOARD,
            failed=_FAULT_REGIONS,
            elapsed=90_060,
            cost=2,
        ),
        _step(
            phase="service",
            label="The tray comes out (the twin's reading)",
            description=L(
                novice=(
                    "A technician slides the board's tray out. Its pipe "
                    "couplings are the self-sealing kind, which close as they "
                    "come apart. Be careful with this step: it is this "
                    "model's guess. Dell has not said whether a tray can be "
                    "taken out while the rest of the rack keeps running. "
                    "NVIDIA's instructions for its own bigger 72-chip rack "
                    "say to switch off every compute tray first. If this rack "
                    "needs the same, the other 35 groups stop too while the "
                    "work is done."
                ),
                plain=(
                    "The tray is unseated; its dry-break couplings seal as "
                    "they part. That the other boards keep running while this "
                    "happens is the twin's reading, not Dell's statement: "
                    "NVIDIA's procedure for its own NVL72 rack powers off "
                    "every compute tray first."
                ),
                standard=(
                    "The tray is unseated through its dry-break quick "
                    "disconnects, with the other 35 boards still running. This "
                    "is the twin's reading: Dell has published no XE8812 "
                    "service procedure, and NVIDIA's service manual for its "
                    "own DGX Vera Rubin NVL72 powers off all compute trays "
                    "before removing one. If the XE8812 requires that, the "
                    "whole rack stops for the service window. One board per "
                    "tray is assumed, and rack flow is held at design."
                ),
                technical=(
                    "Tray unseated on dry-break QDs, 35 boards live: assumed. "
                    "DGX VR NVL72 procedure powers off all compute trays. "
                    "One board per tray assumed; flow held at design."
                ),
                expert="Live tray pull assumed; NVL72 procedure does not allow it.",
            ),
            boards=BOARDS_LEFT,
            active=_WITHOUT_BOARD,
            failed=_FAULT_REGIONS,
            elapsed=93_600,
            cost=3,
        ),
        _step(
            phase="reverify",
            label="The one branch is leak and flow checked before power",
            description=L(
                novice=(
                    "The repaired tray goes back in. Before it gets any "
                    "power, its own pipe is checked again, the same two "
                    "checks as at switch-on: nothing leaks, and coolant is "
                    "flowing fast enough. The board still draws nothing."
                ),
                plain=(
                    "The tray is back. Its branch is pressure and flow "
                    "checked on its own; the board draws nothing until it "
                    "passes."
                ),
                standard=(
                    "The repaired tray is reseated and its one branch is leak "
                    "and flow checked before any power, the same rule as at "
                    "bring-up. The board draws nothing: still 140 GPUs, 35 "
                    "domains and 291,550 W."
                ),
                technical=(
                    "Single-branch leak and flow verify; board unpowered. 140 "
                    "GPUs, 35 domains. Procedure modelled."
                ),
                expert="One-branch re-verify; board dark.",
            ),
            boards=BOARDS_LEFT,
            active=_WITHOUT_BOARD + _BRANCH_CHECK,
            failed=[r for r in _FAULT_REGIONS if r not in _BRANCH_CHECK],
            elapsed=97_200,
            cost=4,
        ),
        _step(
            phase="rejoin",
            label="The board rejoins: 144 GPUs, 36 domains",
            description=L(
                novice=(
                    "The board is switched on, links its four chips again and "
                    "rejoins the network: 144 chips in 36 groups. Small "
                    "groups meant one fault cost one group. That is not "
                    "simply better. A program that needs the memory of more "
                    "than four chips working as one cannot get it here at "
                    "all, fault or no fault, and that is what the bigger "
                    "72-chip rack is for."
                ),
                plain=(
                    "The board boots, fuses its four GPUs and rejoins the "
                    "fabric: 144 GPUs, 36 domains. The trade: a small domain "
                    "limits what a fault takes, and it also limits a job to "
                    "four GPUs' memory in one domain. Jobs that need more are "
                    "what the larger rack is for."
                ),
                standard=(
                    "The board powers up, fuses its domain and rejoins: 144 "
                    "GPUs, 36 domains, full load. The trade, stated plainly: "
                    "four-GPU domains keep a board fault to four GPUs, and "
                    "they cap any one domain at four GPUs' memory. A job that "
                    "needs more in one domain is what an NVL72 rack is for; "
                    "this scenario does not make NVL4 the better machine."
                ),
                technical=(
                    "Rejoin: 36 domains, 299,880 W. Trade: small blast radius "
                    "against a four-GPU memory ceiling per domain; larger "
                    "jobs belong on NVL72."
                ),
                expert="Restored. NVL4 caps fault and domain alike; bigger jobs need NVL72.",
            ),
            boards=BOARDS_PER_RACK,
            active=_WHOLE_RACK,
            failed=[],
            elapsed=98_400,
            cost=2,
        ),
    ]
    return [s.model_copy(update={"step": i}) for i, s in enumerate(bring_up + fault)]


def board_leak_response() -> PowerOnResponse:
    return PowerOnResponse(
        trace=board_leak(),
        viz=SCENARIO_VIZ,
        intro_title=INTRO_TITLE,
        intro=INTRO,
        comparison=COMPARISON,
        sources=SOURCES,
    )
