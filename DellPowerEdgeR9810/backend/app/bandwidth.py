"""Memory bandwidth per core and loaded latency for the R9810 (DCI-385).

Pure, like the engine: closed-form arithmetic on exact fractions, no IO, no
clock, no randomness. ``GET /api/bandwidth`` serves ``bandwidth_response()``;
``/api/placement`` is untouched.

What is sourced. Dell: memory "up to 12,800 MT/s" and "up to 192" cores for
the R9810, announced for 2027. The Register (read 2026-12-18): 16 channels of
DDR5 at 8,000 MT/s, "or 12,800 MT/s when using MRDIMMs", and no simultaneous
multithreading, so one core runs one thread. Chips and Cheese (read
2026-12-18): 1.6 TB/s of memory bandwidth for the family, which is what
16 x 8 bytes x 12.8 GT/s comes to. StorageReview (read 2026-12-18): the R770
with up to 86 P-cores per processor, eight channels each, up to 6,400 MT/s.

What is an estimate, and labelled so wherever it is shown: the workload (the
trace's 160 threads at 40 million accesses a second), one 64-byte line of
traffic per access, the sustained share of peak ``ETA``, the idle latency
``IDLE_LATENCY_NS`` and the service scale ``SERVICE_NS``. No vendor has
published an idle or loaded latency for Diamond Rapids.
"""

from __future__ import annotations

from fractions import Fraction
from math import ceil

from .engine import (
    ACCESSES_PER_THREAD_M,
    CORES,
    MEMORY_CHANNELS,
    MEMORY_MTS,
    R770_CHANNELS_PER_SOCKET,
    R770_MEMORY_MTS,
    R770_P_CORES_PER_SOCKET,
    R770_SOCKETS,
    SOCKETS,
    THREADS,
    simulate,
)
from .leveling import L
from .models import (
    BandwidthMachine,
    BandwidthPoint,
    BandwidthResponse,
    BandwidthSaturation,
    BandwidthStep,
    BandwidthSum,
)

#: Bytes moved per transfer on one DDR5 channel (a 64-bit data bus).
BYTES_PER_TRANSFER = 8
#: Bytes of traffic per access: one cache line. An estimate, and a floor.
LINE_BYTES = 64
#: Estimate: the share of the bus's peak that sustained traffic reaches.
ETA = Fraction(80, 100)
#: Estimate: nanoseconds for an access that misses the caches on an idle bus.
IDLE_LATENCY_NS = 110
#: Estimate: the service scale of the queueing term, nanoseconds.
SERVICE_NS = 50
#: The load the saturation question is asked at.
TARGET = Fraction(90, 100)
#: The Register and Chips and Cheese: Intel's top Diamond Rapids part.
FAMILY_CORES = 256
#: The curve's points, percent of the sustained ceiling.
CURVE_PERCENTS = list(range(0, 91, 5))


def peak_gbps(channels: int, mts: int) -> Fraction:
    """The bus's peak in GB/s: channels x 8 bytes x MT/s."""
    if channels <= 0 or mts <= 0:
        raise ValueError("channels and MT/s must be positive")
    return Fraction(channels * BYTES_PER_TRANSFER * mts, 1000)


def demand_gbps(threads: int, accesses_m: int | Fraction, line: int = LINE_BYTES) -> Fraction:
    """Traffic in GB/s: threads x million accesses a second x bytes a line."""
    if threads < 0 or accesses_m < 0 or line <= 0:
        raise ValueError("threads and accesses cannot be negative")
    return Fraction(threads) * Fraction(accesses_m) * line / 1000


def utilisation(demand: Fraction, peak: Fraction, eta: Fraction = ETA) -> Fraction:
    """Demand as a share of the sustained ceiling, eta x peak."""
    if not 0 < eta <= 1:
        raise ValueError("eta must be above 0 and at most 1")
    if peak <= 0:
        raise ValueError("peak must be positive")
    return Fraction(demand) / (eta * peak)


def loaded_latency_ns(
    rho: Fraction | float, l0: int = IDLE_LATENCY_NS, s: int = SERVICE_NS
) -> Fraction:
    """Idle latency plus the M/D/1 wait, ``s x rho / (2 (1 - rho))``."""
    rho = Fraction(rho)
    if rho < 0:
        raise ValueError("utilisation cannot be negative")
    if rho >= 1:
        raise ValueError(
            "at or past the sustained ceiling the queue has no steady state"
        )
    return l0 + s * rho / (2 * (1 - rho))


