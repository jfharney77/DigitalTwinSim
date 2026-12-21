"""What each of the sled's 24 SFP28 cages is for, and when it is lit (DCI-311).

The engine counts ports: 18 fronthaul, 2 transport, 24 on the sled
(``site_arithmetic``). This module spreads that count over the three port
regions so the map can draw every cage as its own cell. It is pure and adds
nothing to the trace: ``GET /api/cages`` serves it beside the trace.

**The order is a drawing choice.** The twin has no per-port map and Dell
publishes none for this build. Fronthaul links fill the OCP cards first and
then the embedded ports, sector by sector; the transport ports follow on the
embedded block (the bring-up lights that block first because the time arrives
there); what is left is spare. The counts are the engine's; the positions are
not a Dell figure.
"""

from __future__ import annotations

from .engine import (
    EMBEDDED,
    FITTED_CARDS,
    PORTS_PER_REGION,
    SITE,
    fronthaul_ports_needed,
    ports_per_radio,
)
from .models import CellSiteState

TRANSPORT = "transport"
SPARE = "spare"

#: The order cages are filled in: the OCP cards, then the embedded block.
FILL_ORDER: tuple[str, ...] = (*FITTED_CARDS, EMBEDDED)


def sector_job(sector: int) -> str:
    return f"fh-{sector}"


def cage_jobs(
    site: dict[str, int] | None = None,
    ports: dict[str, int] | None = None,
) -> dict[str, list[str]]:
    """Region id to one job per cage: ``fh-<sector>``, ``transport`` or
    ``spare``. Raises if the site does not fit the sled."""
    site = SITE if site is None else site
    ports = PORTS_PER_REGION if ports is None else ports
    per_sector = site["radios_per_sector"] * ports_per_radio(site)
    links = [
        sector_job(s)
        for s in range(1, site["sectors"] + 1)
        for _ in range(per_sector)
    ]
    assert len(links) == fronthaul_ports_needed(site)
    if len(links) + site["transport_ports"] > sum(ports.values()):
        raise ValueError("the site needs more ports than the sled has")
    jobs: dict[str, list[str]] = {}
    for region in FILL_ORDER:
        take, links = links[: ports[region]], links[ports[region]:]
        jobs[region] = take
    # The embedded block is filled last, so what is free on the sled is
    # free there: the transport ports always fit once the total does.
    jobs[EMBEDDED] += [TRANSPORT] * site["transport_ports"]
    for region in FILL_ORDER:
        jobs[region] += [SPARE] * (ports[region] - len(jobs[region]))
    return jobs


def transport_links_up(state: CellSiteState, site: dict[str, int] | None = None) -> int:
    """Transport links up and carrying the network's frequency: both of them
    while SyncE is locked, none before it or after it is lost. The bring-up
    reads 0 until the first timing step and 2 from then on."""
    site = SITE if site is None else site
    return site["transport_ports"] if state.frequency_locked else 0


def job_counts(jobs: dict[str, list[str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for cages in jobs.values():
        for job in cages:
            counts[job] = counts.get(job, 0) + 1
    return counts
