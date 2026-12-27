"""How far from its radios a distributed unit may sit (TI-036).

Pure: no FastAPI, no IO, no timers, no randomness. The bring-up engine sizes
one site by ports and cores. This module adds the other limit a planner has,
the fronthaul delay budget: light in fibre and every switch on the path spend
from one fixed one-way figure.

Three kinds of number, kept apart:

* The delay classes are read from the eCPRI transport requirements (V1.2,
  2018-06-25, Table 1A). The budget there includes fibre propagation and
  switching delay. O-RAN's own delay categories and IEEE 802.1CM were not
  read, and a radio vendor's figure may differ, so the reader picks.
* The delay per switch is an estimate the reader picks.
* 4.9 us per km is light in glass with a group index near 1.47. It is per
  kilometre of fibre route, which is longer than the distance on a map.

Nothing here is a Dell figure; Dell states no maximum distance.
"""

from __future__ import annotations

from .engine import SITE, SLED, cores_needed, fronthaul_ports_needed, servers_needed
from .leveling import L
from .models import (
    BudgetClass,
    Placement,
    PoolRow,
    ReachCell,
    ReachMast,
    ReachResponse,
    SourceLink,
)

US_PER_KM = 4.9

#: eCPRI latency classes, maximum one-way frame delay in microseconds.
BUDGET_US: dict[str, int] = {
    "high25": 25,
    "high100": 100,
    "high200": 200,
    "high500": 500,
}
DEFAULT_BUDGET = "high100"

#: Estimate. ADVA's talk says "a few us per network element".
US_PER_HOP = 3.0
HOP_CHOICES = (0.6, 3.0, 5.0, 10.0)
MAX_HOPS = 4

#: Assumption: behind an aggregation switch, this many radios share one
#: 25 GbE link into the sled. It depends on carrier width and antenna layers,
#: and neither is given for this illustrative site.
RADIOS_PER_LINK = 3

#: Illustrative masts and hub, in km of fibre along one route.
MASTS_KM: tuple[tuple[str, float], ...] = (
    ("A", 2.0), ("B", 9.0), ("C", 17.0), ("D", 26.0), ("E", 38.0), ("F", 55.0),
)
HUB_KM = 12.0
LINE_KM = 60.0
MAX_SITES = len(MASTS_KM)


def max_km(
    budget_us: float,
    hops: int = 0,
    us_per_hop: float = US_PER_HOP,
    us_per_km: float = US_PER_KM,
) -> float:
    """Longest fibre route that fits the budget after ``hops`` switches.
    0 when the switches alone use it up."""
    if budget_us < 0 or hops < 0 or us_per_hop < 0 or us_per_km <= 0:
        raise ValueError("budget, hops and delays must not be negative")
    return max(0.0, budget_us - hops * us_per_hop) / us_per_km