def threads_to(
    rho: Fraction,
    peak: Fraction,
    accesses_m: int = ACCESSES_PER_THREAD_M,
    eta: Fraction = ETA,
    line: int = LINE_BYTES,
) -> int:
    """Whole threads at ``accesses_m`` each that load the bus to ``rho``."""
    return ceil(rho * eta * peak / demand_gbps(1, accesses_m, line))


def accesses_m_to(
    rho: Fraction,
    peak: Fraction,
    cores: int,
    eta: Fraction = ETA,
    line: int = LINE_BYTES,
) -> Fraction:
    """Million accesses a second on each of ``cores`` that load it to ``rho``."""
    return rho * eta * peak * 1000 / (cores * line)


def _machine(id_, label, status, sockets, channels_per_socket, mts, cores_per_socket):
    channels = sockets * channels_per_socket
    cores = sockets * cores_per_socket
    peak = peak_gbps(channels, mts)
    demand = demand_gbps(THREADS, ACCESSES_PER_THREAD_M)
    rho = utilisation(demand, peak)
    full = demand_gbps(cores, ACCESSES_PER_THREAD_M)
    full_rho = utilisation(full, peak)
    return BandwidthMachine(
        id=id_,
        label=label,
        status=status,
        sockets=sockets,
        channels=channels,
        mts=mts,
        cores=cores,
        peak_gbs=float(peak),
        per_core_gbs=round(float(peak / cores), 2),
        sustained_gbs=round(float(ETA * peak), 1),
        utilisation=round(float(rho), 4),
        loaded_latency_ns=round(float(loaded_latency_ns(rho)), 1),
        all_cores_demand_gbs=round(float(full), 2),
        all_cores_utilisation=round(float(full_rho), 4),
        all_cores_latency_ns=round(float(loaded_latency_ns(full_rho)), 1),
    )


def machines() -> list[BandwidthMachine]:
    return [
        _machine(
            "r9810", "R9810, one socket", "announced",
            SOCKETS, MEMORY_CHANNELS, MEMORY_MTS, CORES,
        ),
        _machine(
            "r770", "R770, two sockets", "shipping",
            R770_SOCKETS, R770_CHANNELS_PER_SOCKET, R770_MEMORY_MTS,
            R770_P_CORES_PER_SOCKET,
        ),
    ]


def saturation() -> BandwidthSaturation:
    peak = peak_gbps(MEMORY_CHANNELS, MEMORY_MTS)
    needed = threads_to(TARGET, peak)
    to_target = accesses_m_to(TARGET, peak, CORES)
    return BandwidthSaturation(
        target_percent=int(TARGET * 100),
        demand_gbs=round(float(TARGET * ETA * peak), 1),
        threads_needed=needed,
        cores=CORES,
        reachable=needed <= CORES,
        accesses_per_core_m_to_target=round(float(to_target), 1),
        accesses_per_core_m_to_ceiling=round(
            float(accesses_m_to(Fraction(1), peak, CORES)), 1
        ),
        rate_multiple=round(float(to_target / ACCESSES_PER_THREAD_M), 1),
    )


def steps() -> list[BandwidthStep]:
    """The trace's ``memory_accesses_m`` as GB/s and as a share of the
    R9810's sustained ceiling: zero until the workload runs."""
    peak = peak_gbps(MEMORY_CHANNELS, MEMORY_MTS)
    out = []
    for state in simulate():
        demand = demand_gbps(1, state.memory_accesses_m)
        out.append(BandwidthStep(
            step=state.step,
            memory_demand_gbs=float(demand),
            memory_utilisation=round(float(utilisation(demand, peak)), 4),
        ))
    return out


def _gbs(value: float) -> str:
    return f"{value:,.1f} GB/s"


