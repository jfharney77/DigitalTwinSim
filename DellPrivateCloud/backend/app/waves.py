"""Pure wave planner: where the new hypervisor's hosts come from (TI-071).

A host runs one hypervisor. Before the first virtual machine can move, some
hosts have to be emptied, reinstalled and given to the new platform. Only the
load the remaining hosts can absorb under their ceiling lets a host be freed.
Then the machines that move fill the reinstalled hosts, the old cluster is left
as busy as it started but smaller, and the next wave is worked out from that
smaller cluster. It is smaller, so it can spare fewer hosts each time.

One resource stands in for processor and memory, and every host is alike. Same
purity rule as ``engine.py``: no FastAPI, no IO, no clock. Arithmetic is exact
(``Fraction``), so a host is never lost to float dust.

Sourced: Dell's Private Cloud Tech Book says PowerEdge servers must return to
factory settings before they can join a Nutanix AHV cluster, and gives that
cluster 3 to 32 nodes (https://www.dell.com/en-us/infohub/articles/dell-private-cloud-tech-book,
read through a summarising fetch). Every load figure and duration is an estimate.
"""

from __future__ import annotations

from fractions import Fraction
from math import ceil, floor

from pydantic import Field

from twinkit.models import CamelModel

from .engine import simulate
from .leveling import L

_SWITCH = next(s for s in simulate() if s.phase == "switch")

#: The estate being converted, read from the trace.
HOSTS: int = _SWITCH.compute_units
POOL_TB: float = float(_SWITCH.storage_tb)

# Nutanix AHV cluster sizes in Dell Private Cloud (Dell's Tech Book).
MIN_NEW_CLUSTER = 3
MAX_NEW_CLUSTER = 32
# vSphere cluster minimum from the same page.
MIN_OLD_CLUSTER = 3


class WaveInputs(CamelModel):
    utilisation: float = Field(0.70, ge=0, le=0.95)
    ceiling: float = Field(0.80, ge=0.50, le=0.95)
    share_moving: float = Field(0.40, ge=0, le=1.0)
    days_per_wave: int = Field(5, ge=1, le=60)
    vm_disk_tb: float = Field(200.0, ge=0, le=POOL_TB)


class Wave(CamelModel):
    wave: int
    bought: int          # new servers installed straight onto the new platform
    reinstalled: int     # hosts drained, reset and reinstalled
    old_hosts: int       # on VMware when the wave ends
    new_hosts: int       # on Nutanix when the wave ends
    #: Old cluster while the hosts are out, before anything moves across.
    #: None for a wave that drains nothing.
    drain_utilisation: float | None
    end_day: int


class Assumption(CamelModel):
    label: str
    value: str
    basis: str  # "twin" | "estimate" | "dell"


class WaveResponse(CamelModel):
    inputs: WaveInputs
    hosts: int
    free_hosts: int       # hosts that can be emptied today
    target_hosts: int     # hosts the new platform ends with
    can_start: bool       # without buying anything
    hosts_to_buy: int     # fewest new servers that let the move start and finish
    waves: list[Wave]
    total_days: int
    extra_copy_tb: float  # converted disks held beside the originals
    pool_tb: float
    pool_free_tb: float   # before the move
    verdict: str
    explanation: str
    assumptions: list[Assumption]
    notes: list[str]


def _exact(x: float) -> Fraction:
    return Fraction(str(x))


def free_hosts(hosts: int, utilisation: float, ceiling: float) -> int:
    """floor(hosts x (1 - utilisation / ceiling)), never below zero."""
    return max(0, floor(hosts * (1 - _exact(utilisation) / _exact(ceiling))))


def target_hosts(hosts: int, share_moving: float) -> int:
    """Hosts' worth of load that moves, rounded up to a whole viable cluster."""
    wanted = ceil(hosts * _exact(share_moving))
    return 0 if wanted == 0 else min(hosts, max(wanted, MIN_NEW_CLUSTER))


