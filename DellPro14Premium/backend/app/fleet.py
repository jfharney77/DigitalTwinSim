"""The same broken update on a whole fleet (DCI-194). Pure, like the engine.

Two pieces the twin already has, scaled up: ``engine.reachable()`` decides
which laptops can be reached out-of-band, and the trace's own step durations
say what one rescue costs a technician. The reachable share is computed by
enumerating ``reachable()`` over every combination of the four fleet facts,
so this module holds no second copy of the rule.

The product form assumes the four shares are independent. Every share is the
reader's own fleet's number; the defaults are illustrative.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

from .engine import reachable, simulate
from .leveling import L
from .models import FleetRequest, FleetResponse, FleetRow

#: The stretch a script could take off the technician's hands.
REPAIR_PHASE = "repair"


@dataclass(frozen=True)
class FleetShares:
    provisioned: float  # AMT set up on a vPro build
    wifi: float         # at a Wi-Fi network, not cellular only
    on: float           # left powered on
    ac: float           # on the charger, among those switched off


def reachable_share(shares: FleetShares) -> float:
    """The share of boot-looped laptops reachable out-of-band."""
    total = 0.0
    for prov, wifi, on, ac in itertools.product((True, False), repeat=4):
        _, oob = reachable(
            provisioned=prov,
            host_on=on,
            os_running=False,
            on_ac=ac,
            network="wifi" if wifi else "cellular",
        )
        if not oob:
            continue
        p = 1.0
        for flag, share in ((prov, shares.provisioned), (wifi, shares.wifi),
                            (on, shares.on), (ac, shares.ac)):
            p *= share if flag else 1.0 - share
        total += p
    return total


def _technician_steps():
    """Every stretch from the first out-of-band one to the hand-back. The last
    of these runs in-band (Windows is back), and still takes the technician."""
    trace = simulate()
    first = next(i for i, s in enumerate(trace) if s.channel == "out-of-band")
    return trace[first:]


def rescue_minutes(repair_minutes: float | None = None) -> float:
    """Technician minutes for one rescue, read from the trace. With
    ``repair_minutes`` the repair stretch costs the technician that instead."""
    return sum(
        repair_minutes
        if repair_minutes is not None and s.phase == REPAIR_PHASE
        else s.duration_minutes
        for s in _technician_steps()
    )


def out_of_band_minutes() -> float:
    return sum(s.duration_minutes for s in _technician_steps() if s.channel == "out-of-band")


@dataclass(frozen=True)
class FleetPlan:
    share: float
    reachable: int
    rescued: int
    shipped: int
    rounds: int
    wall_minutes: float
    reachable_no_key: int = 0


def per_technician_by(deadline_h: float, repair_minutes: float | None = None) -> int:
    return int((deadline_h * 60 + 1e-9) // rescue_minutes(repair_minutes))


def plan(
    n: int,
    shares: FleetShares,
    technicians: int,
    deadline_h: float | None = None,
    repair_minutes: float | None = None,
    key_escrowed: float = 1.0,
) -> FleetPlan:
    """Rescue what can be reached and unlocked with ``technicians`` working
    identical jobs. A laptop that cannot be reached, whose drive nobody holds
    the key to, or that is not reached by the deadline, is shipped or
    visited. ``key_escrowed`` is taken as independent of reachability."""
    share = reachable_share(shares)
    # Half a laptop rounds up; the epsilon keeps 1453.4999999 at 1454.
    reach = min(n, math.floor(n * share + 0.5 + 1e-9))
    openable = math.floor(reach * key_escrowed + 0.5 + 1e-9)
    rescued = openable
    if deadline_h is not None:
        rescued = min(openable, technicians * per_technician_by(deadline_h, repair_minutes))
    rounds = math.ceil(rescued / technicians)
    return FleetPlan(
        share=share,
        reachable=reach,
        rescued=rescued,
        shipped=n - rescued,
        rounds=rounds,
        wall_minutes=rounds * rescue_minutes(repair_minutes),
        reachable_no_key=reach - openable,
    )


TODAY_LABEL = "As today"
SCRIPT_LABEL = "“Plug it in before you call”"

INTRO_TITLE = L(
    novice="The same bad update, on every laptop at once",
    standard="When a bad update hits the whole fleet",
    expert="Fleet rescue plan",
)

INTRO = L(
    novice=(
        "The repair page follows one laptop. A bad update rarely breaks only "
        "one. This page asks three questions about all of them: how many can "
        "IT fix from a distance, how long will that take, and how many have "
        "to be posted back. Move the sliders to match a company you know. "
        "The starting numbers are made up to give the sliders somewhere to "
        "start."
    ),
    standard=(
        "The repair trace, scaled to a fleet. A boot-looped laptop is "
        "reachable out-of-band only if AMT was provisioned, it is on Wi-Fi "
        "rather than cellular, and it is either still on or on its charger; "
        "the share is computed from the engine's own reachability table. The "
        "time per rescue is the trace's own technician minutes. Every share "
        "below is your fleet's number, shown with an illustrative default."
    ),
    expert=(
        "r from reachable() over 16 cases, S from the trace, ceil(n/c) "
        "rounds. Shares: your fleet's numbers, illustrative defaults."
    ),
)

CAVEATS = [
    L(
        novice=(
            "The page treats the four facts as unrelated to each other. In a "
            "real company they are not: one office may be on mobile backup, "
            "or one region may never have been set up."
        ),
        standard=(
            "The product form assumes the shares are independent. Real ones "
            "are correlated: a site on cellular backup, a region where AMT "
            "was never provisioned."
        ),
        expert="Independence assumed; real shares correlate.",
    ),
    L(
        novice=(
            "Every rescue is given the same time. Real repairs vary, some of "
            "them a lot."
        ),
        standard=(
            "One time per rescue stands for a mean; real repair times vary. "
            "Step durations are the twin's illustrative figures."
        ),
        expert="Single S as a mean; durations illustrative.",
    ),
    L(
        novice=(
            "Ticking the box for a scripted repair is a what-if. The "
            "documentation read for this twin shows a technician can start "
            "the repair system without watching the screen. It does not show "
            "the repair then happens by itself."
        ),
        standard=(
            "The scripted repair is an illustration. Intel's Device Management "
            "Toolkit documentation (read 2026-12-11) makes the KVM view "
            "optional for a remote boot into WinRE; it does not say the "
            "repair inside WinRE runs unattended."
        ),
        expert="Unattended repair unverified; DMT documents KVM as optional only.",
    ),
    L(
        novice=(
            "A scrambled disk needs its unlock number. The starting setting "
            "says IT has every number. A laptop without one is posted back "
            "even though IT can reach it. Typing the number also takes a few "
            "minutes, which the times here leave out."
        ),
        standard=(
            "An encrypted laptop is repaired in place only if IT holds its "
            "BitLocker recovery key. The escrow share is your fleet's number "
            "(1.0 by default, illustrative) and is assumed independent of "
            "reachability. The time per rescue leaves out the few minutes the "
            "key takes to type."
        ),
        expert="Escrow independent of reach; unlock time not added.",
    ),
]


def _takeaway(req: FleetRequest, today: FleetPlan, script: FleetPlan) -> str:
    """Numbers only, computed per request, so it reads the same at every level."""
    keyless = ""
    if today.reachable_no_key or script.reachable_no_key:
        keyless = (
            f" With the key held for {req.key_escrowed * 100:g}%, "
            f"{today.reachable_no_key:,} laptops IT can reach still ship for "
            f"lack of it ({script.reachable_no_key:,} with the script)."
        )
    return _script_takeaway(req, today, script) + keyless


def _script_takeaway(req: FleetRequest, today: FleetPlan, script: FleetPlan) -> str:
    boxes = today.shipped - script.shipped
    hours = (script.wall_minutes - today.wall_minutes) / 60
    if boxes == 0 and hours == 0:
        openable = script.reachable - script.reachable_no_key
        if req.deadline_h is not None and openable > script.rescued:
            return (
                f"By the deadline {req.technicians:,} technicians finish "
                f"{script.rescued:,} rescues under either script, so the script "
                "changes nothing until there is more time or less work per laptop."
            )
        return "With these numbers the two scripts give the same result."
    return (
        f"The script sends {abs(boxes):,} "
        f"{'fewer' if boxes >= 0 else 'more'} laptops away in boxes "
        f"({today.shipped:,} to {script.shipped:,}) and "
        f"{'adds' if hours >= 0 else 'saves'} {abs(hours):.1f} hours of "
        "rescue time for the same team."
    )


def build_fleet(req: FleetRequest) -> FleetResponse:
    plans = {}
    rows = []
    script_ac = max(req.ac, req.script_ac)
    for row_id, label, ac in (("today", TODAY_LABEL, req.ac),
                              ("script", SCRIPT_LABEL, script_ac)):
        p = plan(
            req.n,
            FleetShares(req.provisioned, req.wifi, req.on, ac),
            req.technicians,
            req.deadline_h,
            req.repair_minutes,
            req.key_escrowed,
        )
        plans[row_id] = p
        rows.append(
            FleetRow(
                id=row_id,
                label=label,
                ac=ac,
                reachable_share=round(p.share, 6),
                reachable=p.reachable,
                reachable_no_key=p.reachable_no_key,
                rescued=p.rescued,
                shipped=p.shipped,
                rounds=p.rounds,
                wall_minutes=p.wall_minutes,
            )
        )
    return FleetResponse(
        request=req,
        rows=rows,
        rescue_minutes=rescue_minutes(req.repair_minutes),
        out_of_band_minutes=out_of_band_minutes(),
        per_technician=(
            None if req.deadline_h is None
            else per_technician_by(req.deadline_h, req.repair_minutes)
        ),
        intro_title=INTRO_TITLE,
        intro=INTRO,
        takeaway=_takeaway(req, plans["today"], plans["script"]),
        caveats=CAVEATS,
    )
