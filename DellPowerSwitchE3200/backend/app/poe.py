"""The E3248PXE's PoE plan: requests, the switch's budget, and the cable mix
the boot trace uses in its ``poe-plan`` scenario (DCI-163).

Pure, like the engine. The physics is ``twinkit.poe``; the derivation and what
was and was not read is ``../../spec_poe.md``.
"""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field, model_validator

from twinkit.models import CamelModel
from twinkit.poe import (
    CABLES,
    HOT,
    PSE_VOLTS,
    BundleSpec,
    PoePlan,
    PortRequest,
    bundle_fixed_point,
    largest_bundle,
    plan,
    port_current,
    port_power,
)

from .leveling import L

#: One PSU of the E3248PXE, internal or in the external shelf.
PSU_W = 1600.0
#: The switch's own draw, the boot trace's figure before PoE comes up
#: (illustrative). Dell's Warnings and Specifications document gives 325.72 W
#: as the maximum without PoE.
SWITCH_W = 250.0
#: The E3248PXE's total PoE budget in that same document: 48 ports x 90 W.
POE_CEILING_W = 4320.0
PORTS = 48
#: IEEE 802.3bt's worst-case loop for 4-pair powering.
WORST_LOOP_OHM = 6.25


class PortGroup(CamelModel):
    count: int = Field(ge=1, le=PORTS)
    requested_class: Literal[4, 6, 8]
    cable_m: float = Field(ge=1, le=100)


class PoeRequest(CamelModel):
    # Unknown fields are refused, so another planner's body (the Wi-Fi one)
    # is never read as an all-defaults PoE request.
    model_config = ConfigDict(**CamelModel.model_config, extra="forbid")

    groups: list[PortGroup] = Field(default_factory=list, max_length=PORTS)
    bundles: int = Field(1, ge=1, le=8)
    ambient_c: float = Field(40, ge=0, le=60)
    rating_c: float = Field(60, ge=40, le=90)
    internal_psus: int = Field(2, ge=1, le=2)
    shelf_psus: int = Field(1, ge=0, le=3)
    reading: Literal["hot", "cold"] = "hot"

    @model_validator(mode="after")
    def _fits_the_faceplate(self) -> "PoeRequest":
        if sum(g.count for g in self.groups) > PORTS:
            raise ValueError(f"the switch has {PORTS} PoE ports")
        return self


class PoeReport(CamelModel):
    request: PoeRequest
    plan: PoePlan
    supply_w: float
    switch_w: float
    #: Ports the budget alone would carry, at the worst-case 100 m loop.
    budget_class8_ports: int
    budget_class6_ports: int
    #: Most cables, all at 100 m and powered, a bundle holds under the rating.
    #: None when the room is already at or above the rating.
    largest_bundle_class8: int | None
    largest_bundle_class6: int | None
    notes: list[str]


class PoePreset(CamelModel):
    id: str
    title: str
    request: PoeRequest


class PoePage(CamelModel):
    report: PoeReport
    presets: list[PoePreset]


class Explain(CamelModel):
    id: str
    title: str
    equation: str
    text: str


