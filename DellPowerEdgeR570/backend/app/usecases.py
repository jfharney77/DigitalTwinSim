"""Three fleets a buyer might size an R570 for, each tied to a scenario the
packing engine plays. Every count in the ``outcomes`` is read from the
engine at import; the workload sizes behind them are illustrative.
"""

from __future__ import annotations

from .engine import outcome
from .models import Outcome, Stat, UseCase, UseCaseItem
from .presets import SCENARIOS, scenario_id

_WORDS = {
    "cores": "cores",
    "memory": "memory",
    "accelerators": "accelerator positions",
    "power": "the power budget",
    None: "nothing (one server held it all)",
}


def _run(fleet: str, processor: str, power: str) -> Outcome:
    return outcome(SCENARIOS[scenario_id(fleet, processor, power)])


def _servers(o: Outcome) -> str:
    return f"{o.server_count} server{'' if o.server_count == 1 else 's'}, opened by {_WORDS[o.binding]}"


_DB_E = _run("memory-heavy", "e-core-144", "redundant-800")
_DB_P = _run("memory-heavy", "p-core-86", "redundant-800")
_WEB_E = _run("core-heavy", "e-core-144", "redundant-800")
_WEB_P = _run("core-heavy", "p-core-86", "redundant-800")
_INF_800 = _run("inference", "p-core-86", "single-800")
_INF_1500 = _run("inference", "p-core-86", "redundant-1500")

