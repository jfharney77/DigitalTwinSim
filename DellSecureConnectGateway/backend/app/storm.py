"""An alert storm through one gateway (DCI-169).

``engine.py`` follows one failed drive. Here N servers raise the same alert
together, and the question is how long the last of them waits for its case.
The model is two stages in tandem: the gateway runs ``concurrency``
collections at a time, each taking ``collection_min`` minutes, and the
finished collections share the site's outbound link equally. A case opens
when a server's collection has landed at Dell.

For alerts that all arrive at once the last case opens at

    max( K*D + r*s,  N*s + D )      K = ceil(N/c), r = N - (K-1)*c

where D is the collection time and s the minutes one collection needs on the
whole link. The first term is the last wave landing and clearing the link;
the second is a link that never idles after the first wave lands. The wait is
set by the collections while c*s <= D and by the upload once c*s > D.

Nothing here is a measured or published figure for SCG. The 12 MB is the
twin's illustrative collection size; the 4 minutes and the concurrency are
estimates. What Dell's documents do say, and how each was read, is in
:data:`NOTES`. Pure: an event-driven calculation with no clock and no chance.
"""

from __future__ import annotations

import math
from collections import deque
from typing import Literal

from pydantic import Field

from twinkit.models import CamelModel

from . import engine
from .leveling import L
from .models import SupportState

#: Total devices one gateway monitors (Dell, VE Troubleshooting Guide).
CAPACITY = 8250

CAPACITY_URL = "https://www.dell.com/support/manuals/en-us/secure-connect-gateway/scg_ve_tsg/system-requirements?guid=guid-0a8988da-1bd4-4df7-910a-a98d60ce0bec&lang=en-us"
MAINTENANCE_URL = "https://www.dell.com/support/manuals/en-us/secure-connect-gateway-ve/scg_rest_api_guide/maintenance-mode?guid=guid-489ddd1d-8482-42f5-b470-c870a142e1c4&lang=en-us"


class StormConfig(CamelModel):
    #: N: servers raising the same alert, one alert each.
    alerts: int = Field(400, ge=1, le=CAPACITY)
    #: Minutes over which they arrive, evenly. 0 = all at once.
    arrival_spread_min: float = Field(0.0, ge=0, le=1440)
    #: S, per server. The twin's illustrative collection size.
    collection_mb: float = Field(12.0, gt=0, le=10_000)
    #: D, time to gather it from the iDRAC. Estimate.
    collection_min: float = Field(4.0, gt=0, le=1440)
    #: c, collections the gateway runs at once. Estimate.
    concurrency: int = Field(5, ge=1, le=1000)
    #: B, the site's outbound link.
    uplink_mbps: float = Field(20.0, gt=0, le=100_000)
    #: A what-if: one incident is made of the whole storm, and one collection
    #: is taken for it. No SCG or backend behaviour like this was found.
    dedupe_incident: bool = False


class StormResult(CamelModel):
    first_case_min: float
    last_case_min: float
    bound_by: Literal["collection", "upload"]
    bytes_out_gb: float
    cases: int
    #: (minutes since the alerts began, cases open)
    timeline: list[tuple[float, int]]


def upload_min(cfg: StormConfig) -> float:
    """Minutes one collection takes with the whole link to itself."""
    return cfg.collection_mb * 8 / cfg.uplink_mbps / 60


def _collections(cfg: StormConfig) -> int:
    return 1 if cfg.dedupe_incident else cfg.alerts


def closed_form_last_case(cfg: StormConfig) -> float:
    """The last case for alerts arriving all at once (ignores the spread)."""
    n, c, d, s = _collections(cfg), cfg.concurrency, cfg.collection_min, upload_min(cfg)
    k = math.ceil(n / c)
    r = n - (k - 1) * c
    return max(k * d + r * s, n * s + d)


def bound_by(cfg: StormConfig) -> Literal["collection", "upload"]:
    """Which stage sets the wait: whether a wave of collections clears the
    link before the next wave lands."""
    wave = min(cfg.concurrency, _collections(cfg))
    return "collection" if wave * upload_min(cfg) <= cfg.collection_min + 1e-12 else "upload"


