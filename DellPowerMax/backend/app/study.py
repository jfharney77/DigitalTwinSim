"""The battery panel's data and the scenario list (DCI-193). Pure: it arranges
``sps.py``'s arithmetic into the models the API serves, built once."""

from __future__ import annotations

from functools import lru_cache

from . import sps
from .leveling import L
from .models import (
    PairRow,
    ReplaceRow,
    ScenarioInfo,
    SourceLink,
    SpsStudy,
    Stat,
    SweepRow,
)

POWER_ON_ID = "power-on"
BATTERY_AGING_ID = "battery-aging"

AGES = tuple(range(8))
SWEEP_TEMPS = (25, 35)
LIMITS_GB = (384, 512, 640, 768)
REPLACE_TEMPS = (20, 25, 30, 35, 40)
RHOS = (0.0, 0.5, 0.9)

SCENARIOS = [
    ScenarioInfo(
        id=POWER_ON_ID,
        name="Power-on",
        summary=L(
            standard="The bring-up from AC to serving I/O.",
            novice="Watch the array start, from plugging it in to storing data.",
        ),
    ),
    ScenarioInfo(
        id=BATTERY_AGING_ID,
        name="An ageing vault battery",
        summary=L(
            novice=(
                "The same start-up, but the twin asks how much unsaved data the "
                "emergency battery could still rescue as it gets older and warmer."
            ),
            standard=(
                "The same bring-up, with the standby battery's age and cabinet "
                "air changing how much write cache it can still vault."
            ),
            expert="Power-on with the SPS vault-energy budget on the self-test step.",
        ),
    ),
]

SOURCES = [
    SourceLink(
        label=(
            "Dell EMC PowerMax Reliability, Availability, and Serviceability "
            "white paper H17064.2, October 2018 (PowerMax 2000/8000, a mirror copy)"
        ),
        url="https://cdn2.hubspot.net/hubfs/1885982/dell-emc-powermax-reliability-availability-and-serviceability-technical-white-paper.pdf",
    ),
]