def sums(ms: list[BandwidthMachine], demand: Fraction) -> list[BandwidthSum]:
    r9810, r770 = ms
    eta = int(ETA * 100)
    return [
        BandwidthSum(
            label="R9810 peak",
            expression=(
                f"{r9810.channels} channels x {BYTES_PER_TRANSFER} bytes "
                f"x {r9810.mts / 1000:g} GT/s"
            ),
            value=_gbs(r9810.peak_gbs),
        ),
        BandwidthSum(
            label="R9810 per core",
            expression=f"{_gbs(r9810.peak_gbs)} / {r9810.cores} cores",
            value=f"{r9810.per_core_gbs:.2f} GB/s",
        ),
        BandwidthSum(
            label="R770 peak",
            expression=(
                f"{r770.sockets} sockets x {R770_CHANNELS_PER_SOCKET} channels "
                f"x {BYTES_PER_TRANSFER} bytes x {r770.mts / 1000:g} GT/s"
            ),
            value=_gbs(r770.peak_gbs),
        ),
        BandwidthSum(
            label="R770 per core",
            expression=f"{_gbs(r770.peak_gbs)} / {r770.cores} P-cores",
            value=f"{r770.per_core_gbs:.2f} GB/s",
        ),
        BandwidthSum(
            label="Workload traffic (estimate)",
            expression=(
                f"{THREADS} threads x {ACCESSES_PER_THREAD_M} M accesses/s "
                f"x {LINE_BYTES} bytes"
            ),
            value=_gbs(float(demand)),
        ),
        BandwidthSum(
            label="R9810 load (estimate)",
            expression=f"{_gbs(float(demand))} / ({eta}% x {_gbs(r9810.peak_gbs)})",
            value=f"{r9810.utilisation * 100:.1f}%",
        ),
        BandwidthSum(
            label="R770 load (estimate)",
            expression=f"{_gbs(float(demand))} / ({eta}% x {_gbs(r770.peak_gbs)})",
            value=f"{r770.utilisation * 100:.1f}%",
        ),
        BandwidthSum(
            label="R9810 loaded latency (estimate)",
            expression=(
                f"{IDLE_LATENCY_NS} ns + {SERVICE_NS} ns x "
                f"{r9810.utilisation:g} / (2 x (1 - {r9810.utilisation:g}))"
            ),
            value=f"{r9810.loaded_latency_ns:.1f} ns",
        ),
        BandwidthSum(
            label="R770 loaded latency (estimate)",
            expression=(
                f"{IDLE_LATENCY_NS} ns + {SERVICE_NS} ns x "
                f"{r770.utilisation:g} / (2 x (1 - {r770.utilisation:g}))"
            ),
            value=f"{r770.loaded_latency_ns:.1f} ns",
        ),
    ]


