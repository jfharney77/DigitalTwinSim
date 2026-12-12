"""Repartition or wait (duet_claw_improvements/DCI-134).

One tenant asks for more than its GPU instance can deliver and work queues.
MIG can give it a larger instance, but only by destroying instances and
creating new ones, and an instance has to be idle before it is destroyed.
This module answers the administrator's question with arithmetic: which
layouts would deliver more, what stopping the tenants they touch costs, and
how long the higher demand has to last before the change pays for itself.

Pure functions over the anatomy's tables and ``planner.fits`` (AST-checked in
``tests/test_repartition.py``, the same rule as ``engine.py``). Nothing here
is in the trace: ``engine.py`` does not import this module.

The model, stated in full because every figure follows from it:

- A layout is ``{tenant: (profile, start)}``. An option is an assignment of
  the same tenants to a new layout that ``planner.fits`` accepts. A tenant
  left out is evicted and is always named.
- Demand is a rate, in the engine's units per unit time, held constant for
  as long as the option is in service. An instance delivers
  ``min(demand, SM slices x UNITS_PER_SLICE)``, the engine's own rule.
- A tenant is drained when its own ``(profile, start)`` changes, or when it
  is evicted. For one drain time ``T_d`` a drained tenant delivers nothing.
  Under ``scope="gpu"`` every tenant is drained, which is what the GPU
  Operator's MIG Manager does to a node (it stops every GPU workload before
  it applies a configuration).
- ``gain`` is delivered work per unit time after the change minus before.
  ``drain_loss`` is the work per unit time the drained tenants were
  delivering. One way, the change pays once ``gain x H > drain_loss x T_d``:
  break-even ``H = drain_loss / gain`` drain times. ``H`` is the time the new
  layout is in service at the higher demand; it does not include the drain.
- The return trip puts the old layout back when the higher demand ends. It
  drains the same tenants again, at what they deliver in the new layout
  under ``demand_after``. Round-trip break-even is
  ``(drain_loss + return_loss) / gain`` drain times.
- By default no tenant that keeps an instance is given a smaller one (fewer
  SM slices or less memory than it holds). The twin knows what a tenant asks
  for, not what it could give up. ``shrink=True`` lifts the rule.

Not modelled: the driver's own placement choice, migrating a tenant to
another GPU (the twin has one), the work a drained tenant loses since its
last checkpoint, and a backlog that is a fixed amount of work and so ends
sooner on a larger instance. ``anatomy.PLACEMENTS`` is NVIDIA's A100 listing
(see ``planner.py``); every option inherits that caveat.
"""

from __future__ import annotations

from fractions import Fraction

from .anatomy import PLACEMENTS, PROFILES
from .engine import UNITS_PER_SLICE
from .planner import Placement, fits

Layout = dict[int, Placement]  # tenant -> (profile, start memory slice)

#: Which tenants stop while the layout changes.
AFFECTED = "affected"  # only the tenants whose own instance changes
GPU = "gpu"            # every tenant on the GPU
SCOPES = (AFFECTED, GPU)

#: Estimate, in minutes: the time a drained tenant delivers nothing. It
#: covers stopping the workload at a safe point, destroying and creating the
#: instances, and restarting the workload until it is back at full rate.
#: NVIDIA publishes no figure (the MIG guide's pages on creating and
#: destroying instances give no timing), and most of it is the workload's
#: own checkpoint and warm-up, not the driver. Ten minutes is this twin's
#: estimate for a job that checkpoints and reloads a model; it is an input
#: on the panel, not a measurement.
DRAIN_MINUTES = 10

WAIT = "wait"
REPARTITION = "repartition"


def size(profile: str) -> int:
    """An instance's size in the engine's units of work per unit time."""
    return PROFILES[profile]["sm"] * UNITS_PER_SLICE


def affected(old: Layout, new: Layout) -> list[int]:
    """The tenants that must be idle for ``old`` to become ``new``: every
    tenant holding an instance in ``old`` whose own ``(profile, start)`` is
    not the same in ``new``. A tenant keeps its instance only when both are
    equal; a tenant missing from ``new`` is evicted, and is affected."""
    return sorted(t for t, placed in old.items() if new.get(t) != placed)


def delivered(layout: Layout, demand: dict[int, int]) -> int:
    """Work per unit time ``layout`` delivers: the engine's rule, summed.
    A tenant with no instance delivers nothing."""
    return sum(min(demand.get(t, 0), size(p)) for t, (p, _) in layout.items())


def _drained(old: Layout, new: Layout, scope: str) -> list[int]:
    return sorted(old) if scope == GPU else affected(old, new)


def _choices(placed: Placement | None, shrink: bool) -> list[Placement]:
    """Every (profile, start) a tenant may be given."""
    out = []
    for profile, p in PROFILES.items():
        if placed is not None and not shrink:
            held = PROFILES[placed[0]]
            if p["sm"] < held["sm"] or p["mem"] < held["mem"]:
                continue
        out += [(profile, start) for start in PLACEMENTS[profile]]
    return out