@lru_cache(maxsize=1)
def study() -> SpsStudy:
    sweep = []
    for temp in SWEEP_TEMPS:
        for age in AGES:
            state = sps.battery_state(age, temp)
            q, _ = sps.aged(sps.PACK, sps.AGING, age, temp)
            naive = sps.naive_runtime_s(sps.PACK, q)
            sweep.append(SweepRow(
                age_years=age,
                cabinet_c=temp,
                runtime_s=round(state.runtime_s, 1),
                stranded_soc=round(state.stranded_soc, 3),
                limit_gb=round(state.limit_gb, 1),
                stop_reason=state.stop_reason,
                naive_runtime_s=round(naive, 1),
                naive_limit_gb=round(sps.limit_from_runtime_gb(sps.FLUSH, naive), 1),
            ))

    replace_by = []
    for limit in LIMITS_GB:
        for temp in REPLACE_TEMPS:
            years = sps.crossing_years(limit, temp)
            replace_by.append(ReplaceRow(
                limit_gb=limit, cabinet_c=temp,
                years=None if years is None else round(years, 1),
            ))

    pack, flush = sps.PACK, sps.FLUSH
    z = sps.failure_z(sps.SELF_TEST_SIGMA, flush.margin)
    assumptions = [
        Stat(label="Pack", value=f"{pack.cells} lithium-ion cells in series, {pack.q0_ah:g} Ah new"),
        Stat(label="Series resistance, new", value=f"{pack.r0_ohm:g} ohm"),
        Stat(label="Director load while flushing", value=f"{flush.power_w:g} W at {100 * flush.eta:g}% converter efficiency"),
        Stat(label="Vault write rate", value=f"{flush.vault_gbps:g} GB/s per director, plus {flush.t_fix_s:g} s to start"),
        Stat(label="Runtime margin", value=f"{flush.margin:g}"),
        Stat(label="Ageing", value="square root of time, 20% capacity fade and 60% resistance rise at 5 years and 25 °C"),
        Stat(label="Self-test error", value=f"{100 * sps.SELF_TEST_SIGMA:g}% of the reading"),
    ]

    return SpsStudy(
        intro=L(
            novice=(
                "If the mains fails, each unit's battery has to run it long enough "
                "to copy unsaved writes to flash. An old or warm battery runs for "
                "less time, so it can rescue less. The battery also stops early: "
                "its voltage drops too low while some charge is still inside."
            ),
            standard=(
                "A director's battery delivers a fixed power until its terminal "
                "voltage reaches the cut-off. Age and heat fade its capacity and "
                "raise its resistance, so it strands more charge and covers fewer "
                "gigabytes of unsaved writes."
            ),
            expert=(
                "Constant-power discharge of a series pack with one series "
                "resistance; voltage cut-off binds, Arrhenius square-root ageing."
            ),
        ),
        caveat=L(
            novice=(
                "Every battery and flush number here is an estimate chosen to show "
                "how the pieces fit. Dell does not publish them, so do not read "
                "any of these figures as PowerMax's."
            ),
            standard=(
                "Every battery, load, vault and policy constant here is an "
                "illustrative estimate. The model's shape is the point; none of "
                "these gigabytes or years is a PowerMax figure."
            ),
            expert="All constants illustrative; no figure is Dell's.",
        ),
        limit_note=L(
            novice=(
                "The twin assumes only writes that are not yet stored need saving. "
                "Whether PowerMax saves only those or more of its cache was not "
                "found in the Dell paper read. If it saved a whole estimated cache "
                "of 1,024 gigabytes, only a nearly new battery would manage it."
            ),
            standard=(
                "The limit assumes only write-pending data is flushed. Dell's "
                "paper says the part of global memory that is saved is written to "
                "flash, without saying whether that is the write-pending data or "
                "more. Saving a whole cache of 1,024 GB per director (an "
                "estimate) would need a nearly new battery at 25 °C."
            ),
            expert=(
                "Dirty-only assumed; the saved portion of global memory is not "
                "specified in the source. Dump-all at 1,024 GB needs a near-new pack."
            ),
        ),
        mirror_note=L(
            novice=(
                "Each unit keeps a copy of the other's cache. That protects you "
                "when one battery comes up short, or one unit fails to save. It "
                "does not protect you when both batteries come up short, and two "
                "batteries of the same age in the same warm cabinet are likely to "
                "do so together. Changing them on different dates helps. These "
                "chances show the effect of that link; they are not a real "
                "failure rate."
            ),
            standard=(
                "Mirroring protects a write against one failed flush. It does not "
                "protect it against two, and two batteries of one age, in one "
                "cabinet, tested by one firmware, have errors that move together. "
                "Stagger replacement dates within a pair and set the limit from "
                "the weaker reading. The probabilities illustrate correlation; "
                "they are not a field data-loss rate."
            ),
            expert=(
                "Loss needs both flushes to fail; correlated self-test error "
                "erodes the mirror. Illustrative probabilities, not a field rate."
            ),
        ),
        replace_note=L(
            novice=(
                "Suppose the array always allowed the same amount of unsaved "
                "data. This table shows how old the battery can get before it "
                "could no longer rescue that much."
            ),
            standard=(
                "For a write-pending limit held fixed, the age at which the "
                "battery, not the policy, becomes the constraint."
            ),
            expert="Crossing age of a fixed write-pending limit, by bisection.",
        ),
        assumptions=assumptions,
        dell_states=[
            "PowerMax 2000 and 8000 use lithium-ion standby power supplies, two per engine.",
            "Those supplies maintain power during the vaulting process for up to 5 minutes.",
            "The part of global memory that is saved is written to flash in multiple copies.",
            "The system resumes after power-up once the supplies can support another vault.",
            "The paper covers the earlier generation; nothing was read for the 2500 and 8500.",
        ],
        sweep=sweep,
        replace_by=replace_by,
        single_flush_probability=sps.normal_cdf(-z),
        single_flush_probability_other_convention=sps.normal_cdf(
            -(flush.margin - 1) / sps.SELF_TEST_SIGMA),
        pair_loss=[
            PairRow(rho=rho, probability=sps.pair_loss_probability(
                sps.SELF_TEST_SIGMA, flush.margin, rho))
            for rho in RHOS
        ],
        dump_all_runtime_s=round(flush.margin * sps.flush_seconds(flush, sps.DUMP_ALL_GB), 1),
        sources=SOURCES,
    )
