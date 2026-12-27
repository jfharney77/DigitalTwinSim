"""How many of the rack's 18 compute trays to hold back as spares (DCI-263).

The trace ends with "the tray is returned". This module asks what the time
that takes is worth at rack level. The NVLink domain is the rack, so a job
laid out across it cannot take a tray from the rack next door: a job on all
18 trays waits for the whole repair, and a job on 17 restarts from its
checkpoint on the idle one, at the price of an eighteenth of the rack all the
time.

The model (derivation and deviations: ``spec_spares.md``):

- Trays fail independently at rate ``lam`` while powered, idle ones included.
  A failed tray is away for an exponentially distributed time with mean ``T``;
  ``crews`` trays can be in repair at once. The number of trays down is a
  birth-death chain with birth rate ``(n - j) lam`` and death rate
  ``min(j, crews) / T``.
- A job on ``m`` trays can run while at least ``m`` are up:
  ``A(m) = sum of pi_j for j <= n - m``.
- While it runs it is interrupted at rate ``m lam``. With Young's first-order
  checkpoint interval ``tau = sqrt(2C / (m lam))`` the wasted share is
  ``W = C/tau + m lam (tau/2 + R)``.
- Goodput, as a share of the whole rack: ``G(m) = (m/n) A(m) (1 - W(m))``.

Nothing here is NVIDIA's. The failure rate is arithmetic on Meta's published
interruption counts for a different GPU, system and site, and counts every
unexpected interruption as a tray that must be repaired. The repair times,
the checkpoint cost and the restart time are this twin's estimates.
``tools/nvl72_spares_tables.py`` rebuilds every number another way (a linear
solve of the chain, a seeded event simulation, and the exact renewal formula
for checkpoint waste) and ``tests/test_spares.py`` holds the two together.

Pure, like the engine: no IO, no clock, no randomness.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from .leveling import L
from .models import (
    SourceLink,
    SpareCase,
    SpareCrossover,
    SpareInput,
    SpareQuestion,
    SpareRate,
    SpareRepair,
    SpareRow,
    SparesResponse,
)

#: Compute trays in the rack and GPUs in a tray (NVIDIA; ``catalog.py``).
TRAYS = 18
GPUS_PER_TRAY = 4

# Meta's Llama 3 paper, section 3.3.4 and Table 5 (read 19 December 2026).
LLAMA_URL = "https://arxiv.org/pdf/2407.21783"
LLAMA_UNEXPECTED_INTERRUPTIONS = 419
LLAMA_WINDOW_DAYS = 54
LLAMA_GPUS = 16_384

_LLAMA = SourceLink(
    label=(
        "Meta, The Llama 3 Herd of Models (arXiv 2407.21783), section 3.3.4 "
        "and Table 5: 466 job interruptions in a 54-day snapshot of "
        "pre-training, 419 of them unexpected, on up to 16K H100 GPUs"
    ),
    url=LLAMA_URL,
)

#: Unexpected interruptions per tray-sized group of GPUs per day. Arithmetic
#: on Meta's counts, not a figure for this tray.
TRAY_FAIL_PER_DAY = (
    LLAMA_UNEXPECTED_INTERRUPTIONS / LLAMA_WINDOW_DAYS / LLAMA_GPUS * GPUS_PER_TRAY
)

#: Estimates.
CHECKPOINT_MIN = 5.0
RESTART_MIN = 15.0
THREE_TIMES = 3.0

RATE_IDS = ("baseline", "three-times")
_RATE_MULTIPLIER = {"baseline": 1.0, "three-times": THREE_TIMES}
REPAIR_HOURS = (4.0, 8.0, 24.0, 72.0, 168.0)
CREW_CHOICES = (1, 2)
DEFAULT_RATE_ID = "baseline"
DEFAULT_REPAIR_HOURS = 72.0
DEFAULT_CREWS = 1
#: The table shows a job on 18, 17, 16 and 15 trays.
ROWS_SHOWN = 4

#: Bisection bracket for a crossover, in hours.
CROSS_LO, CROSS_HI = 1.0, 2000.0


class SpareInputs(NamedTuple):
    trays: int = TRAYS
    tray_fail_per_day: float = TRAY_FAIL_PER_DAY
    repair_hours: float = DEFAULT_REPAIR_HOURS
    crews: int = DEFAULT_CREWS
    checkpoint_min: float = CHECKPOINT_MIN
    restart_min: float = RESTART_MIN


def stationary(n: int, lam_h: float, mu_h: float, crews: int) -> list[float]:
    """Share of time j = 0..n trays are down, by the product formula."""
    weights = [1.0]
    for j in range(n):
        weights.append(weights[-1] * (n - j) * lam_h / (min(j + 1, crews) * mu_h))
    total = sum(weights)
    return [w / total for w in weights]


def _row(inp: SpareInputs, pi: list[float], m: int) -> SpareRow:
    lam_h = inp.tray_fail_per_day / 24.0
    can_run = sum(pi[: inp.trays - m + 1])
    job_rate = m * lam_h
    checkpoint_h = inp.checkpoint_min / 60.0
    tau = math.sqrt(2.0 * checkpoint_h / job_rate)
    waste = checkpoint_h / tau + job_rate * (tau / 2.0 + inp.restart_min / 60.0)
    return SpareRow(
        trays_used=m,
        spares=inp.trays - m,
        can_run=can_run,
        tau_hours=tau,
        waste=waste,
        goodput=m / inp.trays * can_run * (1.0 - waste),
    )


def spare_table(inp: SpareInputs, rows: int = ROWS_SHOWN) -> list[SpareRow]:
    """A job on n, n-1, ... trays, unrounded."""
    pi = stationary(inp.trays, inp.tray_fail_per_day / 24.0, 1.0 / inp.repair_hours, inp.crews)
    return [_row(inp, pi, m) for m in range(inp.trays, inp.trays - rows, -1)]


def goodput(inp: SpareInputs, m: int) -> float:
    pi = stationary(inp.trays, inp.tray_fail_per_day / 24.0, 1.0 / inp.repair_hours, inp.crews)
    return _row(inp, pi, m).goodput


def crossover(inp: SpareInputs, m: int) -> float | None:
    """The mean repair time, in hours, at which a job on ``m - 1`` trays
    starts to beat a job on ``m``. None if goodput never crosses between
    1 and 2,000 hours."""

    def gap(hours: float) -> float:
        at = inp._replace(repair_hours=hours)
        return goodput(at, m) - goodput(at, m - 1)

    lo, hi = CROSS_LO, CROSS_HI
    if gap(lo) <= 0.0 or gap(hi) >= 0.0:
        return None
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if gap(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def rule_of_thumb_hours(inp: SpareInputs, m: int) -> float:
    """The small-rho estimate of the same crossover.

    Going from ``k`` spares to ``k + 1`` gives up 1/(n - k) of the job and
    wins back the time exactly ``k + 1`` trays are down, about
    ``n!/(n-k-1)! rho^(k+1)`` divided by the crews' product
    ``min(1, r) min(2, r) ...``. Setting the two equal gives rho, and
    ``T = rho / lam``. For k = 0 this is ``1 / (n^2 lam)``."""
    n = inp.trays
    k = n - m
    falling = math.prod(n - i for i in range(k + 1))
    served = math.prod(min(i, inp.crews) for i in range(1, k + 2))
    rho = (served / ((n - k) * falling)) ** (1.0 / (k + 1))
    return rho / (inp.tray_fail_per_day / 24.0)


def _round_row(r: SpareRow) -> SpareRow:
    return SpareRow(
        trays_used=r.trays_used,
        spares=r.spares,
        can_run=round(r.can_run, 4),
        tau_hours=round(r.tau_hours, 2),
        waste=round(r.waste, 4),
        goodput=round(r.goodput, 4),
    )


def case(rate_id: str, inp: SpareInputs) -> SpareCase:
    rows = spare_table(inp)
    best = max(rows, key=lambda r: r.goodput)
    pi = stationary(inp.trays, inp.tray_fail_per_day / 24.0, 1.0 / inp.repair_hours, inp.crews)
    return SpareCase(
        rate_id=rate_id,
        fail_per_day=round(inp.tray_fail_per_day, 6),
        repair_hours=inp.repair_hours,
        crews=inp.crews,
        rows=[_round_row(r) for r in rows],
        best_trays_used=best.trays_used,
        down_shares=[round(p, 4) for p in pi[:4]],
    )


def inputs_for(rate_id: str, repair_hours: float, crews: int) -> SpareInputs:
    return SpareInputs(
        tray_fail_per_day=TRAY_FAIL_PER_DAY * _RATE_MULTIPLIER[rate_id],
        repair_hours=repair_hours,
        crews=crews,
    )


def _inputs() -> list[SpareInput]:
    return [
        SpareInput(
            id="trays",
            label="Compute trays in the NVLink domain",
            value=TRAYS,
            unit="trays",
            basis="source",
            note="NVIDIA: 72 GPUs in 18 compute trays. NVIDIA says the rack "
            "has shipped; how a running rack behaves with one tray out, and "
            "how often trays fail, are not published.",
        ),
        SpareInput(
            id="fail-per-day",
            label="Tray failure rate",
            value=round(TRAY_FAIL_PER_DAY, 6),
            unit="per day",
            basis="derived",
            note=(
                f"An estimate for this tray. Meta counted "
                f"{LLAMA_UNEXPECTED_INTERRUPTIONS} unexpected interruptions in "
                f"{LLAMA_WINDOW_DAYS} days on up to {LLAMA_GPUS:,} H100 GPUs; "
                f"scaled to {GPUS_PER_TRAY} GPUs that is one every "
                f"{1 / TRAY_FAIL_PER_DAY:.0f} days. A different GPU, system and "
                "site. About 78% of those interruptions were hardware, and an "
                "interruption is not always a tray that has to be pulled, so "
                "as a rate of repairs this is on the high side."
            ),
            source=_LLAMA,
        ),
        SpareInput(
            id="three-times",
            label="Harsher case",
            value=THREE_TIMES,
            unit="times the rate",
            basis="estimate",
            note="An early-life fleet, or a count that is harder on CPUs, "
            "network cards and cold plates.",
        ),
        SpareInput(
            id="repair-hours",
            label="Mean time to return a tray",
            value=DEFAULT_REPAIR_HOURS,
            unit="hours",
            basis="estimate",
            note="From the fault to the tray back in the job: drain, "
            "diagnosis, the swap, the whole-tray test and any wait for a "
            "part. 4 hours stands for a module on site, 72 for a part in "
            "transit, 168 for a return to depot. The trace's hands-on "
            "seconds are a small part of any of them.",
        ),
        SpareInput(
            id="crews",
            label="Trays in repair at once",
            value=DEFAULT_CREWS,
            unit="crews",
            basis="estimate",
            note="One, with two shown.",
        ),
        SpareInput(
            id="checkpoint-min",
            label="Time to write a checkpoint",
            value=CHECKPOINT_MIN,
            unit="minutes",
            basis="estimate",
            note="Illustrative.",
        ),
        SpareInput(
            id="restart-min",
            label="Time to restart the job",
            value=RESTART_MIN,
            unit="minutes",
            basis="estimate",
            note="Illustrative: reload the checkpoint and form the job again.",
        ),
    ]


_REPAIR_LABELS = {
    4.0: "4 hours, a module on site",
    8.0: "8 hours, the next shift",
    24.0: "24 hours, next-day part",
    72.0: "72 hours, a part in transit",
    168.0: "168 hours, a return to depot",
}

_TITLE = "How many trays to hold back as spares"

_INTRO = L(
    novice=(
        "The trace above ends when the repaired tray goes back into the "
        "cabinet. That can take hours or days, mostly waiting for a part. The "
        "18 trays in this cabinet are wired to each other so closely that a "
        "large job runs on all of them in step, and it cannot swap in a tray "
        "from the cabinet next door. So the operator has a choice. Run the job "
        "on all 18 trays, and it stops every time one tray is away. Or run it "
        "on 17 and keep one idle, so the job can restart on the idle tray "
        "within minutes. The idle tray is one eighteenth of the cabinet doing "
        "nothing. This table works out which choice gets more work done. Every "
        "rate in it is an estimate, and none of them is NVIDIA's."
    ),
    plain=(
        "A tray being serviced is out of the rack's job for as long as the "
        "repair takes. The rack's 72 GPUs are joined by NVLink, NVIDIA's "
        "GPU-to-GPU link, and that link stops at the rack, so a job spread "
        "across the rack cannot use a tray from another rack in place of a "
        "missing one. A job on all 18 trays waits for the whole repair. A job "
        "on 17 restarts from its last checkpoint on the spare, and pays one "
        "eighteenth of the rack all the time. The table shows useful work as a "
        "share of the whole rack for each choice. The failure rate is borrowed "
        "from another machine and the repair times are estimates."
    ),
    standard=(
        "The NVLink domain is the rack, so a job laid out across it cannot "
        "borrow a tray from the next rack. A job on all 18 trays stops for the "
        "whole repair; a job on 17 restarts from its checkpoint on the idle "
        "tray, at the price of an eighteenth of the rack all the time. This "
        "table treats the trays as a repairable 18-tray system and gives "
        "goodput, useful work as a share of the whole rack, for a job on 18, "
        "17, 16 or 15 trays. Every rate is an estimate: the failure rate is "
        "arithmetic on Meta's published counts for H100 systems, and the "
        "repair times are the twin's."
    ),
    technical=(
        "Trays as a repairable k-out-of-18 system: birth-death chain on trays "
        "down, exponential repair, Young's checkpoint interval for the waste. "
        "Goodput G(m) = (m/18) A(m) (1 - W(m)). Failure rate scaled from "
        "Meta's Llama 3 interruption counts (H100, another site); repair "
        "times, checkpoint and restart costs are estimates."
    ),
    expert=(
        "k-of-18 repairable model, G(m) = (m/18)·A(m)·(1−W). λ scaled from "
        "Meta's H100 counts; T, C, R estimated. Not NVIDIA's figures."
    ),
)

_QUESTION = SpareQuestion(
    prompt="Why can't the job borrow a tray from the next rack?",
    answer=L(
        novice=(
            "Because the fast wiring stops at the cabinet wall. Inside one "
            "cabinet every graphics processor has a direct, very fast "
            "connection to every other one, through the copper spine at the "
            "back. A job that is spread across all of them counts on that. "
            "The cabinet next door is reached over the ordinary network at "
            "the front, which is slower and works differently. A tray over "
            "there is outside the group, so it cannot stand in for one that "
            "is missing here. The only stand-in is a tray already inside this "
            "cabinet that the job was not using."
        ),
        standard=(
            "NVLink, the GPU-to-GPU link on the rack's copper spine, joins "
            "the 72 GPUs of one rack and ends there. A job laid out on that "
            "all-to-all domain depends on it. The next rack is reached over "
            "the scale-out network on the faceplate, a different and slower "
            "path, so a tray there is outside the domain and cannot replace "
            "one inside it. A spare has to be one of this rack's own 18 "
            "trays, left idle."
        ),
        expert=(
            "The NVLink domain is the rack: 18 trays on one spine. Rack to "
            "rack is scale-out Ethernet or InfiniBand, outside the domain. "
            "A spare must be one of the 18."
        ),
    ),
)

_NOTE = L(
    novice=(
        "Read the table as a rule, not a recommendation. With the borrowed "
        "failure rate, keeping one tray idle starts to pay once a broken tray "
        "takes about 41 hours to come back, and a second idle tray only past "
        "about 205 hours. If trays fail three times as often, those become "
        "about 14 and 68 hours. Fail half as often and the hours double. How "
        "often the job saves its progress hardly changes the answer. Real "
        "figures for this cabinet are not published."
    ),
    standard=(
        "Read the result as crossover repair times, not as one recommended "
        "layout. At the baseline rate one spare beats none once the mean time "
        "to return a tray passes about 41 hours, and a second spare pays only "
        "past about 205 hours; at three times the rate, about 14 and 68 hours. "
        "The crossovers move in inverse proportion to the failure rate. The "
        "checkpoint interval (about 11 hours) and its cost (about 1.5%) barely "
        "change with the choice, so this is a decision about repair time, not "
        "checkpoint tuning."
    ),
    expert=(
        "Crossovers, one crew: 18→17 at about 41 h (14 h at 3×), 17→16 at "
        "about 205 h (68 h). They scale as 1/λ. τ* ≈ 11 h, W ≈ 1.5% for every "
        "m. Estimates throughout."
    ),
)

_LIMITS = [
    "The failure rate is borrowed from H100 systems at another site. No "
    "failure or repair figure for this rack is published.",
    "Every interruption is treated as a tray that has to be repaired. Many "
    "real interruptions clear with a restart, which would lower the rate of "
    "repairs and lengthen every crossover.",
    "Trays are assumed to fail independently. A cooling or power fault can "
    "take several at once, and that is not modelled.",
    "The rest of the rack is assumed to keep running while one tray is out. "
    "NVIDIA says the tray must be taken offline for service and does not say "
    "what the other 17 do meanwhile.",
    "A job may need a tray count that divides its layout, such as 16. The "
    "table shows what that costs at each repair time.",
    "The checkpoint waste is Young's first-order formula. The exact renewal "
    "formula differs from it by less than 0.1 points in every row shown.",
]


def spares_response(custom: SpareInputs | None = None) -> SparesResponse:
    rates = [
        SpareRate(
            id=rid,
            label="Baseline rate" if rid == "baseline" else "Three times the rate",
            multiplier=_RATE_MULTIPLIER[rid],
            fail_per_day=round(TRAY_FAIL_PER_DAY * _RATE_MULTIPLIER[rid], 6),
            mtbf_days=round(1.0 / (TRAY_FAIL_PER_DAY * _RATE_MULTIPLIER[rid]), 1),
        )
        for rid in RATE_IDS
    ]
    cases = [
        case(rid, inputs_for(rid, hours, crews))
        for rid in RATE_IDS
        for crews in CREW_CHOICES
        for hours in REPAIR_HOURS
    ]
    crossovers = []
    for rid in RATE_IDS:
        for crews in CREW_CHOICES:
            inp = inputs_for(rid, DEFAULT_REPAIR_HOURS, crews)
            for m in (TRAYS, TRAYS - 1):
                hours = crossover(inp, m)
                crossovers.append(
                    SpareCrossover(
                        rate_id=rid,
                        crews=crews,
                        from_trays=m,
                        to_trays=m - 1,
                        repair_hours=None if hours is None else round(hours, 1),
                        rule_of_thumb_hours=round(rule_of_thumb_hours(inp, m), 1),
                    )
                )
    return SparesResponse(
        trays=TRAYS,
        gpus_per_tray=GPUS_PER_TRAY,
        title=_TITLE,
        intro=_INTRO,
        inputs=_inputs(),
        rates=rates,
        repairs=[SpareRepair(hours=h, label=_REPAIR_LABELS[h]) for h in REPAIR_HOURS],
        crew_choices=list(CREW_CHOICES),
        default_rate_id=DEFAULT_RATE_ID,
        default_repair_hours=DEFAULT_REPAIR_HOURS,
        default_crews=DEFAULT_CREWS,
        cases=cases,
        crossovers=crossovers,
        custom=None if custom is None else case("custom", custom),
        question=_QUESTION,
        note=_NOTE,
        limits=_LIMITS,
    )