EXPLAINS = [
    Explain(
        id="port-current",
        title="One port: a fixed load at the end of a resistor",
        equation="V*I - I^2*R = P_pd",
        text=L(
            standard=(
                "The powered device takes a fixed power from whatever voltage reaches "
                "it. The current that satisfies that is (V - sqrt(V^2 - 4*R*P)) / 2R, "
                "and I^2*R of it stays in the cable."
            ),
            novice=(
                "The device at the far end takes the same power however long the cable "
                "is. The cable has resistance, so some power turns into heat on the way. "
                "The switch has to send the device's power plus that heat."
            ),
            expert="Constant-power load behind R: I = (V - sqrt(V^2 - 4RP)) / 2R.",
        ),
    ),
    Explain(
        id="copper-temperature",
        title="Warm copper resists more",
        equation="R(T) = R_fixed + R20 * (1 + alpha*(T - 20 C))",
        text=L(
            standard=(
                "Only the horizontal cable is warmed: the draft 802.3bt annex builds "
                "the 12.5 ohm pairset limit from 90 m of it at 65 C plus 10 m of patch "
                "cord and four connectors."
            ),
            novice=(
                "Copper wire resists electricity more when it is warm. The standard's "
                "worst-case figure already assumes a warm cable, so a cable cooler "
                "than that loses a little less than the worst case."
            ),
            expert="12.5 ohm is the hot figure (65 C horizontal), per draft Annex 145C.",
        ),
    ),
    Explain(
        id="bundle-rise",
        title="Heat has to get out of the bundle",
        equation="dT = Q'/(4*pi*k_eff) + Q'/(2*pi*r_b*h)",
        text=L(
            standard=(
                "A bundle is treated as a solid cylinder heated evenly. The first term "
                "is conduction out from the core, the second is the surface. k_eff is "
                "fitted to one TSB-184 point and h is assumed, so a band is shown."
            ),
            novice=(
                "Cables tied together warm each other, and the one in the middle gets "
                "warmest. The more powered cables in one bundle, the warmer the middle. "
                "Two of the numbers used here are estimates, so the page shows a range."
            ),
            expert="Uniform-source cylinder; k_eff fitted to TSB-184, h assumed.",
        ),
    ),
    Explain(
        id="poe-budget",
        title="The supply's share",
        equation="sum(P_pse) <= min(4320 W, PSUs * 1600 W - switch W)",
        text=L(
            standard=(
                "What the ports may source is what the supplies deliver less what the "
                "switch uses, capped at the model's 4,320 W. Treating a supply's "
                "nameplate as fully usable is a simplification."
            ),
            novice=(
                "All the sockets share one pool of power. The pool is what the power "
                "supplies give, minus what the switch itself uses, and it can never be "
                "more than 4,320 watts."
            ),
            expert="min(4320, N x 1600 - own); nameplate arithmetic, not Dell's table.",
        ),
    ),
]

NOTES = [
    L(
        standard=(
            "Estimates: the bundle constants, the 250 W the switch keeps for itself, "
            "and nameplate supply arithmetic. The band on each core temperature spans "
            "k_eff 0.10 to 0.25 W/m.K and h 5 to 12 W/m2.K."
        ),
        novice=(
            "Some numbers here are informed guesses: how well a bundle sheds heat, and "
            "how much power the switch uses for itself. That is why each temperature "
            "comes with a range and not only one figure."
        ),
        expert="Estimates: k_eff, h, 250 W own draw, nameplate supplies. Band shown.",
    ),
    L(
        standard=(
            "When something has to give, no port is switched off while another draws "
            "a higher class, and Class 8 ports step down to Class 6 before anything "
            "goes lower. This is a planning rule, not the switch's port priority."
        ),
        novice=(
            "When there is not enough to go round, the planner lowers the hungriest "
            "sockets by one level before it switches any socket off. A real switch "
            "uses the priorities its owner sets, which this page does not model."
        ),
        expert="Max-min by class, then most Class 8. Not the switch's port priority.",
    ),
]

_FULL = [PortGroup(count=48, requested_class=8, cable_m=100)]

PRESETS = [
    PoePreset(id="full-class-8", title="48 access points at 100 m", request=PoeRequest(groups=_FULL)),
    PoePreset(
        id="hot-plenum",
        title="The same run in a 50 C plenum",
        request=PoeRequest(groups=_FULL, ambient_c=50),
    ),
    PoePreset(
        id="one-supply",
        title="One supply, no shelf",
        request=PoeRequest(groups=_FULL, internal_psus=1, shelf_psus=0),
    ),
    PoePreset(
        id="cold-reading",
        title="12.5 ohm read as a 20 C figure",
        request=PoeRequest(groups=_FULL, reading="cold"),
    ),
]


def supply_w(request: PoeRequest) -> float:
    return (request.internal_psus + request.shelf_psus) * PSU_W


def budget_w(request: PoeRequest) -> float:
    return min(POE_CEILING_W, supply_w(request) - SWITCH_W)