def ports_per_site(radios_per_link: int = 1) -> int:
    """Sled ports one site takes: its radio links plus its transport ports."""
    links = -(-fronthaul_ports_needed(SITE) // radios_per_link)
    return links + SITE["transport_ports"]


def pooled_demand(sites: int, radios_per_link: int = 1) -> dict[str, int]:
    """The summed demand of ``sites`` sites, in the shape ``servers_needed``
    reads. Each "sector" entry here is one whole site's worth."""
    return {
        "sectors": sites,
        "radios_per_sector": ports_per_site(radios_per_link)
        - SITE["transport_ports"],
        "transport_ports": sites * SITE["transport_ports"],
        "cores_per_sector": SITE["sectors"] * SITE["cores_per_sector"],
        "shared_cores": sites * SITE["shared_cores"],
    }


def hub_sleds(sites: int, radios_per_link: int = 1) -> int:
    """Sleds at a hub for ``sites`` sites. This lets one site's radios be
    split over two sleds; see ``sites_per_sled`` for the other rule."""
    if sites <= 0:
        return 0
    return servers_needed(pooled_demand(sites, radios_per_link), SLED)


def sites_per_sled(radios_per_link: int = 1) -> int:
    """Whole sites one sled holds if a site may not be split."""
    return min(
        SLED["ports"] // ports_per_site(radios_per_link),
        SLED["cores"] // cores_needed(SITE),
    )


def pool_row(sites: int, radios_per_link: int = 1) -> PoolRow:
    ports = sites * ports_per_site(radios_per_link)
    cores = sites * cores_needed(SITE)
    by_ports = -(-ports // SLED["ports"])
    by_cores = -(-cores // SLED["cores"])
    binds = (
        "both" if by_ports == by_cores else "ports" if by_ports > by_cores else "cores"
    )
    return PoolRow(
        sites=sites,
        ports_needed=ports,
        cores_needed=cores,
        sleds=hub_sleds(sites, radios_per_link),
        set_by=binds,
    )


def placement(
    distances_km: list[float],
    *,
    budget_us: float = BUDGET_US[DEFAULT_BUDGET],
    hops: int = 0,
    us_per_hop: float = US_PER_HOP,
    radios_per_link: int = 1,
) -> Placement:
    """Which masts, given their fibre distance from the hub, one hub can
    serve, and the sleds that takes. A mast beyond reach is listed as
    unservable: it adds no sled, because no sled count brings it closer."""
    reach = max_km(budget_us, hops, us_per_hop)
    served = [i for i, d in enumerate(distances_km) if d <= reach + 1e-9]
    return Placement(
        max_km=reach,
        served=served,
        unservable=[i for i in range(len(distances_km)) if i not in served],
        sleds=hub_sleds(len(served), radios_per_link),
    )


_CLASS_USE: dict[str, str] = {
    "high25": "Ultra-low latency performance",
    "high100": "Full LTE or NR performance",
    "high200": "Installations with fibre links in the 40 km range",
    "high500": "Large latency installations",
}


SOURCES = [
    SourceLink(
        label=(
            "Requirements for the eCPRI Transport Network V1.2 (2018-06-25): "
            "the one-way delay classes, fibre and switching included"
        ),
        url="https://www.cpri.info/downloads/Requirements_for_the_eCPRI_Transport_Network_V1_2_2018_06_25.pdf",
    ),
    SourceLink(
        label=(
            "ADVA, Low latency for DCI and mobile applications (2019): a few "
            "us per network element, 5 us per km of fibre"
        ),
        url="https://www.slideshare.net/slideshow/low-latency-for-dci-and-mobile-applications/180675082",
    ),
    SourceLink(
        label=(
            "Corning SMF-28 Ultra product information: group index about "
            "1.468 (seen in a search excerpt only)"
        ),
        url="https://csmedia.corning.com/media/worldwide/coc/documents/Fiber/product-information-sheets/PI-1424-AEN.pdf",
    ),
]


def reach_response() -> ReachResponse:
    direct = [pool_row(k) for k in range(1, MAX_SITES + 1)]
    shared = [pool_row(k, RADIOS_PER_LINK) for k in range(1, MAX_SITES + 1)]
    return ReachResponse(
        title=L(
            novice=(
                "The server can stand away from the masts, but not far away"
            ),
            standard="How far from its radios can the sled sit?",
            expert="Fronthaul delay budget and hub pooling",
        ),
        intro=L(
            novice=(
                "The sled does not have to stand at the foot of the mast it "
                "serves. It can sit in one building, called a hub, and reach "
                "several masts over optical fibre. The catch is time. The "
                "radio and the server must hear from each other within a "
                "very short, fixed delay, and light needs about 4.9 "
                "millionths of a second to cross each kilometre of fibre. "
                "Every network switch on the way takes a little more. So "
                "there is a longest distance, and a mast past it cannot be "
                "served from that hub however many servers are stacked "
                "there. Drag the hub along the route and watch which masts "
                "stay in reach."
            ),
            standard=(
                "A distributed unit can sit at the mast or at a hub serving "
                "several masts. The link to the radios, the fronthaul, has a "
                "fixed one-way delay budget; fibre spends about 4.9 us of it "
                "per kilometre and each switch spends a few more. That sets "
                "a longest fibre route. Drag the hub and watch which masts "
                "stay inside it and how many sleds the hub then needs."
            ),
            expert=(
                "Hub placement under an eCPRI one-way frame delay class: "
                "reach = (budget - hops x t_hop) / 4.9 us/km of fibre route. "
                "Pooled demand sizes the sleds; reach gates which sites "
                "enter the sum."
            ),
        ),
        caveat=L(
            novice=(
                "Dell does not say how far away a radio may be. The time "
                "limits here come from a public industry document, and real "
                "radios may ask for a different one, so you can choose it. "
                "The delay for each switch is a guess you can change. The "
                "masts and their distances are invented. A cable usually "
                "follows roads, so it is longer than the straight line on a "
                "map."
            ),
            standard=(
                "Dell states no maximum distance. The delay classes are from "
                "the eCPRI transport requirements and include fibre and "
                "switching; O-RAN's categories and IEEE 802.1CM were not "
                "read, and radios differ, so choose the class. The delay per "
                "switch is an estimate. Masts and distances are "
                "illustrative, measured along the fibre, not across the map."
            ),
            expert=(
                "Not a Dell limit. eCPRI V1.2 Table 1A only; O-RAN WG4 "
                "categories and 802.1CM not read. t_hop is an estimate; "
                "distances are illustrative fibre-route km."
            ),
        ),
        pooling_note=L(
            novice=(
                f"Pooling means one hub doing the work of several masts. Each "
                f"mast asks for {cores_needed(SITE)} of the processor's "
                f"working units (cores) and {ports_per_site()} network "
                f"sockets when every radio has its own fibre, and one sled "
                f"has {SLED['cores']} cores and {SLED['ports']} sockets, so "
                f"the sockets run out first. If a switch at the mast lets "
                f"{RADIOS_PER_LINK} radios share a cable, each mast needs "
                f"only {ports_per_site(RADIOS_PER_LINK)} sockets and the "
                f"cores run out first. These counts let one mast's work be "
                f"divided between two sleds. If it may not be, each sled "
                f"serves one mast and the hub needs one sled per mast."
            ),
            standard=(
                f"Direct fibre gives each radio its own port: "
                f"{ports_per_site()} ports and {cores_needed(SITE)} cores a "
                f"site against {SLED['ports']} and {SLED['cores']} a sled, so "
                f"ports run out first. With an aggregation switch, assumed to "
                f"put {RADIOS_PER_LINK} radios on each link, a site takes "
                f"{ports_per_site(RADIOS_PER_LINK)} ports and cores decide. "
                f"The counts let a site's radios split across sleds; kept "
                f"whole, a sled holds one site and each site needs its own "
                f"sled. Dell names the sled's port types, not whether they "
                f"take an aggregated fronthaul."
            ),
            expert=(
                f"Sleds = ceil of summed ports or cores, whichever is larger; "
                f"per site {ports_per_site()} ports direct, "
                f"{ports_per_site(RADIOS_PER_LINK)} at an assumed "
                f"{RADIOS_PER_LINK}:1, {cores_needed(SITE)} cores. Sites "
                f"split across sleds; unsplit it is one per sled. "
                f"Aggregated termination is not a Dell statement."
            ),
        ),
        us_per_km=US_PER_KM,
        budgets=[
            BudgetClass(
                id=key,
                name=key.replace("high", "High"),
                budget_us=us,
                use=_CLASS_USE[key],
            )
            for key, us in BUDGET_US.items()
        ],
        default_budget=DEFAULT_BUDGET,
        us_per_hop=US_PER_HOP,
        hop_choices=list(HOP_CHOICES),
        max_hops=MAX_HOPS,
        radios_per_link=RADIOS_PER_LINK,
        reach=[
            ReachCell(
                budget_id=key,
                hops=hops,
                us_per_hop=per_hop,
                max_km=max_km(us, hops, per_hop),
            )
            for key, us in BUDGET_US.items()
            for hops in range(MAX_HOPS + 1)
            for per_hop in HOP_CHOICES
        ],
        masts=[ReachMast(name=name, km=km) for name, km in MASTS_KM],
        hub_km=HUB_KM,
        line_km=LINE_KM,
        placement=placement([abs(km - HUB_KM) for _, km in MASTS_KM]),
        direct=direct,
        aggregated=shared,
        sources=SOURCES,
    )