USE_CASES: list[UseCase] = [
    UseCase(
        id="in-memory-database",
        title="In-memory databases",
        summary=(
            "Workloads that want 16 GB of memory for every vCPU. The P-core "
            "processor's 4 TB ceiling is what they are buying."
        ),
        narrative=[
            "An in-memory database keeps its whole working set in RAM, so "
            "its appetite for memory is far larger than its appetite for "
            "cores. The illustrative fleet here is eight databases of 16 "
            "vCPUs and 256 GB and fourteen cache nodes of 8 vCPUs and "
            "128 GB: 16 GB per vCPU throughout.",
            "On the 144-core E-core processor each R570 stops at 1 TB, "
            "which is four databases. Those four use 64 of the 144 cores. "
            "The next database opens a new server while 80 cores sit idle "
            "on the one before, and the pattern repeats. On the 86-core "
            "P-core processor the ceiling is 4 TB, memory never fills, and "
            "the servers are opened by cores instead. The fleet needs one "
            "server fewer on the processor with fewer cores.",
            "Sixteen 256 GB modules run two to a channel, which Dell's "
            "manual rates at up to 5,200 MT/s, not the 6,400 MT/s of one "
            "module per channel. The engine does not model memory speed.",
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="p-core-86", qty=1,
                        rationale="The 4 TB ceiling comes with the P-core type."),
            UseCaseItem(category_id="memory", option_id="rdimm-256", qty=16,
                        rationale="Sixteen 256 GB modules are the only way the manual lists to reach 4 TB."),
            UseCaseItem(category_id="power", option_id="redundant-800", qty=1,
                        rationale="A database that loses power loses its working set; fit the second supply."),
            UseCaseItem(category_id="storage", option_id="boss-n1", qty=1,
                        rationale="Boot drives off the data bays."),
        ],
        outcomes=[
            Stat(label="On the 144-core E-core processor", value=_servers(_DB_E)),
            Stat(label="Cores bought and stranded there", value=f"{_DB_E.stranded_cores} of {_DB_E.server_count * _DB_E.cores}"),
            Stat(label="On the 86-core P-core processor", value=_servers(_DB_P)),
            Stat(label="Memory ceiling left unused there", value=f"{_DB_P.stranded_memory_gb:,} GB"),
        ],
        scenario_id=_DB_P.scenario_id,
    ),
    UseCase(
        id="web-and-application-tier",
        title="Web and application tier",
        summary=(
            "Many small services at 2 GB per vCPU. Cores are the limit on "
            "either processor, so the one with more cores wins."
        ),
        narrative=[
            "A web tier or a virtual-desktop pool is the opposite shape: "
            "many light workloads, each with a few vCPUs and little memory. "
            "The illustrative fleet is twenty application servers of 12 "
            "vCPUs and 24 GB and twelve web front ends of 4 vCPUs and 8 GB.",
            "Memory never comes close to either ceiling, so every server is "
            "opened by cores on both core types. What changes is how many "
            "servers that takes. 144 E-cores per box hold the fleet in half "
            "as many servers as 86 P-cores do. The engine counts one vCPU "
            "per physical core and ignores the P-core's second thread and "
            "its higher speed per core, so this is a statement about "
            "counts, not about performance.",
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="e-core-144", qty=1,
                        rationale="Cores are the binding resource, so buy the most cores per socket."),
            UseCaseItem(category_id="memory", option_id="rdimm-64", qty=8,
                        rationale="Eight modules is one per channel, the faster arrangement, and 512 GB is more than a server's share of this fleet needs."),
            UseCaseItem(category_id="power", option_id="redundant-800", qty=1,
                        rationale="Two servers carry the whole tier; neither should depend on one supply."),
        ],
        outcomes=[
            Stat(label="On the 144-core E-core processor", value=_servers(_WEB_E)),
            Stat(label="On the 86-core P-core processor", value=_servers(_WEB_P)),
            Stat(label="Cores stranded on E-cores", value=str(_WEB_E.stranded_cores)),
        ],
        scenario_id=_WEB_E.scenario_id,
    ),
    UseCase(
        id="edge-inference",
        title="Inference with three accelerators",
        summary=(
            "Six services that each need a 350 W double-wide card. The "
            "default power supply decides the server count before the "
            "slots do."
        ),
        narrative=[
            "Dell's manual lists up to three double-wide NVIDIA L40S cards "
            "in an R570. The illustrative fleet is six inference services "
            "with one card each, plus three small pre-processing helpers. "
            "Two servers should hold it: three cards in each.",
            "With the single 800 W supply the US store configures by "
            "default, they do not. One card and the rest of the server draw "
            "530 W in this model; a second card would take it past 800 W. "
            "So every card gets a server of its own, each with two empty "
            "accelerator positions, and the servers are opened by power. "
            "With 1500 W supplies three cards fit, the servers are opened "
            "by accelerator positions, and the count drops to two. The "
            "card's 350 W is Dell's figure; the 150 W for an otherwise "
            "empty server and the 30 W per service are illustrative.",
            "The manual attaches conditions to double-wide cards that the "
            "engine does not check: Gold fans, a 1U-height processor heat "
            "sink, a shroud, and the cold-aisle build with eight E3.S "
            "drives. The smaller NVIDIA L4 is a single-width 72 W card "
            "in the manual's list, up to four of them, and is not what "
            "these three positions are for.",
        ],
        config=[
            UseCaseItem(category_id="processor", option_id="p-core-86", qty=1,
                        rationale="Neither cores nor memory binds on this fleet; either type works."),
            UseCaseItem(category_id="accelerators", option_id="l40s", qty=3,
                        rationale="All three double-wide positions."),
            UseCaseItem(category_id="power", option_id="redundant-1500", qty=1,
                        rationale="Three cards draw 1,050 W on their own; one supply must carry that and the server."),
            UseCaseItem(category_id="cooling", option_id="hpr-gold", qty=6,
                        rationale="The manual requires Gold fans with any double-wide card."),
            UseCaseItem(category_id="storage", option_id="e3s-8-cold", qty=1,
                        rationale="The only drive build the manual supports double-wide cards in."),
        ],
        outcomes=[
            Stat(label="With one 800 W supply", value=_servers(_INF_800)),
            Stat(label="With two 1500 W supplies", value=_servers(_INF_1500)),
            Stat(label="Workloads offline when feed A is lost, 1+0", value=str(_INF_800.workloads_offline)),
            Stat(label="Workloads offline when feed A is lost, 1+1", value=str(_INF_1500.workloads_offline)),
        ],
        scenario_id=_INF_1500.scenario_id,
    ),
]
