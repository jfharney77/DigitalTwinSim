"""Use-case build sheets for the Vera Rubin NVL72 compute-tray twin: backend
data. Every ``category_id``/``option_id`` must resolve against catalog.py
(enforced in tests/test_catalog.py). All three are representative: NVIDIA
names customers and builders for the rack, but no source read for this twin
describes a named party's tray line or service practice. Quantities and
outcomes are the twin's arithmetic on illustrative constants."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem
from .leveling import L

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
                L(
                    standard=(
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
                    novice=(
                        "A company that builds computer systems puts together Vera "
                        "Rubin racks, following NVIDIA's MGX reference design. Each "
                        "rack takes 18 compute trays. If the tray is joined up with "
                        "cables, the speed of the assembly line is set by people laying "
                        "cables and plugging them in. That is slow. It is also hard to "
                        "hand over to machines, because a cable is floppy and every "
                        "cable takes a different path. If the tray has a midplane, a "
                        "circuit board that the parts plug into, every step is the same "
                        "movement: slide a module in until it clicks home. Press "
                        "reports about NVIDIA's lab describe robots doing that work. "
                        "This twin read those reports only in summary."
                    ),
                    expert=(
                        "A builder assembles Vera Rubin racks to MGX, 18 compute trays "
                        "each. A cabled tray paces the line on manual routing, which "
                        "resists automation. A midplane tray makes every step the same "
                        "motion: slide in until seated. Press coverage describes robots "
                        "doing it at NVIDIA's lab, read here only in summary."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "By the twin's illustrative constants, 18 trays cost 18 x "
                        "120 seconds of hands-on assembly, 36 minutes, where the "
                        "cabled counterfactual costs 18 x 2,470 seconds, about "
                        "12 hours 21 minutes. Neither total is NVIDIA's, whose "
                        "figures are five minutes a tray against 'more than 1.5 "
                        "hours', and they prove nothing about NVIDIA's claim. What changes for the builder is "
                        "where skill is needed. The assembler's job gets simpler "
                        "and the test stand's job gets more important, because a "
                        "blind joint that was not made properly looks exactly "
                        "like one that was."
                    ),
                    novice=(
                        "The twin uses time figures of its own, which nobody measured. By "
                        "those figures, 18 trays take 18 times 120 seconds of hands-on "
                        "assembly, which is 36 minutes. The comparison version "
                        "with cables and hoses takes 18 times 2,470 seconds, which is "
                        "about 12 hours and 21 minutes. These are not NVIDIA's numbers. "
                        "NVIDIA says five minutes a tray against more than an hour and "
                        "a half. The twin's totals prove nothing about that claim. What changes for the builder is where skill is "
                        "needed. The job of the person assembling gets simpler. The job "
                        "of the test station gets more important. A hidden joint that "
                        "has not been made properly looks exactly the same as one that "
                        "has."
                    ),
                    expert=(
                        "By the illustrative constants, 18 trays are 18 x 120 s, 36 "
                        "minutes, against 18 x 2,470 s, about 12.4 hours, cabled. "
                        "Neither is NVIDIA's figure. Skill "
                        "moves from the assembler to the test stand, since a bad blind "
                        "joint looks like a good one."
                    ),
                )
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
            Stat(label="Hands-on assembly per rack", value="18 x 120 s = 36 min (the twin's arithmetic; NVIDIA says five minutes a tray)"),
            Stat(label="Counterfactual per rack", value="18 x 2,470 s = 12 h 21 min (the twin's arithmetic; NVIDIA says more than 1.5 hours a tray)"),
            Stat(label="Internal cables per rack of trays", value="0, against 18 x 10 = 180 cables and 180 hoses in the counterfactual"),
            Stat(label="What it costs", value="every mate verified by test; test time unpublished"),
        ],
    ),
    UseCase(
        id="field-swap",
        title="Replacing one network module in a running cluster",
        summary=(
            "Representative: an operator's technician swaps the bay module "
            "that holds a failed SuperNIC without opening the tray."
        ),
        narrative=[
            (
                L(
                    standard=(
                        "An operator runs hundreds of racks. Parts fail at some "
                        "steady rate, and each failure takes GPUs out of "
                        "service until someone fixes it. The cost of a repair is "
                        "mostly the time the tray is unavailable and the risk "
                        "that the repair disturbs something that was working. "
                        "In a cabled tray, reaching one card can mean sliding "
                        "the tray out, opening it, and unplugging cables that "
                        "belong to its neighbours."
                    ),
                    novice=(
                        "A company runs hundreds of these racks. Parts fail at a steady "
                        "rate, and each failure takes GPUs out of use until someone "
                        "repairs it. Most of the cost of a repair is the time the tray "
                        "is out of use, plus the risk that the repair upsets something "
                        "that was working. In a tray joined with cables, getting to a "
                        "single card can mean sliding the tray out, opening it, and "
                        "unplugging cables that belong to the parts next to it."
                    ),
                    expert=(
                        "Across hundreds of racks, parts fail steadily and each failure "
                        "idles GPUs. Repair cost is mostly tray downtime and the risk "
                        "of disturbing working parts. In a cabled tray, reaching one "
                        "card can mean opening the tray and unplugging its neighbours' "
                        "cables."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "In the twin's scenario the failed module is in a front "
                        "bay. The technician unplugs its four faceplate cables, "
                        "pulls the bay module, seats a replacement and plugs the "
                        "cables back: 40 seconds of hands-on time by the "
                        "illustrative constants, two internal joins disturbed, "
                        "one for signals and one for liquid. The same swap in "
                        "the cabled counterfactual disturbs two cables and two "
                        "hoses and takes 980 seconds, before any time to open "
                        "the tray. Neither figure counts the faceplate cables. "
                        "NVIDIA claims faster serviceability but publishes no "
                        "per-module time. It does say the compute tray must be "
                        "taken offline during maintenance, so the twin drains "
                        "the tray first. The bay as the unit that is swapped, and four cards "
                        "in it, are the twin's reading of the published "
                        "three-bay example tray; one failed card takes three "
                        "working ones out with it."
                    ),
                    novice=(
                        "In the situation this twin plays out, the module that has "
                        "failed is in one of the bays at the front. The technician "
                        "unplugs the four cables on its front face, pulls the part out, "
                        "pushes a replacement in, and plugs the cables back. By the "
                        "twin's own time figures that is 40 seconds of hands-on "
                        "work, and it disturbs two connections inside the tray, one "
                        "for signals and one for cooling liquid. The same "
                        "swap in the comparison version disturbs two "
                        "cables and two hoses and takes 980 seconds, and that is before counting any "
                        "time to open the tray. NVIDIA claims that servicing is faster, "
                        "but it publishes no time for a single module. NVIDIA does say "
                        "that the compute tray has to be taken out of use during "
                        "maintenance. So the twin first moves the tray's work "
                        "elsewhere. Treating the whole bay as the part that is swapped, with four "
                        "cards in it, is this twin's reading of the published drawing, "
                        "which has three wide bays at the front. It means one broken "
                        "card takes three working ones out with it."
                    ),
                    expert=(
                        "The failed card is in a front bay module: unplug its four "
                        "faceplate cables, pull, seat a replacement, replug. 40 s "
                        "hands-on by the illustrative constants, two internal joins "
                        "disturbed, against two cables, two hoses and 980 s cabled, "
                        "before opening the tray. NVIDIA "
                        "claims faster service but publishes no per-module time, and "
                        "says the compute tray must be offline during maintenance, so "
                        "the twin drains it first. The bay as the swapped unit is the twin's "
                        "reading of the published three-bay example tray."
                    ),
                )
            ),
        ],
        config=[
            UseCaseItem(category_id="scale-out-nic", option_id="connectx-9", qty=1,
                        rationale="The card that failed; it leaves with the three others in its bay module."),
            UseCaseItem(category_id="tray-architecture", option_id="midplane-blindmate", qty=1,
                        rationale="The bay module's only internal joins are its own two connectors."),
            UseCaseItem(category_id="cooling", option_id="hose-free-tray", qty=1,
                        rationale="The bay's liquid quick disconnect breaks and remakes with the swap."),
            UseCaseItem(category_id="fabric", option_id="ethernet-fabric", qty=1,
                        rationale="The four faceplate cables unplugged and replugged."),
        ],
        outcomes=[
            Stat(label="Hands-on service time", value="2 x 20 s = 40 s (the twin's arithmetic)"),
            Stat(label="Counterfactual", value="2 x (20 + 2 x 140 + 2 x 95) = 980 s"),
            Stat(label="Internal joins disturbed", value="2 blind mates (IO, liquid), against 2 cables and 2 hoses"),
            Stat(label="A midplane fault", value="every module comes out first: play the scenario 'The midplane assembly fails' on the Assembly page"),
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
                L(
                    standard=(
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
                    novice=(
                        "A cable can make up for two parts being a few millimetres out "
                        "of line with each other. A connector that lines itself up as a "
                        "part slides in, called a blind mate, cannot. The outer case, "
                        "the midplane and every module all have to agree on exactly "
                        "where the connectors are. That makes the document that fixes "
                        "the physical dimensions the real product. In October 2026 "
                        "NVIDIA contributed the designs of the Vera Rubin rack and tray "
                        "to the Open Compute Project, an industry group that shares "
                        "hardware designs, as version 1.2 of its MGX rack and trays "
                        "specification. That document fixes the case, the sizes of the "
                        "bays, the rack's power bar (busbar) and the positions of the "
                        "fittings for cooling liquid. Fixing those is what allows more "
                        "than one company to build trays that fit the same rack. The "
                        "document says that it does not include the designs of "
                        "particular modules and input/output boards, or the electrical "
                        "details of the connection from tray to tray."
                    ),
                    expert=(
                        "A cable absorbs millimetres of misalignment; a blind mate "
                        "cannot, so the mechanical specification is the real product. "
                        "NVIDIA contributed the rack and tray designs to OCP in October "
                        "2026 as MGX rack and trays 1.2, fixing the chassis, bay "
                        "sizes, busbar and coolant fitting positions so several "
                        "companies can build trays for one rack. Specific module and IO "
                        "board designs and the tray-to-tray interconnect's electrical "
                        "details are excluded."
                    ),
                )
            ),
            (
                L(
                    standard=(
                        "For a manufacturer the trade is clear. It gives up the "
                        "freedom to lay out a tray its own way, and it takes on "
                        "tighter tolerances than a harness ever asked for. In "
                        "return its trays fit a rack that another company "
                        "built, and a module from one source can replace a "
                        "module from another. The same argument, on a standard "
                        "server, is the modular hardware of DellPowerEdgeR770/."
                    ),
                    novice=(
                        "For a company that makes these systems, the exchange is clear. "
                        "It gives up the freedom to arrange the inside of a tray in "
                        "its own way. It also has to build to finer limits of accuracy "
                        "than a bundle of cables ever required. In return, its trays "
                        "fit a rack that another company built, and a module from one "
                        "supplier can take the place of a module from another. The "
                        "DellPowerEdgeR770 twin makes the same argument for an ordinary "
                        "server built from standard modules."
                    ),
                    expert=(
                        "The manufacturer gives up layout freedom and takes on tighter "
                        "tolerances than a harness needed. In return its trays fit "
                        "another company's rack and modules interchange across sources. "
                        "DellPowerEdgeR770/ makes the same argument on a standard "
                        "server."
                    ),
                )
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
