"""Use-case build sheets for the Vera Rubin NVL72 compute-tray twin: backend
data. Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). All three are representative: NVIDIA
names customers and builders for the rack, but no source read for this twin
describes a named party's tray line or service practice. Quantities and
outcomes are the twin's arithmetic on fitted constants."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="tray-line",
        title="A system builder's tray line",
        summary=(
            "Representative: a manufacturer fills racks with trays, and "
            "the hands-on time per rack is where the design shows."
        ),
        narrative=[
            (
                "A system builder assembles Vera Rubin racks to NVIDIA's "
                "MGX reference design. Each rack takes 18 compute trays. "
                "With a cabled tray, the line's pace is set by people "
                "routing and connecting cables, which is slow and hard "
                "to automate because a cable is floppy and every route "
                "is different. With a midplane tray, each step is the "
                "same motion: slide a module in until it seats. Press "
                "coverage of NVIDIA's lab describes robots doing that "
                "work, though this twin read those reports only in "
                "summary."
            ),
            (
                "By the twin's fitted constants, 18 trays cost 18 x 300 "
                "seconds of hands-on assembly, an hour and a half, where "
                "the cabled counterfactual costs 18 x 6,000 seconds, 30 "
                "hours. Those totals restate NVIDIA's claimed ratio and "
                "prove nothing new. What changes for the builder is "
                "where skill is needed. The assembler's job gets simpler "
                "and the test stand's job gets more important, because a "
                "blind joint that was not made properly looks exactly "
                "like one that was."
            ),
        ],
        config=[
            UseCaseItem(category_id="rack", option_id="vr-nvl72", qty=1,
                        rationale="The rack being filled; 18 compute trays each."),
            UseCaseItem(category_id="tray-architecture", option_id="midplane-blindmate", qty=18,
                        rationale="One midplane per tray; every module mates to it."),
            UseCaseItem(category_id="superchip", option_id="vera-rubin-superchip", qty=36,
                        rationale="Two per tray, 72 GPUs and 36 CPUs per rack."),
            UseCaseItem(category_id="scale-out-nic", option_id="connectx-9", qty=144,
                        rationale="Eight per tray by NVIDIA's count."),
            UseCaseItem(category_id="dpu", option_id="bluefield-4", qty=18,
                        rationale="One per tray."),
            UseCaseItem(category_id="build", option_id="partner-built", qty=1,
                        rationale="Built to the MGX design NVIDIA published."),
        ],
        outcomes=[
            Stat(label="Hands-on assembly per rack", value="18 x 300 s = 1.5 h (fitted to NVIDIA's five minutes)"),
            Stat(label="Counterfactual per rack", value="18 x 6,000 s = 30 h (fitted to the about 100 minutes reported at NVIDIA's launch)"),
            Stat(label="Internal cables per rack of trays", value="0, against 18 x 38 = 684 in the counterfactual"),
            Stat(label="What it costs", value="every mate verified by test; test time unpublished"),
        ],
    ),
    UseCase(
        id="field-swap",
        title="Replacing one network module in a running cluster",
        summary=(
            "Representative: an operator's technician swaps a failed "
            "SuperNIC without opening the tray."
        ),
        narrative=[
            (
                "An operator runs hundreds of racks. Parts fail at some "
                "steady rate, and each failure takes GPUs out of "
                "service until someone fixes it. The cost of a repair is "
                "mostly the time the tray is unavailable and the risk "
                "that the repair disturbs something that was working. "
                "In a cabled tray, reaching one card can mean sliding "
                "the tray out, opening it, and unplugging cables that "
                "belong to its neighbours."
            ),
            (
                "In the twin's scenario the failed module is in a front "
                "bay. The technician unplugs its one faceplate cable, "
                "pulls the module, seats a replacement and plugs the "
                "cable back: 40 seconds of hands-on time by the fitted "
                "constants, one internal join disturbed. The same swap "
                "in the cabled counterfactual disturbs three cables and "
                "takes 880 seconds, before any time to open the tray. "
                "NVIDIA claims faster serviceability but publishes no "
                "per-module time. It does say the compute tray must be "
                "taken offline during maintenance, so the twin drains "
                "the tray first. One card as its own module is the "
                "twin's reading; the published example tray has three "
                "wide front bays."
            ),
        ],
        config=[
            UseCaseItem(category_id="scale-out-nic", option_id="connectx-9", qty=1,
                        rationale="The module that failed and its replacement."),
            UseCaseItem(category_id="tray-architecture", option_id="midplane-blindmate", qty=1,
                        rationale="The module's only internal join is its own connector."),
            UseCaseItem(category_id="local-modules", option_id="management-module", qty=1,
                        rationale="Names the failing slot over the midplane's management path."),
            UseCaseItem(category_id="fabric", option_id="ethernet-fabric", qty=1,
                        rationale="The one faceplate cable unplugged and replugged."),
        ],
        outcomes=[
            Stat(label="Hands-on service time", value="2 x 20 s = 40 s (the twin's arithmetic)"),
            Stat(label="Counterfactual", value="2 x (20 + 3 x 140) = 880 s"),
            Stat(label="Internal joins disturbed", value="1 blind mate, against 3 cables"),
            Stat(label="Not covered", value="a midplane fault: every module comes out first"),
        ],
    ),
    UseCase(
        id="open-design",
        title="Building to the published design",
        summary=(
            "Representative: a second manufacturer builds interoperable "
            "trays because the mechanical interface is public."
        ),
        narrative=[
            (
                "A cable can absorb a few millimetres of disagreement "
                "between two parts. A blind mate cannot: the chassis, "
                "the midplane and every module have to agree on where "
                "the connectors are. That makes the mechanical "
                "specification the real product. NVIDIA contributed the "
                "Vera Rubin rack and tray designs to the Open Compute "
                "Project in October 2026, as version 1.2 of its MGX "
                "rack and trays specification. That document fixes the "
                "chassis, the bay sizes, the rack's busbar and the "
                "positions of the coolant fittings, which is what lets "
                "more than one company build trays that fit the same "
                "rack. It says specific module and IO board designs, "
                "and the electrical details of the tray-to-tray "
                "interconnect, are not included."
            ),
            (
                "For a manufacturer the trade is clear. It gives up the "
                "freedom to lay out a tray its own way, and it takes on "
                "tighter tolerances than a harness ever asked for. In "
                "return its trays fit a rack that another company "
                "built, and a module from one source can replace a "
                "module from another. The same argument, on a standard "
                "server, is the modular hardware of DellPowerEdgeR770/."
            ),
        ],
        config=[
            UseCaseItem(category_id="build", option_id="partner-built", qty=1,
                        rationale="The MGX 1.2 design contributed to the Open Compute Project."),
            UseCaseItem(category_id="tray-architecture", option_id="midplane-blindmate", qty=1,
                        rationale="The interface every module must meet."),
            UseCaseItem(category_id="cooling", option_id="hose-free-tray", qty=1,
                        rationale="Blind-mate fluid couplings are part of the same interface."),
            UseCaseItem(category_id="power", option_id="busbar-entry", qty=1,
                        rationale="The busbar position is fixed by the rack design."),
            UseCaseItem(category_id="scale-up", option_id="spine-cartridges", qty=4,
                        rationale="Four cartridges per rack; the tray's rear connectors must meet them."),
        ],
        outcomes=[
            Stat(label="Published", value="rack and tray designs, MGX 1.2, via the Open Compute Project (October 2026)"),
            Stat(label="What the builder gives up", value="its own tray layout; loose tolerances"),
            Stat(label="What it gets", value="trays that fit the same rack, power and coolant interfaces"),
        ],
    ),
]