def bandwidth_response() -> BandwidthResponse:
    ms = machines()
    demand = demand_gbps(THREADS, ACCESSES_PER_THREAD_M)
    peak = peak_gbps(MEMORY_CHANNELS, MEMORY_MTS)
    return BandwidthResponse(
        machines=ms,
        threads=THREADS,
        accesses_per_thread_m=ACCESSES_PER_THREAD_M,
        line_bytes=LINE_BYTES,
        demand_gbs=float(demand),
        eta_percent=int(ETA * 100),
        idle_latency_ns=IDLE_LATENCY_NS,
        service_ns=SERVICE_NS,
        curve=[
            BandwidthPoint(
                utilisation_percent=p,
                latency_ns=round(float(loaded_latency_ns(Fraction(p, 100))), 1),
            )
            for p in CURVE_PERCENTS
        ],
        saturation=saturation(),
        steps=steps(),
        family_cores=FAMILY_CORES,
        family_per_core_gbs=round(float(peak / FAMILY_CORES), 2),
        sums=sums(ms, demand),
        verdict=L(
            novice=(
                "Think of memory as a road and each read as a car. This "
                "server's road is wide for the number of workers it has, so "
                "the program in this walk-through fills less than a third of "
                "it and each read waits very little. The same program on the "
                "two-processor R770 would fill almost two thirds of a "
                "narrower road and wait longer. The traffic and the waiting "
                "times are estimates."
            ),
            plain=(
                "The workload in this trace uses about 31% of what this "
                "server's memory can carry, and about 63% of what the "
                "two-socket R770's can. Fuller memory makes each access wait "
                "longer: about 121 billionths of a second here against about "
                "152 on the R770. Even with a thread on every one of the 192 "
                "cores, this workload could not fill the R9810's memory. "
                "The loads and waits are estimates."
            ),
            standard=(
                "The trace's workload loads this socket's memory to about 31% "
                "of its sustained ceiling, where the R770 would run at about "
                "63%: about 121 ns of loaded latency against 152 ns. No thread "
                "count at the trace's access rate can saturate the R9810, so "
                "the workload is latency-bound here and not bandwidth-bound. "
                "The loads and latencies are estimates."
            ),
            technical=(
                "rho = D / (eta B): 0.3125 on the R9810 and 0.625 on the R770 "
                "for D = 409.6 GB/s. Loaded latency L0 + S rho / (2 (1 - rho)) "
                "gives 121.4 ns against 151.7 ns. rho = 0.9 needs 461 threads "
                "at 40 M accesses/s and there are 192 cores with no SMT, so "
                "the workload stays latency-bound. eta, L0 and S are estimates."
            ),
            expert=(
                "rho 0.3125 vs 0.625; 121.4 vs 151.7 ns (M/D/1, estimates). "
                "rho 0.9 needs 461 threads; 192 cores. Latency-bound."
            ),
        ),
        note=L(
            novice=(
                "Dell says how fast this server's memory can run and how many "
                "processor cores it can have, and that it goes on sale in "
                "2027. A reporter says Intel gave the number of memory "
                "channels. The twin worked out the rest. Three figures are its "
                "own guesses: how much of the top speed memory keeps up in "
                "practice (80%), how long a read takes when nothing else is "
                "happening (110 billionths of a second), and how fast waiting "
                "grows as memory fills (a scale of 50). Nobody has published "
                "measurements for this processor, so read the results as "
                "sizes, not as promises."
            ),
            plain=(
                "The memory speed (12,800 MT/s) and the 192 cores are Dell's "
                "figures for a server it has announced for 2027. The sixteen "
                "channels are Intel's, as reported by Techzine and The "
                "Register. The R770 figures are from a StorageReview review. "
                "Three inputs are the twin's estimates: memory sustains 80% of "
                "its peak, an access on idle memory takes 110 ns, and the "
                "waiting scale is 50 ns. No measured latency has been "
                "published for this processor."
            ),
            standard=(
                "Dell states the speed (up to 12,800 MT/s) and the cores (up "
                "to 192) for a server announced for 2027; the sixteen channels "
                "are Intel's as reported by Techzine and The Register; the "
                "R770's eight channels a socket, 6,400 MT/s and 86 P-cores are "
                "from StorageReview. Estimates: the sustained share of peak "
                "(80%), the idle latency (110 ns), the service scale (50 ns) "
                "and the workload itself. The latency form is the M/D/1 "
                "waiting term; no measured latency for Diamond Rapids has "
                "been published."
            ),
            technical=(
                "Sourced: 12,800 MT/s and 192 cores (Dell, announced for "
                "2027), 16 channels (Intel via Techzine and The Register), "
                "R770 2 x 8 channels at 6,400 MT/s and 2 x 86 P-cores "
                "(StorageReview). Estimates: eta 0.80, L0 110 ns, S 50 ns, the "
                "workload, one 64-byte line per access. M/D/1 wait; no "
                "published idle or loaded latency for Diamond Rapids."
            ),
            expert=(
                "Sourced: MT/s, cores, channels. Estimates: eta 0.80, L0 "
                "110 ns, S 50 ns, workload, 64 B per access. M/D/1."
            ),
        ),
        demand_note=L(
            novice=(
                "The traffic figure is a floor. It counts one small block of "
                "64 bytes for every read. Real processors also fetch data "
                "ahead of time and write changed data back, which can double "
                "the traffic."
            ),
            standard=(
                "The demand is a lower bound: one 64-byte line per access, "
                "reads and writes not split. Prefetch and write-backs can "
                "double the traffic."
            ),
            expert="Demand is a floor: 64 B per access, no prefetch or RFO.",
        ),
        module_note=L(
            novice=(
                "The top memory speed needs a special kind of memory module, "
                "called an MRDIMM, according to The Register. With ordinary "
                "modules the same processor runs memory at 8,000, which would "
                "give 1,024 GB/s instead of 1,638.4. The walk-through fits "
                "one module on each channel. Dell has not said which modules "
                "the R9810 takes or how many fit."
            ),
            standard=(
                "The Register reports 12,800 MT/s only with MRDIMMs, and "
                "8,000 MT/s with ordinary DDR5 (1,024 GB/s peak in place of "
                "1,638.4). The trace fits one module per channel; whether the "
                "top speed holds with two is unpublished, and Dell names no "
                "module type or slot count. Intel's top part has 256 cores, "
                "which would share the same bus at 6.40 GB/s a core; Dell "
                "states up to 192 for this server."
            ),
            expert=(
                "12,800 MT/s is MRDIMM only (The Register); RDIMM 8,000 gives "
                "1,024 GB/s. 1DPC assumed. 256-core part: 6.40 GB/s a core."
            ),
        ),
    )
