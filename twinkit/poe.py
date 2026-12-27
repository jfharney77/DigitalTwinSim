"""Power over Ethernet in the cable: per-port current, bundle heating, and a
port planner (DCI-163). Pure: no IO, no clock, no randomness.

Three pieces of physics, derived in ``DellPowerSwitchE3200/spec_poe.md``:

* A powered device draws constant power P at the far end of a resistance R
  fed from V, so ``V*I - I*I*R = P`` and ``I = (V - sqrt(V^2 - 4RP)) / 2R``.
* Copper's resistance rises with temperature.
* A cable bundle is a solid cylinder with uniform heat generation:
  ``dT_core = Q'/(4*pi*k_eff) + Q'/(2*pi*r_b*h)``.

Which temperature the 12.5 ohm channel limit refers to: the draft Annex 145C
of IEEE P802.3bt (November 2017) builds it from 90 m of 24 AWG horizontal
cable *at 65 C* plus 10 m of patch cord and four connectors. That is the
``HOT`` cable model. ``COLD`` reads 12.5 ohm as a 20 C figure and is kept as
the failure case.

The bundle constants are estimates. ``h`` is assumed and ``k_eff`` is fitted
to one published TSB-184 point (100 Category 5e cables rise 15 K at 735 mA
per pair), so the planner reports a band as well as a value.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Literal

from .models import CamelModel

PSE_VOLTS = 52.0
CONVERGE_K = 1e-6
MAX_ITERATIONS = 100
#: Slack on the per-class source allocation: the standard's own identity gives
#: 90.04 W for the 90 W class at exactly 6.25 ohm.
ALLOCATION_SLACK_W = 0.05


@dataclass(frozen=True)
class PoeClass:
    pd_w: float        # power guaranteed at the device
    allocation_w: float  # power the switch sets aside at the port
    pairsets: int      # 1 = 2-pair powering, 2 = 4-pair


CLASSES: dict[int, PoeClass] = {
    4: PoeClass(25.5, 30.0, 1),
    6: PoeClass(51.0, 60.0, 2),
    8: PoeClass(71.3, 90.0, 2),
}
#: The class a port drops to when the planner demotes it (0 = not powered).
STEP_DOWN = {8: 6, 6: 4, 4: 0}
STEP_UP = {0: 4, 4: 6, 6: 8}


@dataclass(frozen=True)
class CableModel:
    """DC resistance of one pairset loop, over a channel of up to 100 m.

    ``r20_ohm_per_m`` is the horizontal cable, which warms; ``horizontal_m``
    of it sits in each 100 m; ``fixed_ohm`` (patch cords and connectors) does
    not warm. Shorter channels scale linearly, as Annex 145C says they may.
    """

    name: str
    r20_ohm_per_m: float
    horizontal_m: float
    fixed_ohm: float
    alpha_per_k: float

    def per_metre(self, temp_c: float) -> float:
        return self.r20_ohm_per_m * (1 + self.alpha_per_k * (temp_c - 20.0))

    def pairset_ohm(self, length_m: float, temp_c: float) -> float:
        full = self.fixed_ohm + self.horizontal_m * self.per_metre(temp_c)
        return full * length_m / 100.0

    def port_ohm(self, length_m: float, temp_c: float, pairsets: int) -> float:
        return self.pairset_ohm(length_m, temp_c) / pairsets


HOT = CableModel("hot", r20_ohm_per_m=0.0938, horizontal_m=90.0, fixed_ohm=2.6, alpha_per_k=0.004)
COLD = CableModel("cold", r20_ohm_per_m=0.125, horizontal_m=100.0, fixed_ohm=0.0, alpha_per_k=0.00393)
#: The parameter set behind the tables in the DCI-163 spec: the whole 6.25 ohm
#: taken as a 60 C figure. Kept so those tables stay reproducible.
SPEC_TABLES = CableModel(
    "spec-tables", r20_ohm_per_m=2 * 5.401 / 100.0, horizontal_m=100.0, fixed_ohm=0.0, alpha_per_k=0.00393
)

CABLES: dict[str, CableModel] = {"hot": HOT, "cold": COLD}


@dataclass(frozen=True)
class ThermalModel:
    diameter_m: float
    packing: float
    k_eff: float   # W/m.K, across the bundle
    h: float       # W/m2.K, at the bundle surface

    def radius_m(self, cables: int) -> float:
        return self.diameter_m / 2 * math.sqrt(cables / self.packing)

    def theta(self, cables: int) -> float:
        """Core rise per watt per metre of bundle, K.m/W."""
        return 1 / (4 * math.pi * self.k_eff) + 1 / (2 * math.pi * self.radius_m(cables) * self.h)


#: TSB-184 table point: 100 Category 5e cables, 735 mA per pair (1.47 A per
#: cable), 0.0938 ohm/m conductors, 15 K rise.
TSB_POINT_CABLES = 100
TSB_POINT_RISE_K = 15.0
TSB_POINT_Q = TSB_POINT_CABLES * (1.47**2) * 0.0938 / 2


def fitted_k_eff(diameter_m: float, packing: float, h: float) -> float:
    """The k_eff that makes the cylinder model hit the TSB-184 point."""
    radius = diameter_m / 2 * math.sqrt(TSB_POINT_CABLES / packing)
    conduction = TSB_POINT_RISE_K / TSB_POINT_Q - 1 / (2 * math.pi * radius * h)
    return 1 / (4 * math.pi * conduction)


DEFAULT_THERMAL = ThermalModel(0.0052, 0.9, round(fitted_k_eff(0.0052, 0.9, 8.0), 4), 8.0)
#: The band the estimates span (k_eff 0.10 to 0.25, h 5 to 12).
BAND_LOW = (0.25, 12.0)
BAND_HIGH = (0.10, 5.0)


def port_current(p_pd: float, r_ohm: float, volts: float = PSE_VOLTS) -> float | None:
    """Current into a constant-power load behind ``r_ohm``; None when the
    cable cannot deliver ``p_pd`` at all (beyond maximum power transfer)."""
    if r_ohm <= 0:
        return p_pd / volts
    disc = volts * volts - 4 * r_ohm * p_pd
    if disc < 0:
        return None
    return (volts - math.sqrt(disc)) / (2 * r_ohm)


@dataclass(frozen=True)
class PortRequest:
    port: int
    requested_class: int
    cable_m: float
    bundle: str
    #: What the device draws, when it is less than its class allows.
    pd_w: float | None = None


@dataclass(frozen=True)
class BundleSpec:
    id: str
    cables: int
    ambient_c: float


@dataclass(frozen=True)
class PortPower:
    current_a: float
    pse_w: float
    pd_w: float
    cable_loss_w: float
    heat_w_per_m: float


ZERO = PortPower(0.0, 0.0, 0.0, 0.0, 0.0)


def port_power(req: PortRequest, cls: int, temp_c: float, cable: CableModel) -> PortPower | None:
    if cls == 0:
        return ZERO
    spec = CLASSES[cls]
    p = spec.pd_w if req.pd_w is None else min(req.pd_w, spec.pd_w)
    r = cable.port_ohm(req.cable_m, temp_c, spec.pairsets)
    i = port_current(p, r)
    if i is None:
        return None
    heat = i * i * cable.per_metre(temp_c) / spec.pairsets
    return PortPower(i, PSE_VOLTS * i, p, i * i * r, heat)


def bundle_fixed_point(
    ports: list[tuple[PortRequest, int]],
    ambient_c: float,
    cables: int,
    cable: CableModel = HOT,
    thermal: ThermalModel = DEFAULT_THERMAL,
) -> float | None:
    """Core temperature of a bundle carrying ``ports`` (request, granted
    class) pairs. None when some port cannot be fed at the temperature the
    bundle reaches. Raises if the iteration does not converge."""
    temp = ambient_c
    theta = thermal.theta(max(cables, 1))
    for _ in range(MAX_ITERATIONS):
        q = 0.0
        for req, cls in ports:
            p = port_power(req, cls, temp, cable)
            if p is None:
                return None
            q += p.heat_w_per_m
        new = ambient_c + q * theta
        if abs(new - temp) < CONVERGE_K:
            return new
        temp = new
    raise AssertionError(f"bundle temperature did not converge in {MAX_ITERATIONS} iterations")


class PortPlan(CamelModel):
    port: int
    requested_class: int
    granted_class: int  # 0 = not powered
    cable_m: float
    bundle: str
    current_a: float
    pse_w: float
    pd_w: float
    cable_loss_w: float
    limited_by: Literal["", "budget", "bundle", "current"]


class BundleState(CamelModel):
    id: str
    cables: int
    ambient_c: float
    core_c: float
    core_c_low: float
    core_c_high: float | None  # None: the pessimistic estimate has no solution
    rating_c: float


class PoePlan(CamelModel):
    reading: str
    budget_w: float
    pse_total_w: float
    pd_total_w: float
    cable_total_w: float
    ports: list[PortPlan]
    bundles: list[BundleState]


class _Planner:
    def __init__(self, requests, bundles, budget_w, rating_c, cable, thermal):
        self.requests = sorted(requests, key=lambda r: r.port)
        self.bundles = {b.id: b for b in bundles}
        self.members = {b.id: [r for r in self.requests if r.bundle == b.id] for b in bundles}
        missing = {r.bundle for r in self.requests} - set(self.bundles)
        if missing:
            raise ValueError(f"ports name unknown bundles: {sorted(missing)}")
        for b in bundles:
            if b.cables < len(self.members[b.id]):
                raise ValueError(f"bundle {b.id} holds fewer cables than the ports in it")
        self.budget_w = budget_w
        self.rating_c = rating_c
        self.cable = cable
        self.thermal = thermal
        self.granted = {r.port: r.requested_class for r in self.requests}
        self.limited = {r.port: "" for r in self.requests}
        self._temps: dict[str, float | None] = {}

    def temp(self, bid: str) -> float | None:
        if bid not in self._temps:
            b = self.bundles[bid]
            self._temps[bid] = bundle_fixed_point(
                [(r, self.granted[r.port]) for r in self.members[bid]],
                b.ambient_c, b.cables, self.cable, self.thermal,
            )
        return self._temps[bid]

    def set_class(self, req: PortRequest, cls: int) -> None:
        self.granted[req.port] = cls
        self._temps.pop(req.bundle, None)

    def power(self, req: PortRequest, cls: int | None = None) -> PortPower:
        """One port at its bundle's present temperature."""
        t = self.temp(req.bundle)
        if t is None:
            t = self.bundles[req.bundle].ambient_c
        p = port_power(req, self.granted[req.port] if cls is None else cls, t, self.cable)
        return p if p is not None else ZERO

    def over_allocation(self, req: PortRequest) -> bool:
        cls = self.granted[req.port]
        if cls == 0:
            return False
        t = self.temp(req.bundle)
        p = port_power(req, cls, self.bundles[req.bundle].ambient_c if t is None else t, self.cable)
        return p is None or p.pse_w > CLASSES[cls].allocation_w + ALLOCATION_SLACK_W

    def total_pse(self) -> float:
        return sum(self.power(r).pse_w for r in self.requests)

    def too_hot(self, bid: str) -> bool:
        t = self.temp(bid)
        return t is None or t > self.rating_c

    def demote(self, req: PortRequest, why: str) -> None:
        self.limited[req.port] = why
        self.set_class(req, STEP_DOWN[self.granted[req.port]])

    def pick(self, candidates: list[PortRequest], saved) -> PortRequest:
        """Among the ports at the highest granted class (so none is switched
        off while another still draws more), the one whose step down saves
        most of ``saved`` per device watt lost; ties go to the lowest port
        number."""
        top = max(self.granted[r.port] for r in candidates)
        candidates = [r for r in candidates if self.granted[r.port] == top]
        def score(r):
            now, then = self.power(r), self.power(r, STEP_DOWN[self.granted[r.port]])
            lost = now.pd_w - then.pd_w
            gain = saved(now) - saved(then)
            return gain / lost if lost > 0 else math.inf
        best = None
        for r in candidates:
            s = score(r)
            if best is None or s > best[0] + 1e-12:
                best = (s, r)
        assert best is not None
        return best[1]

    def run(self) -> None:
        # Each demotion lowers one port by one step, so this terminates.
        # Heat is settled before current: a bundle above its rating makes
        # every port in it look over its allocation.
        while True:
            hot = next((b for b in self.bundles if self.too_hot(b)), None)
            if hot is not None:
                powered = [r for r in self.members[hot] if self.granted[r.port]]
                if powered:
                    self.demote(self.pick(powered, lambda p: p.heat_w_per_m), "bundle")
                    continue
            over = [r for r in self.requests if self.over_allocation(r)]
            if over:
                # The highest class first; no port is switched off while
                # another over its allocation can still step down.
                self.demote(max(over, key=lambda r: (self.granted[r.port], -r.port)), "current")
                continue
            if self.total_pse() > self.budget_w + 1e-9:
                powered = [r for r in self.requests if self.granted[r.port]]
                self.demote(self.pick(powered, lambda p: p.pse_w), "budget")
                continue
            break
        self.repromote()

    def repromote(self) -> None:
        """A greedy demotion can overshoot; give back every step that still
        fits, the lowest class first, then the most device watts."""
        while True:
            options = []
            for r in self.requests:
                now = self.granted[r.port]
                if now >= r.requested_class:
                    continue
                up = STEP_UP[now]
                if self.fits(r, up):
                    gain = self.power(r, up).pd_w - self.power(r).pd_w
                    options.append((now, -gain, r.port, r, up))
            if not options:
                return
            *_, r, up = min(options, key=lambda o: o[:3])
            self.set_class(r, up)
            if up == r.requested_class:
                self.limited[r.port] = ""

    def fits(self, req: PortRequest, cls: int) -> bool:
        before = self.granted[req.port]
        self.set_class(req, cls)
        ok = (
            not self.too_hot(req.bundle)
            and not any(self.over_allocation(r) for r in self.members[req.bundle])
            and self.total_pse() <= self.budget_w + 1e-9
        )
        self.set_class(req, before)
        return ok