def _schedule(
    hosts: int, u: Fraction, ceiling: Fraction, target: int, buy: int
) -> list[tuple[int, int, int, int, Fraction | None]] | None:
    """(bought, reinstalled, old, new, drain utilisation) per wave, or None
    if this many bought servers cannot start or cannot finish the move."""
    out: list[tuple[int, int, int, int, Fraction | None]] = []
    converted = new = 0
    while new < target:
        bought = buy if not out else 0
        old = hosts - converted
        load = (hosts - new) * u  # in hosts' worth, still on the old cluster
        spare = max(0, floor(old - load / ceiling))
        moving = min(spare, old, target - new - bought)
        if moving + bought == 0 or (not out and moving + bought < MIN_NEW_CLUSTER):
            return None
        drain = load / (old - moving) if moving and load else None
        converted += moving
        new += moving + bought
        out.append((bought, moving, hosts - converted, new, drain))
    return out


def schedule(inputs: WaveInputs, hosts: int = HOSTS) -> tuple[int, list[Wave]]:
    """Fewest servers to buy (often none) and the waves that follow."""
    u, c = _exact(inputs.utilisation), _exact(inputs.ceiling)
    target = target_hosts(hosts, inputs.share_moving)
    for buy in range(target + 1):
        rows = _schedule(hosts, u, c, target, buy)
        if rows is not None:
            return buy, [
                Wave(
                    wave=i,
                    bought=b,
                    reinstalled=m,
                    old_hosts=old,
                    new_hosts=new,
                    drain_utilisation=None if drain is None else round(float(drain), 4),
                    end_day=i * inputs.days_per_wave,
                )
                for i, (b, m, old, new, drain) in enumerate(rows, start=1)
            ]
    raise AssertionError("buying the whole target always completes")


EXPLANATION = L(
    novice=(
        "One server can run only one hypervisor, the software that splits it "
        "into many virtual computers. So before any virtual computer can move "
        "to the new kind, some servers have to be emptied and set up again "
        "from factory settings. You can only empty a server if the others have "
        "room to take over its work. A very busy estate has no such room, and "
        "then the move cannot begin until more servers are bought. The shared "
        "storage stays where it is. In the all-in-one design each server also "
        "holds disks, so taking one out means first copying its data somewhere "
        "else."
    ),
    plain=(
        "A server runs one hypervisor at a time, so the new platform needs "
        "empty servers before anything can move to it. They come from the old "
        "cluster, which can give up only as many as leave it below its busy "
        "limit. Each wave empties some, resets and reinstalls them, then moves "
        "virtual machines onto them. The shared storage pool does not move. On "
        "a hyperconverged cluster a server's disks leave with it, so the data "
        "has to be rebuilt on the others before each wave."
    ),
    standard=(
        "A host runs one hypervisor, so conversion is a rolling evacuation. "
        "The old cluster gives up the hosts it can spare under its ceiling, "
        "those are reset and reinstalled, the moving virtual machines fill "
        "them, and the next wave is worked out from the smaller cluster left "
        "behind. Only compute hosts change sides: the storage pool stays put, "
        "which is what disaggregation saves here. Moving a hyperconverged node "
        "moves its disks too, so its data must be re-protected on the "
        "remaining nodes first, and that takes room and time of its own."
    ),
    technical=(
        "Rolling evacuation: each wave drains floor(S - L/c) hosts, S the "
        "remaining source hosts, L their load and c the ceiling, then resets, "
        "reinstalls and fills them. S shrinks, so wave size does too. Storage "
        "is external and stays. An HCI node takes its drives along, so each "
        "drain first needs a data evacuation and the free capacity to hold it."
    ),
    expert=(
        "Drain floor(S - L/c) per wave, reset, reinstall, fill; wave size "
        "decays with S. External storage stays. HCI would need data "
        "evacuation before each drain."
    ),
)


