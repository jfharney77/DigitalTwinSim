"""The inputs the packing engine is run with: processors, power-supply
arrangements, workload fleets, and the scenarios made from them. Pure data.

What is sourced and what is not (the README has the full table):

* Processor names, core and thread counts are the options Dell's US
  configurator listed on 2026-12-05.
* The memory ceiling per core type is the largest configuration in Table 24
  of Dell's Installation and Service Manual (Rev. A02): 1 TB with an E-core
  processor (sixteen 64 GB RDIMMs, the largest module the table lists for
  E-cores) and 4 TB with a P-core processor (sixteen 256 GB RDIMMs). Dell's
  product page says the same and attaches "with R1S option" to the P-core
  line without defining it; neither document says why the E-core list stops
  at 64 GB, and this twin does not guess.
* The supply ratings and the 1+0 and 1+1 arrangements are the configurator's.
  The single 800 W supply is the default the US store page showed.
* The three double-wide accelerator positions and the 350 W card are the
  manual's GPU list (up to three NVIDIA L40S 48 GB 350 W double-width).
* Every workload (its vCPUs, memory and watts), the 150 W empty-server draw
  and the fleets themselves are illustrative. Nothing here is a measurement.
"""

from __future__ import annotations

from .models import (
    Fleet,
    PowerSupply,
    Processor,
    Scenario,
    ScenarioInfo,
    SparePolicy,
    WorkloadGroup,
)

#: Dell's manual, Table 24: maximum system capacity by core type, in GB.
E_CORE_CEILING_GB = 1024
P_CORE_CEILING_GB = 4096
#: Dell's manual, Table 25.
DIMM_SLOTS = 16
#: Dell's manual, GPU specifications: up to three double-width cards.
ACCELERATOR_SLOTS = 3
#: Illustrative draw of an R570 with no workload on it.
BASE_WATTS = 150

PROCESSORS: dict[str, Processor] = {
    p.id: p
    for p in [
        Processor(
            id="e-core-144", name="Xeon 6 6780E, 144 E-cores", core_type="e-core",
            cores=144, threads=144,
            memory_ceiling_gb=E_CORE_CEILING_GB, largest_dimm_gb=64,
        ),
        Processor(
            id="e-core-96", name="Xeon 6 6740E, 96 E-cores", core_type="e-core",
            cores=96, threads=96,
            memory_ceiling_gb=E_CORE_CEILING_GB, largest_dimm_gb=64,
        ),
        Processor(
            id="p-core-86", name="Xeon 6 6787P, 86 P-cores", core_type="p-core",
            cores=86, threads=172,
            memory_ceiling_gb=P_CORE_CEILING_GB, largest_dimm_gb=256,
        ),
        Processor(
            id="p-core-64", name="Xeon 6 6761P, 64 P-cores", core_type="p-core",
            cores=64, threads=128,
            memory_ceiling_gb=P_CORE_CEILING_GB, largest_dimm_gb=256,
        ),
    ]
}

POWER: dict[str, PowerSupply] = {
    p.id: p
    for p in [
        PowerSupply(
            id="single-800", name="One 800 W supply (1+0), Dell's US default",
            supplies=1, redundant=False, rated_watts=800, arrangement="1+0",
        ),
        PowerSupply(
            id="redundant-800", name="Two 800 W supplies (1+1)",
            supplies=2, redundant=True, rated_watts=800, arrangement="1+1",
        ),
        PowerSupply(
            id="redundant-1500", name="Two 1500 W supplies (1+1)",
            supplies=2, redundant=True, rated_watts=1500, arrangement="1+1",
        ),
    ]
}

FLEETS: dict[str, Fleet] = {
    f.id: f
    for f in [
        Fleet(
            id="memory-heavy",
            name="In-memory databases and caches",
            summary="16 GB of memory for every vCPU: 240 vCPUs and 3,840 GB in 22 workloads.",
            groups=[
                WorkloadGroup(kind="db", label="In-memory database", count=8,
                              vcpus=16, memory_gb=256, accelerators=0, watts=90),
                WorkloadGroup(kind="cache", label="Cache node", count=14,
                              vcpus=8, memory_gb=128, accelerators=0, watts=45),
            ],
        ),
        Fleet(
            id="core-heavy",
            name="Web and application tier",
            summary="2 GB of memory for every vCPU: 288 vCPUs and 576 GB in 32 workloads.",
            groups=[
                WorkloadGroup(kind="app", label="Application server", count=20,
                              vcpus=12, memory_gb=24, accelerators=0, watts=40),
                WorkloadGroup(kind="web", label="Web front end", count=12,
                              vcpus=4, memory_gb=8, accelerators=0, watts=15),
            ],
        ),
        Fleet(
            id="inference",
            name="Inference services with one accelerator each",
            summary="Six services that each need a double-wide 350 W card, and three small helpers.",
            groups=[
                WorkloadGroup(kind="infer", label="Inference service, one 350 W card", count=6,
                              vcpus=8, memory_gb=64, accelerators=1, watts=380),
                WorkloadGroup(kind="prep", label="Pre-processing helper", count=3,
                              vcpus=4, memory_gb=16, accelerators=0, watts=15),
            ],
        ),
    ]
}

DEFAULT_FLEET_ID = "memory-heavy"
DEFAULT_PROCESSOR_ID = "e-core-144"
DEFAULT_POWER_ID = "single-800"


def scenario_id(
    fleet_id: str, processor_id: str, power_id: str, spare_policy: SparePolicy = "none"
) -> str:
    suffix = "--spare" if spare_policy == "n+1" else ""
    return f"{fleet_id}--{processor_id}--{power_id}{suffix}"


def build_scenario(
    fleet_id: str, processor_id: str, power_id: str, spare_policy: SparePolicy = "none"
) -> Scenario:
    return Scenario(
        id=scenario_id(fleet_id, processor_id, power_id, spare_policy),
        spare_policy=spare_policy,
        fleet=FLEETS[fleet_id],
        processor=PROCESSORS[processor_id],
        power=POWER[power_id],
        overcommit_percent=100,
        base_watts=BASE_WATTS,
        accelerator_slots=ACCELERATOR_SLOTS,
    )


#: Every fleet on every processor under every power arrangement, first with no
#: spare and then again with one (the "--spare" ids).
SCENARIOS: dict[str, Scenario] = {
    s.id: s
    for s in (
        build_scenario(f, p, w, spare)
        for spare in ("none", "n+1")
        for f in FLEETS
        for p in PROCESSORS
        for w in POWER
    )
}

DEFAULT_SCENARIO_ID = scenario_id(DEFAULT_FLEET_ID, DEFAULT_PROCESSOR_ID, DEFAULT_POWER_ID)
DEFAULT_SCENARIO = SCENARIOS[DEFAULT_SCENARIO_ID]

SCENARIO_INFOS: list[ScenarioInfo] = [
    ScenarioInfo(
        id=s.id,
        title=f"{s.fleet.name} on the {s.processor.name}"
        + (", with room to lose one server" if s.spare_policy == "n+1" else ""),
        summary=f"{s.fleet.summary} Power: {s.power.name}."
        + (" Spare policy: N+1." if s.spare_policy == "n+1" else ""),
        spare_policy=s.spare_policy,
        fleet_id=s.fleet.id,
        fleet_name=s.fleet.name,
        processor_id=s.processor.id,
        processor_name=s.processor.name,
        power_id=s.power.id,
        power_name=s.power.name,
    )
    for s in SCENARIOS.values()
]