def port_requests(request: PoeRequest) -> list[PortRequest]:
    """Ports in faceplate order, dealt round the bundles one at a time."""
    out: list[PortRequest] = []
    for group in request.groups:
        for _ in range(group.count):
            n = len(out)
            out.append(PortRequest(
                port=n + 1, requested_class=group.requested_class, cable_m=group.cable_m,
                bundle=chr(ord("A") + n % request.bundles),
            ))
    return out


def run_plan(request: PoeRequest) -> PoePlan:
    ports = port_requests(request)
    bundles = [
        BundleSpec(
            id=chr(ord("A") + i),
            cables=sum(1 for p in ports if p.bundle == chr(ord("A") + i)),
            ambient_c=request.ambient_c,
        )
        for i in range(request.bundles)
    ]
    return plan(ports, bundles, budget_w(request), request.rating_c, CABLES[request.reading])


def _ports_within(budget: float, pd: float) -> int:
    current = port_current(pd, WORST_LOOP_OHM)
    assert current is not None
    return min(PORTS, int(budget // (PSE_VOLTS * current)))


def report(request: PoeRequest) -> PoeReport:
    budget = budget_w(request)
    cable = CABLES[request.reading]
    largest = [
        largest_bundle(cls, request.ambient_c, request.rating_c, cable)
        if request.ambient_c < request.rating_c else None
        for cls in (8, 6)
    ]
    return PoeReport(
        request=request,
        plan=run_plan(request),
        supply_w=supply_w(request),
        switch_w=SWITCH_W,
        budget_class8_ports=_ports_within(budget, 71.3),
        budget_class6_ports=_ports_within(budget, 51.0),
        largest_bundle_class8=largest[0],
        largest_bundle_class6=largest[1],
        notes=NOTES,
    )


def poe_page() -> PoePage:
    return PoePage(report=report(PoeRequest(groups=_FULL)), presets=PRESETS)


# --- the boot trace's stated cable mix --------------------------------------

#: One bundle of twelve cables in a 40 C ceiling.
MIX_AMBIENT_C = 40.0
#: (class, run in metres): four access points, four cameras, three phones.
MIX: list[tuple[int, float]] = [
    (8, 100), (8, 80), (8, 60), (8, 40),
    (6, 90), (6, 70), (6, 50), (6, 30),
    (4, 80), (4, 60), (4, 40),
]
#: The twelfth run, a small device that takes up whatever is left of the
#: trace's PoE figure.
LAST_RUN_M = 20.0


class MixShare(CamelModel):
    pd_total_w: float
    cable_total_w: float
    bundle_core_c: float
    last_device_w: float


def mix_share(poe_w: float) -> MixShare:
    """Split the trace's PoE watts between devices and cable for the stated
    mix. The first eleven devices draw their class's full power; the twelfth
    draws whatever makes the source side come to exactly ``poe_w``."""
    fixed = [PortRequest(i + 1, c, m, "A") for i, (c, m) in enumerate(MIX)]
    last_w = 10.0
    core = MIX_AMBIENT_C
    for _ in range(60):
        last = PortRequest(len(fixed) + 1, 4, LAST_RUN_M, "A", pd_w=last_w)
        ports = [(r, r.requested_class) for r in [*fixed, last]]
        solved = bundle_fixed_point(ports, MIX_AMBIENT_C, len(ports), HOT)
        assert solved is not None
        core = solved
        powers = [port_power(r, c, core, HOT) for r, c in ports]
        rest = poe_w - sum(p.pse_w for p in powers[:-1])
        current = rest / PSE_VOLTS
        next_w = rest - current * current * HOT.port_ohm(LAST_RUN_M, core, 1)
        done = abs(next_w - last_w) < 1e-10
        last_w = next_w
        if done:
            break
    assert 0 < last_w <= 25.5, f"the mix does not fit {poe_w} W"
    last = PortRequest(len(fixed) + 1, 4, LAST_RUN_M, "A", pd_w=last_w)
    powers = [port_power(r, r.requested_class, core, HOT) for r in [*fixed, last]]
    pd = sum(p.pd_w for p in powers)
    return MixShare(
        pd_total_w=pd,
        cable_total_w=poe_w - pd,
        bundle_core_c=core,
        last_device_w=last_w,
    )