def _plural(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


def _verdict(free: int, buy: int, target: int, waves: list[Wave]) -> str:
    if target == 0:
        return "Nothing moves, so no host has to be emptied."
    span = f"{_plural(len(waves), 'wave')}, about {_plural(waves[-1].end_day, 'day')}"
    if buy == 0:
        return (
            f"{_plural(free, 'host')} can be emptied now. "
            f"{target} hosts change sides in {span}."
        )
    if free == 0:
        why = "Cannot start: no host can be emptied."
    elif free < MIN_NEW_CLUSTER:
        why = (
            f"Cannot start: only {_plural(free, 'host')} can be emptied, and the "
            f"new cluster needs {MIN_NEW_CLUSTER}."
        )
    else:
        why = (
            f"Cannot finish: {_plural(free, 'host')} can be emptied now, but the "
            "waves run out before the new cluster is full."
        )
    return f"{why} Buying {_plural(buy, 'server')} gets the move done in {span}."


def plan_waves(inputs: WaveInputs) -> WaveResponse:
    free = free_hosts(HOSTS, inputs.utilisation, inputs.ceiling)
    target = target_hosts(HOSTS, inputs.share_moving)
    buy, waves = schedule(inputs)
    extra = float(_exact(inputs.share_moving) * _exact(inputs.vm_disk_tb))
    pool_free = POOL_TB - inputs.vm_disk_tb

    notes = [
        "One figure stands for processor and memory together. Memory usually "
        "runs out first, so real packing is tighter than this.",
        "The licences for both hypervisors overlap during the move. That cost "
        "is not modelled.",
        "The storage pool stays where it is. Only compute hosts change sides.",
    ]
    if target > MAX_NEW_CLUSTER:
        notes.append(
            f"A Nutanix cluster here holds at most {MAX_NEW_CLUSTER} nodes, so "
            f"{target} hosts would be more than one cluster."
        )
    left = waves[-1].old_hosts if waves else HOSTS
    if 0 < left < MIN_OLD_CLUSTER:
        notes.append(
            f"The old cluster would end with {_plural(left, 'host')}, below the "
            f"{MIN_OLD_CLUSTER} a vSphere cluster needs here."
        )
    if extra > pool_free:
        notes.append(
            "The pool cannot hold all the converted copies beside the originals, "
            "so originals would have to be deleted wave by wave."
        )

    assumptions = [
        Assumption(label="Hosts", value=str(HOSTS), basis="twin"),
        Assumption(label="Storage pool", value=f"{POOL_TB:g} TB", basis="twin"),
        Assumption(label="Utilisation today", value=f"{inputs.utilisation:.0%}", basis="estimate"),
        Assumption(label="Highest utilisation allowed", value=f"{inputs.ceiling:.0%}", basis="estimate"),
        Assumption(label="Share of load moving", value=f"{inputs.share_moving:.0%}", basis="estimate"),
        Assumption(label="Days per wave", value=str(inputs.days_per_wave), basis="estimate"),
        Assumption(label="Virtual machine disks in use", value=f"{inputs.vm_disk_tb:g} TB", basis="estimate"),
        Assumption(
            label="A server is reset to factory settings before it joins Nutanix",
            value="yes",
            basis="dell",
        ),
        Assumption(
            label="Smallest new cluster",
            value=f"{MIN_NEW_CLUSTER} nodes",
            basis="dell",
        ),
    ]
    return WaveResponse(
        inputs=inputs,
        hosts=HOSTS,
        free_hosts=free,
        target_hosts=target,
        can_start=buy == 0,
        hosts_to_buy=buy,
        waves=waves,
        total_days=waves[-1].end_day if waves else 0,
        extra_copy_tb=round(extra, 1),
        pool_tb=POOL_TB,
        pool_free_tb=round(pool_free, 1),
        verdict=_verdict(free, buy, target, waves),
        explanation=EXPLANATION,
        assumptions=assumptions,
        notes=notes,
    )