def simulate_storm(cfg: StormConfig) -> StormResult:
    """Event by event. The link is shared equally, and every collection is the
    same size, so uploads finish in the order they started: one virtual clock
    (work done per active upload) is enough."""
    n = _collections(cfg)
    spread = cfg.arrival_spread_min if n > 1 else 0.0
    arrivals = [spread * i / (n - 1) if spread else 0.0 for i in range(n)]

    # Stage 1: c collections at a time, first come first served.
    landed = []
    slot = deque([0.0] * min(cfg.concurrency, n))  # equal durations: slots free in order
    for a in arrivals:
        done = max(a, slot.popleft()) + cfg.collection_min
        slot.append(done)
        landed.append(done)

    # Stage 2: processor sharing.
    size = upload_min(cfg)  # minutes of the whole link per collection
    now = virtual = 0.0
    active: deque[float] = deque()  # virtual finish of each upload in flight
    finished: list[float] = []
    i = 0
    while len(finished) < n:
        next_land = landed[i] if i < n else math.inf
        next_done = now + (active[0] - virtual) * len(active) if active else math.inf
        t = min(next_land, next_done)
        if active:
            virtual += (t - now) / len(active)
        now = t
        if next_done <= next_land:
            active.popleft()
            finished.append(now)
        else:
            active.append(virtual + size)
            i += 1

    timeline: list[tuple[float, int]] = [(0.0, 0)]
    for count, t in enumerate(finished, start=1):
        t = round(t, 3)
        if timeline[-1][0] == t:
            timeline[-1] = (t, count)
        else:
            timeline.append((t, count))
    return StormResult(
        first_case_min=round(finished[0], 3),
        last_case_min=round(finished[-1], 3),
        bound_by=bound_by(cfg),
        bytes_out_gb=round(n * cfg.collection_mb / 1000, 6),
        cases=n,
        timeline=timeline,
    )


# --- the alert-storm scenario on the same map and flows ------------------------

DEFAULT = StormConfig()


