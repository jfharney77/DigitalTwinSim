"""Three situations the Pro Precision 5's memory design changes, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
Quantities count machines or parts; the scenarios and their figures are
illustrative unless the anatomy sources say otherwise.
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="upgrade-in-year-three",
        title="An engineer whose models outgrew the laptop",
        summary=(
            "A mechanical engineer's assemblies have tripled in size since "
            "the laptop was bought with 16 GB. The laptop is otherwise fine."
        ),
        narrative=[
            "The machine was ordered with 16 GB because that was enough for "
            "the work at the time. Three years on, the assemblies are larger "
            "and a simulation runs beside the CAD package. The working set "
            "is about 40 GB, and the SSD is doing memory's job.",
            "This is the trace. The 16 GB module comes out and a 64 GB "
            "module goes in, in about twelve minutes including the first "
            "boot's memory training. The processor, the graphics chip, the "
            "drive and the installed software are untouched.",
            "The honest limits are worth knowing before ordering. There is "
            "one slot, so the 16 GB module is displaced, not kept. 64 GB is "
            "the largest module Dell lists. And the graphics memory, 8 GB "
            "of soldered GDDR7 on the larger chips, cannot follow: if the "
            "bottleneck is the graphics chip's memory, this upgrade does "
            "not help.",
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
            "An IT team supports several hundred mobile workstations and "
            "sees a steady trickle of memory faults."
        ),
        narrative=[
            "Memory fails rarely, but across a fleet it fails regularly. On "
            "laptops with soldered memory each such fault is a mainboard "
            "replacement: a technician visit, a board that carries a "
            "working processor and graphics chip to the scrap or "
            "refurbishment stream, and a machine that comes back needing "
            "its firmware settings and keys restored.",
            "With the memory on a module, the same fault is the middle of "
            "this twin's trace: module out, module in, one long first "
            "boot. The team keeps a few modules on the shelf. The ledger "
            "per incident is one module where it used to be one mainboard "
            "and everything soldered to it.",
            "Two cautions. The diagnosis has to separate a bad module from "
            "a bad memory controller or damaged pads, which would still "
            "mean a board; swapping in a known-good module is the test. "
            "And a compression connector depends on even screw pressure "
            "and clean pads, so the procedure in Dell's service manual "
            "matters more than it does for a stick in a socket.",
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
            "A firm stops ordering every laptop at the largest memory size "
            "just in case, because the decision is no longer final."
        ),
        narrative=[
            "When memory is soldered, the safe purchase is the largest "
            "configuration, because guessing low cannot be fixed. Much of "
            "that memory then sits unused for the life of the machine. "
            "Memory has a manufacturing cost in money and in carbon "
            "whether or not it is ever filled.",
            "With a replaceable module the firm orders to the role: 16 GB "
            "for most, 64 GB for the few who need it now. When a role "
            "changes, the module changes. The 16 GB modules that upgrades "
            "displace go back into stock for new starters or as spares, "
            "which works because LPCAMM2 is a JEDEC standard and not a "
            "part tied to one model.",
            "This is the same argument the Circular Design spec makes "
            "about whole products, at the scale of one part: a component "
            "that can be removed intact has a second life, and one that is "
            "soldered down shares the fate of the board. The trade the "
            "firm accepts is the one the catalog states: a little less "
            "peak speed than soldered memory, and one slot.",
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
