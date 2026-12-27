"""The fan wall as a flow network, for the engine's opt-in airflow model
(DCI-298; ``airflow_model="network"``).

The network and its solver are ``twinkit.fannetwork``. This module holds what
is PhysicsXR's: which fans feed which duct on each platform, the normalised
constants, and the bridge from the network's units to the engine's CFM.

**Every constant here is an estimate.** No fan curve of a Dell XR fan was
read and nothing Dell publishes says whether those fans carry back-flow
flaps. The one maker's page that was read (a 40 x 28 mm, 18.3 W, 25,000 rpm
server fan: 29.3 CFM at free delivery, 1,100 Pa at shut-off) gives two end
points of a curve, not its shape.

How the two models are tied together, so that switching to the network
changes nothing while every fan is healthy:

* one unit of network flow is the engine's per-fan CFM at 100 % rpm, less the
  drive cage's penalty (the engine multiplies; this module is pure numbers), so a clean healthy wall moves exactly the linear
  model's air at every speed;
* the ducts' shares of that air are the engine's own (65 % to the sled's
  processor lane; an even split between the XR7620's two sockets);
* filter fouling multiplies the inlet resistance by whatever makes the
  healthy wall lose the fraction of its air the linear model takes for that
  much dust. The catalog item proposed multiplying it by (1 + fouling); that
  would have made the same dust cost a fraction of what the linear model
  charges, and every dust lesson in the twin would have changed with the
  model switch.

Because every branch is quadratic, flows scale with a common fan speed. The
engine runs all fans at one speed, so each (fan states, fouling) is solved
once at full speed and scaled.

Pure: no I/O, no clock, no randomness.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import fannetwork as fn

from .constants import value as C
from .models import ServerConfig

#: Free-delivery flow over healthy design flow. Estimate.
ALPHA = 1.7
#: Share of the design pressure dropped in front of the fan wall (bezel,
#: filter, drives). Estimate.
INLET_SPLIT = 0.5
#: Reverse-flow loss of a dead fan, in design pressure per design flow
#: squared. Estimates: twinkit.fannetwork.DEAD_K.
DEAD_K = dict(fn.DEAD_K)

LIVE, FLAP, STOPPED, EMPTY, BLANK = fn.LIVE, fn.FLAP, fn.STOPPED, fn.EMPTY, fn.BLANK

#: Smallest duct airflow the temperature arithmetic is given, CFM, so that
#: a stalled duct divides by something. A duct whose fans are all dead
#: carries air backwards, and the engine cools its parts with that flow.
MIN_ZONE_CFM = 0.5


class ZoneAir(NamedTuple):
    """The wall at full speed, in units of one fan's healthy design flow.
    Flows scale with a common fan speed, so the engine multiplies these by
    its own CFM per fan and by rpm."""

    total: float                     # through the box, front to back
    zones: tuple[float, ...]         # per duct; negative means backwards
    backflow: float                  # returned to the front through dead fans
    shortfall_pct: float             # worst duct against healthy, same filter
    worst_zone: int


def zone_map(cfg: ServerConfig) -> tuple[tuple[str, ...], tuple[tuple[int, ...], ...],
                                         tuple[float, ...]]:
    """(zone ids, fans per zone, share of the healthy airflow per zone)."""
    if cfg.platform == "xr7620":
        # Two sockets side by side, three fans in front of each.
        return ("socket-1", "socket-2"), ((0, 1, 2), (3, 4, 5)), (0.5, 0.5)
    share = C("lane_a_share")
    # The sled's two lanes: processor and memory, then cards and I/O.
    return ("lane-a", "lane-b"), ((0, 1), (2, 3)), (share, 1.0 - share)


def build_wall(cfg: ServerConfig) -> fn.Wall:
    ids, fans, shares = zone_map(cfg)
    return fn.design_wall(fans, shares, ids=ids, alpha=ALPHA,
                          inlet_split=INLET_SPLIT, dead_k=DEAD_K)


class FanWallModel:
    """One build's fan wall, with the full-speed solutions it has needed.

    It works in pure numbers. ``left`` is the share of its clean airflow the
    healthy wall keeps behind this filter, which the engine works out from
    its own fouling figure; 1 is a clean filter."""

    def __init__(self, cfg: ServerConfig) -> None:
        self.ids, self.fans, self.shares = zone_map(cfg)
        self.wall = build_wall(cfg)
        self.n = self.wall.fan_count
        self._scales: dict[float, float] = {}
        self._solved: dict[tuple[tuple[str, ...], float], fn.Solution] = {}

    def inlet_scale(self, left: float) -> float:
        """Multiple of the inlet resistance for a filter that leaves the
        healthy wall this share of its clean airflow."""
        if left >= 1.0:
            return 1.0
        if left not in self._scales:
            self._scales[left] = fn.inlet_scale_for_total(self.wall, max(1e-6, left))
        return self._scales[left]

    def at_full_speed(self, states: tuple[str, ...], left: float) -> fn.Solution:
        key = (states, left)
        if key not in self._solved:
            self._solved[key] = fn.solve(self.wall, states, 1.0, self.inlet_scale(left))
        return self._solved[key]

    def air(self, states: tuple[str, ...], left: float = 1.0) -> ZoneAir:
        """Airflow with every live fan at full speed."""
        now = self.at_full_speed(states, left)
        healthy = self.at_full_speed((LIVE,) * self.n, left)
        ratios = [q / h for q, h in zip(now.zone_flows, healthy.zone_flows)]
        worst = min(range(len(ratios)), key=lambda i: ratios[i])
        return ZoneAir(
            total=now.total,
            zones=now.zone_flows,
            backflow=now.backflow,
            shortfall_pct=max(0.0, 100.0 * (1.0 - ratios[worst])),
            worst_zone=worst,
        )

    def clean_speed_ratio(self, states: tuple[str, ...], left: float) -> float:
        """Fan speed that moves the same total air through a clean filter,
        over the speed that moves it through this one."""
        if left >= 1.0:
            return 1.0
        clean = self.at_full_speed(states, 1.0).total
        return self.at_full_speed(states, left).total / clean if clean > 0 else 1.0

    # --- Zone-first control (DCI-298 §5) ---------------------------------
    # With one speed per duct the flows no longer scale with a single
    # number, so each tick's speeds are solved as they are.

    def speeds(self, zone_speeds: tuple[float, ...]) -> tuple[float, ...]:
        """One speed per fan (0..1) from one speed per duct."""
        out = [0.0] * self.n
        for z, fans in enumerate(self.fans):
            for i in fans:
                out[i] = zone_speeds[z]
        return tuple(out)

    def air_at(self, states: tuple[str, ...], left: float,
               zone_speeds: tuple[float, ...]) -> ZoneAir:
        """Airflow with each duct's live fans at that duct's speed (0..1).
        The shortfall is against a healthy wall at the same speeds and
        behind the same filter."""
        sp = self.speeds(zone_speeds)
        scale = self.inlet_scale(left)
        now = fn.solve(self.wall, states, sp, scale)
        healthy = fn.solve(self.wall, (LIVE,) * self.n, sp, scale)
        ratios = [q / h if h > 0 else 1.0
                  for q, h in zip(now.zone_flows, healthy.zone_flows)]
        worst = min(range(len(ratios)), key=lambda i: ratios[i])
        return ZoneAir(
            total=now.total,
            zones=now.zone_flows,
            backflow=now.backflow,
            shortfall_pct=max(0.0, 100.0 * (1.0 - ratios[worst])),
            worst_zone=worst,
        )

    def clean_total_ratio(self, states: tuple[str, ...], left: float,
                          zone_speeds: tuple[float, ...]) -> float:
        """Total air behind this filter over the total through a clean one,
        at the same duct speeds."""
        if left >= 1.0:
            return 1.0
        sp = self.speeds(zone_speeds)
        clean = fn.solve(self.wall, states, sp, 1.0).total
        dirty = fn.solve(self.wall, states, sp, self.inlet_scale(left)).total
        return dirty / clean if clean > 0 else 1.0