def plan(
    requests: list[PortRequest],
    bundles: list[BundleSpec],
    budget_w: float,
    rating_c: float = 60.0,
    cable: CableModel = HOT,
    thermal: ThermalModel = DEFAULT_THERMAL,
) -> PoePlan:
    """Grant each port a class that the cable, the bundle rating and the
    switch's budget all allow. Greedy, then give-back; not an exact solver."""
    pl = _Planner(requests, bundles, budget_w, rating_c, cable, thermal)
    pl.run()

    ports = []
    for r in pl.requests:
        p = pl.power(r)
        ports.append(PortPlan(
            port=r.port, requested_class=r.requested_class, granted_class=pl.granted[r.port],
            cable_m=r.cable_m, bundle=r.bundle, current_a=p.current_a, pse_w=p.pse_w,
            pd_w=p.pd_w, cable_loss_w=p.cable_loss_w, limited_by=pl.limited[r.port],
        ))

    states = []
    for b in bundles:
        members = [(r, pl.granted[r.port]) for r in pl.members[b.id]]

        def at(k_h, members=members, b=b):
            return bundle_fixed_point(
                members, b.ambient_c, b.cables, cable, replace(thermal, k_eff=k_h[0], h=k_h[1])
            )

        core = pl.temp(b.id)
        states.append(BundleState(
            id=b.id, cables=b.cables, ambient_c=b.ambient_c,
            core_c=b.ambient_c if core is None else core,
            core_c_low=at(BAND_LOW), core_c_high=at(BAND_HIGH), rating_c=rating_c,
        ))

    pse = sum(p.pse_w for p in ports)
    pd = sum(p.pd_w for p in ports)
    return PoePlan(
        reading=cable.name, budget_w=budget_w, pse_total_w=pse, pd_total_w=pd,
        cable_total_w=pse - pd, ports=ports, bundles=states,
    )


def largest_bundle(
    cls: int,
    ambient_c: float,
    limit_c: float,
    cable: CableModel = HOT,
    thermal: ThermalModel = DEFAULT_THERMAL,
    cable_m: float = 100.0,
    ceiling: int = 2000,
) -> int:
    """The most cables, all powered at ``cls``, whose core stays at or under
    ``limit_c``."""
    req = PortRequest(1, cls, cable_m, "b")

    def core(n: int) -> float | None:
        temp = ambient_c
        theta = thermal.theta(n)
        for _ in range(MAX_ITERATIONS):
            p = port_power(req, cls, temp, cable)
            if p is None:
                return None
            new = ambient_c + n * p.heat_w_per_m * theta
            if abs(new - temp) < CONVERGE_K:
                return new
            if new > limit_c + 100:
                return None
            temp = new
        return None

    lo, hi = 0, ceiling
    while lo < hi:
        mid = (lo + hi + 1) // 2
        t = core(mid)
        if t is not None and t <= limit_c:
            lo = mid
        else:
            hi = mid - 1
    return lo
