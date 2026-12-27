"""A fleet's cold start, and what one shared cache saves (DCI-264).

The trace starts one host. Here ``hosts`` hosts like host A start the same
image at the same moment, each with an empty cache, and the answer is for the
last one to become ready.

* Direct: every host pulls the profile from the registry through one site
  uplink, so each gets the least of its own link, an even share of the uplink,
  and the registry's cap per client if one is given.
* Shared cache: one pull fills a site cache over the uplink, and when it is
  complete every host reads from the cache at the least of its own link and an
  even share of what the cache can serve.

The profile and the fixed and load seconds are the engine's, so a change
there changes this table. The uplink, cache and host-link rates are
illustrative inputs. That NIM's artifacts can be downloaded ahead of time is
NVIDIA's (the Operator's NIMCache, and ``download-to-cache`` on the air-gap
page); the timings are the twin's. No per-client registry limit was found on
the pages read, so ``registry_client_gbps`` defaults to none.

Same purity rule as the engine: no FastAPI, no IO, no timers, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .engine import (
    DETECT_SECONDS,
    DOWNLOAD_GB_PER_SECOND,
    HOST_A,
    PROXY_SECONDS,
    SELECT_SECONDS,
    describe,
    load_seconds,
    profile_files_gb,
    select_profile,
)
from .leveling import L
from .models import FleetPath, FleetResponse, FleetRow

PROFILE = select_profile(HOST_A)
assert PROFILE is not None
PROFILE_GB = profile_files_gb(PROFILE)

#: Proxy, detect and select: the seconds before a start asks for any file.
FIXED_SECONDS = PROXY_SECONDS + DETECT_SECONDS + SELECT_SECONDS

HOST_LINK_GBPS = DOWNLOAD_GB_PER_SECOND * 8  # the trace's own 1 Gb/s
UPLINK_GBPS = 10.0
CACHE_GBPS = 40.0
HOST_LINK_CHOICES = (HOST_LINK_GBPS, 25.0)
TABLE_HOSTS = (1, 4, 8, 16, 32, 64)
DEFAULT_HOSTS = 16
SWEEP_HOSTS = 64
#: How far ``crossover`` looks before it answers "never in range".
MAX_HOSTS = 1024


@dataclass(frozen=True)
class FleetInputs:
    hosts: int = DEFAULT_HOSTS
    host_link_gbps: float = HOST_LINK_GBPS
    uplink_gbps: float = UPLINK_GBPS
    cache_gbps: float = CACHE_GBPS
    profile_gb: float = PROFILE_GB
    registry_client_gbps: float | None = None

    def __post_init__(self) -> None:
        rates = [self.host_link_gbps, self.uplink_gbps, self.cache_gbps]
        if self.registry_client_gbps is not None:
            rates.append(self.registry_client_gbps)
        if self.hosts < 1 or self.profile_gb <= 0 or min(rates) <= 0:
            raise ValueError("a fleet needs a host, a profile and rates above zero")


def _path(inp: FleetInputs, download_s: float, registry_gb: float) -> FleetPath:
    ready = FIXED_SECONDS + download_s + load_seconds(inp.profile_gb)
    return FleetPath(
        download_s=round(download_s, 6),
        ready_s=round(ready, 6),
        registry_gb=registry_gb,
    )


def _registry_rate(inp: FleetInputs, link_gbps: float, pullers: int) -> float:
    rate = min(link_gbps, inp.uplink_gbps / pullers)
    cap = inp.registry_client_gbps
    return rate if cap is None else min(rate, cap)


def direct(inp: FleetInputs) -> FleetPath:
    """Every host pulls its own copy from the registry."""
    rate = _registry_rate(inp, inp.host_link_gbps, inp.hosts)
    return _path(inp, inp.profile_gb * 8 / rate, inp.profile_gb * inp.hosts)


def shared_cache(inp: FleetInputs) -> FleetPath:
    """One pull into the site cache, then every host reads from it."""
    gigabits = inp.profile_gb * 8
    fill = gigabits / _registry_rate(inp, inp.cache_gbps, 1)
    read = gigabits / min(inp.host_link_gbps, inp.cache_gbps / inp.hosts)
    return _path(inp, fill + read, inp.profile_gb)


def crossover(inp: FleetInputs) -> int | None:
    """The smallest fleet the shared cache makes ready sooner; a tie is not a
    win. ``None`` when no fleet up to ``MAX_HOSTS`` is."""
    for n in range(1, MAX_HOSTS + 1):
        at = replace(inp, hosts=n)
        if shared_cache(at).ready_s < direct(at).ready_s:
            return n
    return None


def row(inp: FleetInputs) -> FleetRow:
    return FleetRow(hosts=inp.hosts, direct=direct(inp), shared_cache=shared_cache(inp))


def fleet(inp: FleetInputs) -> FleetResponse:
    return FleetResponse(
        profile=describe(*PROFILE),
        profile_gb=inp.profile_gb,
        host_link_gbps=inp.host_link_gbps,
        host_link_choices=list(HOST_LINK_CHOICES),
        uplink_gbps=inp.uplink_gbps,
        cache_gbps=inp.cache_gbps,
        registry_client_gbps=inp.registry_client_gbps,
        fixed_s=FIXED_SECONDS,
        load_s=load_seconds(inp.profile_gb),
        crossover_hosts=crossover(inp),
        selected=row(inp),
        rows=[row(replace(inp, hosts=n)) for n in TABLE_HOSTS],
        sweep=[row(replace(inp, hosts=n)) for n in range(1, SWEEP_HOSTS + 1)],
        explanation=L(
            novice=(
                "Every server needs the same large set of files. If they all fetch it "
                "from the internet at the same moment, they share one connection and "
                "each gets a small part of it. The other way is to fetch the files once "
                "into a storage server on the same site, and let every server copy them "
                "from there. With only a few servers the extra stop can cost a little "
                "time. With many it saves a lot."
            ),
            standard=(
                "Started together, the hosts split the site's uplink, so past a certain "
                "fleet size every download slows down. A shared cache pulls the profile "
                "once, then serves it over the local network. The extra pull can cost a "
                "small fleet time."
            ),
            expert=(
                "Direct: min(link, uplink/N). Cached: one fill, then min(link, cache/N)."
            ),
        ),
        caution=L(
            novice=(
                "The storage server is one more thing that can break. A server that keeps "
                "its own copy of the files can still restart without it."
            ),
            standard=(
                "A shared cache is one more thing to fail. If each host keeps its own "
                "copy, a restart still downloads nothing and does not need the shared one."
            ),
            expert="Shared cache is a new dependency; a host-local copy keeps restarts off it.",
        ),
        basis=(
            "Estimates. The link, uplink and cache rates are illustrative, shares are "
            "even, and hosts read from the cache only once its copy is complete."
        ),
    )