def _storm_steps() -> list[dict]:
    """The storm as moments the engine's ledger can run over. The numbers in
    the labels are the default configuration's."""
    base = dict(events=[], audited=0, alerts=0, sent_mb=0.0, wait=0, part="none")
    n = DEFAULT.alerts
    result = simulate_storm(DEFAULT)
    half = next(t for t, count in result.timeline if count >= n // 2)
    total_mb = n * DEFAULT.collection_mb
    return [
        dict(base, phase="watch", case="none", minute=0, cost=1, sent_mb=0.4,
             label="Before the storm — one gateway, one standing line",
             description=L(
                 standard=(
                     "A site with hundreds of servers behind one gateway. It "
                     "holds its standing subscription to Dell and sends "
                     "heartbeats, as on any day. The gateway and the link are "
                     "sized for ordinary faults, one at a time."
                 ),
                 novice=(
                     "A company with hundreds of Dell servers, all reporting "
                     "through one gateway. Today starts like any other day: the "
                     "gateway keeps one line open to Dell and now and then "
                     "calls out to say all is well."
                 ),
                 expert="Idle. One gateway, several hundred servers. Inbound 0.",
             ),
             active_regions=["gw-comms", "firewall", "enterprise", "broker"],
             flows=["telemetry-out"]),
        dict(base, phase="alert", case="none", minute=0, cost=1,
             label="400 servers raise the same alert together",
             description=L(
                 standard=(
                     "A firmware fault, a power event or a cooling failure "
                     "makes 400 servers alert within minutes; here they arrive "
                     "at once. Each iDRAC tells the gateway inside the site. "
                     "Dell's automatic maintenance mode, which stops alert "
                     "processing for a device that raises more than nine "
                     "alerts, does not help: each of these servers raises one."
                 ),
                 novice=(
                     "Something hits the whole room at once, such as a cooling "
                     "failure, and 400 servers report the same problem. Each "
                     "one tells the gateway, inside the building. Dell has a "
                     "protection that stops listening to a single server which "
                     "raises more than nine alerts, but it does not apply here, "
                     "because each server raises only one."
                 ),
                 expert=(
                     "400 single alerts, site-internal. Per-device maintenance "
                     "mode (more than nine alerts) does not trigger."
                 ),
             ),
             active_regions=["server", "idrac", "gw-listener"],
             flows=["alert-in"]),
        dict(base, phase="forward", case="none", minute=1, cost=2, alerts=n, audited=n,
             sent_mb=round(n * 0.1, 1),
             label="Alerts go out — the small messages clear quickly",
             description=L(
                 standard=(
                     "The gateway forwards every alert on port 443. An alert "
                     "is small, so this is not where the time goes."
                 ),
                 novice=(
                     "The gateway passes all 400 warnings on to Dell. Each "
                     "warning is a tiny message, so sending them takes little "
                     "time."
                 ),
                 expert="400 alerts out on 443. Not the bottleneck.",
             ),
             active_regions=["gw-listener", "gw-comms", "gw-audit", "firewall", "enterprise"],
             flows=["telemetry-out"]),
        dict(base, phase="forward", case="none", minute=round(DEFAULT.collection_min), cost=5,
             label="Collections queue — five servers at a time",
             description=L(
                 standard=(
                     "Each case wants a collection, and the gateway gathers "
                     "them a few at a time: five here, four minutes each, both "
                     "estimates. The rest of the servers wait in line. The "
                     "uplink could carry far more than five collections send, "
                     "so it sits idle between waves."
                 ),
                 novice=(
                     "To open a case, Dell wants a bundle of information from "
                     "each server. The gateway can only gather a few bundles at "
                     "once. In this telling it gathers five at a time and each "
                     "takes four minutes, both of them guesses. All the other "
                     "servers wait their turn. The internet connection is not "
                     "busy: it is mostly waiting for the next bundle."
                 ),
                 expert="c = 5, D = 4 min (estimates). Uplink idle between waves.",
             ),
             active_regions=["idrac", "gw-collector", "gw-comms", "gw-audit", "firewall", "enterprise"],
             flows=["collect", "telemetry-out"], audited=1),
        dict(base, phase="case", case="open", minute=round(half), cost=3,
             sent_mb=round(total_mb / 2, 1),
             label="Half the cases are open",
             description=L(
                 standard=(
                     "Cases open in the order collections land. Halfway "
                     "through the queue, half the affected servers are still "
                     "unknown to Dell as cases. Dell has still opened no "
                     "connection into the site."
                 ),
                 novice=(
                     "Each case opens when that server's bundle reaches Dell. "
                     "By now half of the 400 servers have a case and the other "
                     "half are still waiting. Dell has still started no "
                     "connection into the company."
                 ),
                 expert="200 of 400 cases open. Inbound 0.",
             ),
             active_regions=["idrac", "gw-collector", "gw-comms", "firewall", "enterprise", "analysis"],
             flows=["collect", "telemetry-out", "ingest-to-analysis"]),
        dict(base, phase="case", case="open", minute=round(result.last_case_min), cost=4,
             sent_mb=round(total_mb - total_mb / 2, 1), audited=1,
             label="The last case opens — the collections set the wait",
             description=L(
                 standard=(
                     "About five and a third hours after the storm, the last "
                     "server has its case. A faster uplink would not have "
                     "helped; more collections at once would have. All 400 "
                     "cases describe one event, and nothing found in Dell's "
                     "documents says they are grouped into one."
                 ),
                 novice=(
                     "A little over five hours after the problem began, the "
                     "last of the 400 servers has its case. A faster internet "
                     "connection would have made almost no difference. "
                     "Gathering more bundles at the same time would have made a "
                     "large one."
                 ),
                 expert="Last case at about 320 min. Collection-bound at c = 5.",
             ),
             active_regions=["gw-audit", "enterprise", "analysis"],
             flows=["ingest-to-analysis"]),
    ]


def storm_trace() -> list[SupportState]:
    """The default storm with the engine's connection ledger run over it."""
    return engine.run(_storm_steps())


# --- the served answer ---------------------------------------------------------

CONCURRENCY_CHOICES = (1, 5, 10, 20, 40)
UPLINK_CHOICES = (5, 10, 20, 50, 100, 1000)

NOTES = [
    "Estimates: the 4 minutes a collection takes and the number run at once. "
    "Illustrative: the 12 MB per collection. No figure for any of the three "
    "was found published by Dell.",
    "Dell's Virtual Edition Troubleshooting Guide gives 8,250 devices as one "
    "gateway's total capacity, so 400 servers are well within it. It limits a "
    "manually started multiple-device collection to 100 selected devices, "
    "which is a selection limit and not a rate.",
    "Dell's REST API Guide says a device that raises more than nine alerts is "
    "put into maintenance mode automatically. That is per device. Nothing "
    "found describes grouping one alert from many devices into one incident, "
    "so the grouped figure is a what-if.",
]


class StormSource(CamelModel):
    label: str
    url: str


class StormRun(CamelModel):
    concurrency: int
    uplink_mbps: int
    result: StormResult


class StormResponse(CamelModel):
    scenario: str
    title: str
    config: StormConfig
    concurrency_choices: list[int]
    uplink_choices: list[int]
    runs: list[StormRun]
    #: The what-if where one incident takes one collection, per uplink choice.
    grouped: list[StormRun]
    trace: list[SupportState]
    notes: list[str]
    sources: list[StormSource]


def storm_response() -> StormResponse:
    def one(c: int, b: int, dedupe: bool = False) -> StormRun:
        cfg = DEFAULT.model_copy(update=dict(concurrency=c, uplink_mbps=float(b), dedupe_incident=dedupe))
        return StormRun(concurrency=c, uplink_mbps=b, result=simulate_storm(cfg))

    return StormResponse(
        scenario="alert-storm",
        title="An alert storm: 400 servers, one gateway",
        config=DEFAULT,
        concurrency_choices=list(CONCURRENCY_CHOICES),
        uplink_choices=list(UPLINK_CHOICES),
        runs=[one(c, b) for c in CONCURRENCY_CHOICES for b in UPLINK_CHOICES],
        grouped=[one(DEFAULT.concurrency, b, dedupe=True) for b in UPLINK_CHOICES],
        trace=storm_trace(),
        notes=NOTES,
        sources=[
            StormSource(label="Dell: Virtual Edition Troubleshooting Guide, system requirements (8,250 devices; 100 devices per multiple-device collection)", url=CAPACITY_URL),
            StormSource(label="Dell: SCG REST API Guide, maintenance mode (more than nine alerts for a device)", url=MAINTENANCE_URL),
        ],
    )
