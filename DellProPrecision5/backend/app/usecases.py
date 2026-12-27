"""Three situations the Pro Precision 5's memory design changes, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
Quantities count machines or parts; the scenarios and their figures are
illustrative unless the anatomy sources say otherwise.
"""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="upgrade-in-year-three",
        title="An engineer whose models outgrew the laptop",
        summary=(
            L(
                standard=(
                    "A mechanical engineer's assemblies have tripled in size since "
                    "the laptop was bought with 16 GB. The laptop is otherwise fine."
                ),
                novice=(
                    "A mechanical engineer bought this laptop with 16 GB of memory. "
                    "Since then the designs the engineer works on have grown to "
                    "three times the size. Nothing else about the laptop needs "
                    "replacing."
                ),
                expert=(
                    "Assemblies tripled since a 16 GB purchase; the machine is "
                    "otherwise fine."
                ),
            )
        ),
        narrative=[
            L(
                standard=(
                    "The machine was ordered with 16 GB because that was enough for "
                    "the work at the time. Three years on, the assemblies are larger "
                    "and a simulation runs beside the CAD package. The working set "
                    "is about 40 GB, and the SSD is doing memory's job."
                ),
                novice=(
                    "The laptop was ordered with 16 GB of memory because that was "
                    "enough for the work at the time. Three years later the designs "
                    "are bigger, and a simulation now runs alongside the design "
                    "program (CAD). Together they need about 40 GB of memory at "
                    "once. The laptop does not have that much, so it keeps "
                    "shuffling data out to the storage drive and back. The drive is "
                    "doing a job that memory should be doing, and it is far slower "
                    "at it."
                ),
                expert=(
                    "Bought at 16 GB when that sufficed. Three years on, larger "
                    "assemblies plus a simulation beside CAD give a working set of "
                    "about 40 GB, and the SSD is paging."
                ),
            ),
            L(
                standard=(
                    "This is the trace. The 16 GB module comes out and a 64 GB "
                    "module goes in, in about twelve minutes including the first "
                    "boot's memory training. The processor, the graphics chip, the "
                    "drive and the installed software are untouched."
                ),
                novice=(
                    "This is what the playback shows. The 16 GB module comes out "
                    "and a 64 GB module goes in. It takes about twelve minutes. "
                    "That includes the first start-up afterwards, which is slow "
                    "because the laptop has to test and tune its connection to the "
                    "new memory, a process called memory training. The processor, "
                    "the graphics chip, the storage drive and all the installed "
                    "software are not touched."
                ),
                expert=(
                    "The trace: 16 GB module out, 64 GB in, about twelve minutes "
                    "including first-boot memory training. CPU, GPU, drive and "
                    "software untouched."
                ),
            ),
            L(
                standard=(
                    "The honest limits are worth knowing before ordering. There is "
                    "one slot, so the 16 GB module is displaced, not kept. 64 GB is "
                    "the largest module Dell lists. And the graphics memory, 8 GB "
                    "of soldered GDDR7 on the larger chips, cannot follow: if the "
                    "bottleneck is the graphics chip's memory, this upgrade does "
                    "not help."
                ),
                novice=(
                    "There are honest limits, and they are worth knowing before "
                    "ordering. The laptop has one memory slot. So the 16 GB module "
                    "has to come out to make room, and cannot stay alongside the "
                    "new one. The largest module Dell lists is 64 GB. And the "
                    "graphics chip's own memory cannot be upgraded the same way. On "
                    "the larger graphics chips it is 8 GB of a type called GDDR7, "
                    "soldered in place. If the thing holding the work back is the "
                    "graphics chip's memory, this upgrade will not help."
                ),
                expert=(
                    "Limits: one slot, so the 16 GB module is displaced; 64 GB is "
                    "Dell's largest; and VRAM (8 GB soldered GDDR7 on the larger "
                    "chips) cannot follow. A VRAM bottleneck is not fixed by this."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="model", option_id="pp5-16", qty=1,
                        rationale="The machine the trace is drawn on."),
            UseCaseItem(category_id="memory-form-factor", option_id="ff-lpcamm2", qty=1,
                        rationale="The reason the capacity is still a decision in year three."),
            UseCaseItem(category_id="memory-size", option_id="mem-64", qty=1,
                        rationale="Holds the 40 GB working set with room; also the ceiling."),
            UseCaseItem(category_id="graphics", option_id="gpu-rtx2000", qty=1,
                        rationale="Bought large at order time, because this part cannot be upgraded."),
            UseCaseItem(category_id="service", option_id="svc-self", qty=1,
                        rationale="A cover, a few screws, and one long first boot."),
        ],
        outcomes=[
            Stat(label="Memory", value="16 GB to 64 GB, same 8533 MT/s"),
            Stat(label="Mainboards replaced", value="0"),
            Stat(label="Parts retired", value="1 module, reusable"),
            Stat(label="Time", value="About 12 minutes (illustrative)"),
        ],
    ),
    UseCase(
        id="failed-memory-repair",
        title="A memory fault that does not cost a mainboard",
        summary=(
            L(
                standard=(
                    "An IT team supports several hundred mobile workstations and "
                    "sees a steady trickle of memory faults."
                ),
                novice=(
                    "An IT team looks after several hundred of these laptops. "
                    "Across that many machines, memory faults turn up at a slow and "
                    "steady rate."
                ),
                expert=(
                    "A fleet of several hundred mobile workstations with a steady "
                    "trickle of memory faults."
                ),
            )
        ),
        narrative=[
            L(
                standard=(
                    "Memory fails rarely, but across a fleet it fails regularly. On "
                    "laptops with soldered memory each such fault is a mainboard "
                    "replacement: a technician visit, a board that carries a "
                    "working processor and graphics chip to the scrap or "
                    "refurbishment stream, and a machine that comes back needing "
                    "its firmware settings and keys restored."
                ),
                novice=(
                    "Any one laptop's memory rarely fails. But across hundreds of "
                    "laptops, some memory fails on a regular basis. On laptops "
                    "where the memory is soldered to the main board, every such "
                    "fault means replacing the whole board. A technician has to "
                    "visit. The old board goes off to be scrapped or reconditioned, "
                    "taking a processor and a graphics chip that still work along "
                    "with it. And the laptop comes back needing its low-level "
                    "settings and its security keys put back."
                ),
                expert=(
                    "Rare per machine, regular across a fleet. With soldered memory "
                    "each fault is a mainboard replacement: a technician visit, a "
                    "board carrying a working CPU and GPU to scrap or "
                    "refurbishment, and firmware settings and keys to restore."
                ),
            ),
            L(
                standard=(
                    "With the memory on a module, the same fault is the middle of "
                    "this twin's trace: module out, module in, one long first "
                    "boot. The team keeps a few modules on the shelf. The ledger "
                    "per incident is one module where it used to be one mainboard "
                    "and everything soldered to it."
                ),
                novice=(
                    "When the memory is on a module, the same fault is fixed by the "
                    "middle part of this twin's playback. The module comes out, a "
                    "new module goes in, and the laptop takes one long first "
                    "start-up. The team keeps a few spare modules on a shelf. Each "
                    "incident now uses up one module. Before, it used up one main "
                    "board and everything soldered to it."
                ),
                expert=(
                    "On a module the same fault is the middle of the trace: module "
                    "out, module in, one long first boot. Spares on the shelf. Per "
                    "incident: one module, where it was a mainboard and everything "
                    "soldered to it."
                ),
            ),
            L(
                standard=(
                    "Two cautions. The diagnosis has to separate a bad module from "
                    "a bad memory controller or damaged pads, which would still "
                    "mean a board; swapping in a known-good module is the test. "
                    "And a compression connector depends on even screw pressure "
                    "and clean pads, so the procedure in Dell's service manual "
                    "matters more than it does for a stick in a socket."
                ),
                novice=(
                    "Two warnings go with this. First, the team has to be sure the "
                    "module is really the faulty part. A fault in the processor's "
                    "memory controller, the circuit that talks to the memory, or "
                    "damage to the metal pads on the board would look much the "
                    "same, and either would still mean a new board. The way to tell "
                    "is to fit a module that is known to work and see whether the "
                    "fault goes away. Second, this kind of connector works by being "
                    "pressed together. It depends on the screws pressing evenly and "
                    "on the pads being clean. So following the procedure in Dell's "
                    "service manual matters more here than it does when pushing a "
                    "memory stick into a socket."
                ),
                expert=(
                    "Two cautions. Diagnosis must separate a bad module from a bad "
                    "memory controller or damaged pads, which still mean a board; a "
                    "known-good module is the test. And a compression connector "
                    "depends on even screw pressure and clean pads, so the "
                    "service-manual procedure matters more than with a socketed "
                    "stick."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="model", option_id="pp5-16", qty=300,
                        rationale="An illustrative fleet."),
            UseCaseItem(category_id="memory-size", option_id="mem-32", qty=300,
                        rationale="The fleet's standard build."),
            UseCaseItem(category_id="memory-size", option_id="mem-16", qty=4,
                        rationale="Known-good shelf spares, also used for diagnosis."),
            UseCaseItem(category_id="service", option_id="svc-repair", qty=1,
                        rationale="A memory fault handled as a module swap."),
        ],
        outcomes=[
            Stat(label="Per memory fault", value="1 module, 0 mainboards"),
            Stat(label="On a soldered design", value="1 mainboard and every part soldered to it"),
            Stat(label="Data and OS", value="Untouched; the SSD is not part of the job"),
        ],
    ),
    UseCase(
        id="right-size-and-reuse",
        title="Buying small, growing later, and reusing what comes out",
        summary=(
            L(
                standard=(
                    "A firm stops ordering every laptop at the largest memory size "
                    "just in case, because the decision is no longer final."
                ),
                novice=(
                    "A company used to order every laptop with the most memory "
                    "available, just in case. It stops doing that, because the "
                    "choice of memory size can now be changed later."
                ),
                expert=(
                    "No more maximum-memory orders just in case; the choice is no "
                    "longer final."
                ),
            )
        ),
        narrative=[
            L(
                standard=(
                    "When memory is soldered, the safe purchase is the largest "
                    "configuration, because guessing low cannot be fixed. Much of "
                    "that memory then sits unused for the life of the machine. "
                    "Memory has a manufacturing cost in money and in carbon "
                    "whether or not it is ever filled."
                ),
                novice=(
                    "When memory is soldered to the main board, the safe thing to "
                    "buy is the largest amount on offer. Guessing too low cannot be "
                    "put right later. Much of that memory then goes unused for the "
                    "whole life of the laptop. Memory costs money to make, and "
                    "making it releases carbon, whether or not it is ever filled."
                ),
                expert=(
                    "With soldered memory the safe purchase is the maximum, since a "
                    "low guess is unfixable. Much of it sits unused, at a "
                    "manufacturing cost in money and carbon regardless."
                ),
            ),
            L(
                standard=(
                    "With a replaceable module the firm orders to the role: 16 GB "
                    "for most, 64 GB for the few who need it now. When a role "
                    "changes, the module changes. The 16 GB modules that upgrades "
                    "displace go back into stock for new starters or as spares, "
                    "which works because LPCAMM2 is a JEDEC standard and not a "
                    "part tied to one model."
                ),
                novice=(
                    "With a module that can be replaced, the company orders memory "
                    "to suit each job. Most people get 16 GB, and the few who need "
                    "more straight away get 64 GB. When someone's job changes, "
                    "their module is changed. The 16 GB modules that come out "
                    "during upgrades go back into the store room, for new employees "
                    "or as spares. That works because this kind of module, LPCAMM2, "
                    "is a standard published by JEDEC, the industry body for "
                    "memory. It is not a part made to fit only one model of laptop."
                ),
                expert=(
                    "With a replaceable module the firm orders to the role: 16 GB "
                    "for most, 64 GB for the few. Role changes, module changes. "
                    "Displaced 16 GB modules return to stock, which works because "
                    "LPCAMM2 is a JEDEC standard, not a model-specific part."
                ),
            ),
            L(
                standard=(
                    "This is the same argument the Circular Design spec makes "
                    "about whole products, at the scale of one part: a component "
                    "that can be removed intact has a second life, and one that is "
                    "soldered down shares the fate of the board. The trade the "
                    "firm accepts is the one the catalog states: a little less "
                    "peak speed than soldered memory, and one slot."
                ),
                novice=(
                    "The Circular Design spec in this repo makes the same argument "
                    "about whole products. Here it is applied to a single part. A "
                    "component that can be taken out undamaged can have a second "
                    "life somewhere else. A component that is soldered down shares "
                    "whatever happens to the board. In return the company accepts "
                    "the trade that the catalog states: slightly less top speed "
                    "than soldered memory, and only one slot."
                ),
                expert=(
                    "The Circular Design argument at the scale of one part: "
                    "removable intact means a second life; soldered shares the "
                    "board's fate. The accepted trade is the catalog's: a little "
                    "less peak speed than soldered, and one slot."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="model", option_id="pp5-16", qty=40,
                        rationale="An illustrative department."),
            UseCaseItem(category_id="memory-size", option_id="mem-16", qty=32,
                        rationale="Ordered to the role, not to the worst case."),
            UseCaseItem(category_id="memory-size", option_id="mem-64", qty=8,
                        rationale="For the roles that need it on day one."),
            UseCaseItem(category_id="service", option_id="svc-reuse", qty=1,
                        rationale="Displaced modules return to stock."),
            UseCaseItem(category_id="memory-form-factor", option_id="ff-lpcamm2", qty=1,
                        rationale="What makes the purchase reversible."),
        ],
        outcomes=[
            Stat(label="Memory bought up front", value="1,024 GB where all-64 would be 2,560 GB"),
            Stat(label="Upgrade path", value="Per machine, per role, at the desk"),
            Stat(label="Displaced modules", value="Reused, not scrapped"),
        ],
    ),
]