def assignments(layout: Layout, max_evict: int = 1, shrink: bool = False) -> list[Layout]:
    """Every layout ``planner.fits`` accepts that gives each tenant of
    ``layout`` one instance or none, with at most ``max_evict`` left without
    one. Depth-first; a partial layout that does not fit is not extended
    (every rule in ``planner.check`` only gets harder as instances are
    added)."""
    tenants = sorted(layout)
    found: list[Layout] = []

    def place(depth: int, chosen: Layout, evicted: int) -> None:
        if depth == len(tenants):
            found.append(dict(chosen))
            return
        tenant = tenants[depth]
        for placement in _choices(layout[tenant], shrink):
            if fits([*chosen.values(), placement]):
                chosen[tenant] = placement
                place(depth + 1, chosen, evicted)
                del chosen[tenant]
        if evicted < max_evict:
            place(depth + 1, chosen, evicted + 1)

    place(0, {}, 0)
    return found


def option(
    layout: Layout,
    new: Layout,
    demand: dict[int, int],
    demand_after: dict[int, int] | None = None,
    scope: str = AFFECTED,
) -> dict:
    """The ledger of one change of layout. ``break_even`` and ``round_trip``
    are in drain times, exact; ``None`` when the change gains nothing."""
    after = demand if demand_after is None else demand_after
    drained = _drained(layout, new, scope)
    gain = delivered(new, demand) - delivered(layout, demand)
    drain_loss = sum(min(demand.get(t, 0), size(layout[t][0])) for t in drained)
    return_loss = sum(
        min(after.get(t, 0), size(new[t][0])) for t in drained if t in new
    )
    return {
        "layout": dict(sorted(new.items())),
        "geometry": tuple(sorted(p for p, _ in new.values())),
        "evicted": sorted(t for t in layout if t not in new),
        "kept": sorted(t for t in layout if new.get(t) == layout[t]),
        "drained": drained,
        "shrunk": sorted(
            t for t in layout
            if t in new and (
                PROFILES[new[t][0]]["sm"] < PROFILES[layout[t][0]]["sm"]
                or PROFILES[new[t][0]]["mem"] < PROFILES[layout[t][0]]["mem"]
            )
        ),
        "delivered": delivered(new, demand),
        "gain": gain,
        "drain_loss": drain_loss,
        "return_loss": return_loss,
        "break_even": Fraction(drain_loss, gain) if gain > 0 else None,
        "round_trip": Fraction(drain_loss + return_loss, gain) if gain > 0 else None,
    }


def options(
    layout: Layout,
    demand: dict[int, int],
    max_evict: int = 1,
    demand_after: dict[int, int] | None = None,
    scope: str = AFFECTED,
    shrink: bool = False,
) -> list[dict]:
    """Every change of layout that delivers more than ``layout`` does, the
    quickest to pay for itself first (round trip, then one way, then fewest
    tenants drained, then most memory left with the tenants). An empty list
    means waiting is the only choice."""
    out = [
        option(layout, new, demand, demand_after, scope)
        for new in assignments(layout, max_evict, shrink)
    ]
    out = [o for o in out if o["gain"] > 0]
    out.sort(
        key=lambda o: (
            o["round_trip"],
            o["break_even"],
            len(o["drained"]),
            -sum(PROFILES[p]["mem"] for p, _ in o["layout"].values()),
            o["evicted"],
            sorted(o["layout"].items()),
        )
    )
    return out


def shortlist(found: list[dict]) -> list[dict]:
    """The best option of each geometry (the profiles a layout is made of),
    in the order given. The other options of a geometry are the same
    instances handed to tenants in a way that costs more."""
    seen: set[tuple[str, ...]] = set()
    out = []
    for o in found:
        if o["geometry"] not in seen:
            seen.add(o["geometry"])
            out.append(o)
    return out


def advice(
    layout: Layout,
    demand: dict[int, int],
    t_drain_min: float,
    horizon_min: float,
    max_evict: int = 1,
    demand_after: dict[int, int] | None = None,
    scope: str = AFFECTED,
    shrink: bool = False,
) -> dict:
    """Repartition to the best option, or wait. The change is advised only
    when ``horizon_min``, the time the new layout would serve the higher
    demand, is longer than the best option's round-trip break-even at a
    drain time of ``t_drain_min``. ``needed_min`` and ``one_way_min`` are
    those break-evens in minutes; both are ``None`` when no layout gains."""
    found = options(layout, demand, max_evict, demand_after, scope, shrink)
    if not found:
        return {"verdict": WAIT, "option": None, "needed_min": None, "one_way_min": None}
    best = found[0]
    needed = best["round_trip"] * Fraction(t_drain_min)
    return {
        "verdict": REPARTITION if Fraction(horizon_min) > needed else WAIT,
        "option": best,
        "needed_min": needed,
        "one_way_min": best["break_even"] * Fraction(t_drain_min),
    }
