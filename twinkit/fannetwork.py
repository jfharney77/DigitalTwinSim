"""A fan wall as a small flow network: what one dead fan costs, and where.

Scaling a chassis's airflow by the number of fans still turning gives every
part the same share of its air after a fan dies. A real fan wall does not
fail like that (DCI-298). A stopped fan is a hole between the pressurised
side of the wall and the plenum in front of it, so air runs backwards through
it and circles the live fans; and in a ducted chassis the loss lands on
whatever sits behind the dead fan while the other side gains a little.

The network, in the notation of ``PhysicsXR/spec_fan_network.md``:

* a live fan at normalised speed ``s`` follows a quadratic curve bent by the
  fan laws, ``dp = P0 (s^2 - (q / q_free)^2)``, so
  ``q = q_free sqrt(max(0, s^2 - dp / P0))``;
* the chassis is three kinds of quadratic resistance: the inlet in front of
  the wall (``p_u = -k_in Q |Q|``, with Q the sum of the duct flows), one
  duct per zone behind it (``p_z = k_z Q_z |Q_z|``), and each dead fan as a
  reverse path, ``q_r = sign(p_z - p_u) sqrt(|p_z - p_u| / k_d)``;
* mass balance per duct: the live fans' flow equals the duct's flow plus what
  its dead fans return to the plenum.

Unknowns are the duct flows. :func:`solve` runs a damped Newton iteration on
them with a numeric Jacobian and, if that does not converge, falls back to a
nested bisection on the pressures, which cannot fail because every branch
flow is monotone in the pressure across it. Every solution reports its mass
balance residual.

**Every constant a caller passes in is that caller's.** This module holds no
fan curve read from a maker and no chassis resistance; :data:`DEAD_K` is a
set of labelled estimates for the three ways a fan can be dead, in units of
the design pressure over the design flow squared.

Pure: no I/O, no clock, no randomness. It imports only ``typing``, so an
engine may import it and still pass ``assert_engine_is_pure``.
"""

from __future__ import annotations

from typing import Callable, NamedTuple, Sequence

__all__ = [
    "LIVE", "FLAP", "STOPPED", "EMPTY", "BLANK", "STATES", "DEAD_K",
    "Zone", "Wall", "Solution", "design_wall", "fan_flow", "reverse_flow",
    "solve", "solve_bisection", "healthy_flows", "zone_shares",
    "inlet_scale_for_total", "recovery_limit", "TOLERANCE",
]

LIVE = "live"
FLAP = "flap"        # a back-flow flap has closed over the dead fan
STOPPED = "stopped"  # the rotor is still in the opening, not turning
EMPTY = "empty"      # the fan was pulled and nothing fills the slot
BLANK = "blank"      # a blanking plate: no reverse path at all
STATES = (LIVE, FLAP, STOPPED, EMPTY, BLANK)

#: Reverse-flow loss of a dead fan, as a multiple of (design pressure) /
#: (per-fan design flow)^2. Estimates, not measurements: a closed flap leaks
#: a fifth of a fan's design flow at the design pressure, a stopped rotor
#: passes one design flow, an empty slot about 1.8.
DEAD_K: dict[str, float] = {FLAP: 25.0, STOPPED: 1.0, EMPTY: 0.3}

#: A solution is accepted when every duct's mass balance closes to this, in
#: units of one fan's design flow.
TOLERANCE = 1e-10
NEWTON_ITERATIONS = 60
NEWTON_DAMPING = 0.7
BISECTIONS = 100


class Zone(NamedTuple):
    """One duct behind the wall and the fans that feed it."""

    id: str
    fans: tuple[int, ...]
    duct_k: float


class Wall(NamedTuple):
    """A fan wall in consistent units (pressure, flow)."""

    zones: tuple[Zone, ...]
    inlet_k: float          # pressure per (total flow)^2, in front of the wall
    p0: float               # shut-off pressure of one fan at full speed
    q_free: float           # free-delivery flow of one fan at full speed
    dead_k: dict[str, float]

    @property
    def fan_count(self) -> int:
        return sum(len(z.fans) for z in self.zones)


class Solution(NamedTuple):
    zone_flows: tuple[float, ...]   # through each duct, towards the exhaust
    backflows: tuple[float, ...]    # returned to the plenum by each zone's dead fans
    fan_flows: tuple[float, ...]    # by fan index; negative through a dead fan
    p_plenum: float                 # in front of the wall, at or below zero
    p_zones: tuple[float, ...]      # behind the wall, per zone
    residual: float                 # worst duct mass balance error
    iterations: int
    method: str                     # "newton", "bisection" or "closed"

    @property
    def total(self) -> float:
        return sum(self.zone_flows)

    @property
    def backflow(self) -> float:
        return sum(self.backflows)


def design_wall(
    zone_fans: Sequence[Sequence[int]],
    shares: Sequence[float] | None = None,
    *,
    ids: Sequence[str] | None = None,
    alpha: float = 1.7,
    inlet_split: float = 0.5,
    q_design: float = 1.0,
    dp_design: float = 1.0,
    dead_k: dict[str, float] | None = None,
) -> Wall:
    """A wall whose healthy full-speed solution is known in advance.

    ``q_design`` is the mean flow per fan with every fan healthy at full
    speed and ``dp_design`` the pressure a fan working at exactly that flow
    develops there; ``alpha`` is free-delivery flow over design flow, which
    fixes the shut-off pressure ``P0 = dp_design / (1 - 1 / alpha^2)``.
    ``inlet_split`` of ``dp_design`` is dropped in front of the wall.
    ``shares`` gives each zone's fraction of the healthy total; by default
    each zone gets its fans' share, and then every fan works at the design
    point and each duct drops the rest of ``dp_design``. With other shares
    the fans of a zone work elsewhere on the same curve and the duct's
    resistance is whatever closes the balance. ``dead_k`` is in units of
    ``dp_design / q_design^2`` (default :data:`DEAD_K`).
    """
    if alpha <= 1.0:
        raise ValueError("alpha must exceed 1: free delivery is beyond the design flow")
    if not 0.0 < inlet_split < 1.0:
        raise ValueError("inlet_split must be between 0 and 1")
    n = sum(len(f) for f in zone_fans)
    flat = sorted(i for f in zone_fans for i in f)
    if n == 0 or flat != list(range(n)):
        raise ValueError("zone_fans must hold every fan index from 0 once")
    if shares is None:
        shares = [len(f) / n for f in zone_fans]
    if len(shares) != len(zone_fans) or abs(sum(shares) - 1.0) > 1e-9:
        raise ValueError("shares must give one fraction per zone and sum to 1")
    if ids is None:
        ids = [f"zone-{i}" for i in range(len(zone_fans))]
    p0 = dp_design / (1.0 - 1.0 / (alpha * alpha))
    q_free = alpha * q_design
    total = n * q_design
    inlet_drop = inlet_split * dp_design
    zones = []
    for zid, fans, share in zip(ids, zone_fans, shares):
        if not fans:
            raise ValueError(f"zone {zid} has no fan")
        q_zone = share * total
        q_fan = q_zone / len(fans)
        dp_fan = p0 * (1.0 - (q_fan / q_free) ** 2)
        duct_drop = dp_fan - inlet_drop
        if q_zone <= 0 or duct_drop <= 0:
            raise ValueError(
                f"zone {zid}: a share of {share:g} leaves no pressure for its duct"
            )
        zones.append(Zone(zid, tuple(fans), duct_drop / (q_zone * q_zone)))
    unit = dp_design / (q_design * q_design)
    dead = {k: v * unit for k, v in (DEAD_K if dead_k is None else dead_k).items()}
    return Wall(tuple(zones), inlet_drop / (total * total), p0, q_free, dead)


def fan_flow(wall: Wall, dp: float, speed: float) -> float:
    """Flow of one live fan against ``dp`` at ``speed`` (1 = full)."""
    return wall.q_free * max(0.0, speed * speed - dp / wall.p0) ** 0.5


def reverse_flow(wall: Wall, dp: float, state: str) -> float:
    """Flow back through one dead fan with ``dp`` across the wall; positive
    from the duct to the plenum."""
    if state == BLANK:
        return 0.0
    k = wall.dead_k[state]
    q = (abs(dp) / k) ** 0.5
    return q if dp >= 0 else -q


def _speeds(wall: Wall, speeds: Sequence[float] | float) -> tuple[float, ...]:
    n = wall.fan_count
    if isinstance(speeds, (int, float)):
        return (float(speeds),) * n
    if len(speeds) != n:
        raise ValueError(f"{n} fans, {len(speeds)} speeds")
    return tuple(float(s) for s in speeds)


def _check(wall: Wall, states: Sequence[str]) -> None:
    if len(states) != wall.fan_count:
        raise ValueError(f"{wall.fan_count} fans, {len(states)} states")
    for s in states:
        if s not in STATES:
            raise ValueError(f"unknown fan state {s!r}")
        if s not in (LIVE, BLANK) and s not in wall.dead_k:
            raise ValueError(f"the wall has no reverse loss for {s!r}")


def _zone_supply(wall: Wall, zone: Zone, dp: float, states: Sequence[str],
                 speeds: Sequence[float]) -> tuple[float, float]:
    """(live fans' flow into the duct, dead fans' flow back out of it)."""
    live = back = 0.0
    for i in zone.fans:
        if states[i] == LIVE:
            live += fan_flow(wall, dp, speeds[i])
        else:
            back += reverse_flow(wall, dp, states[i])
    return live, back


def _pressures(wall: Wall, flows: Sequence[float], inlet_scale: float
               ) -> tuple[float, list[float]]:
    q = sum(flows)
    p_u = -wall.inlet_k * inlet_scale * q * abs(q)
    return p_u, [z.duct_k * f * abs(f) for z, f in zip(wall.zones, flows)]


def _residuals(wall: Wall, flows: Sequence[float], states: Sequence[str],
               speeds: Sequence[float], inlet_scale: float) -> list[float]:
    p_u, p_z = _pressures(wall, flows, inlet_scale)
    out = []
    for zone, f, p in zip(wall.zones, flows, p_z):
        live, back = _zone_supply(wall, zone, p - p_u, states, speeds)
        out.append(live - f - back)
    return out


def _solution(wall: Wall, flows: Sequence[float], states: Sequence[str],
              speeds: Sequence[float], inlet_scale: float, iterations: int,
              method: str) -> Solution:
    p_u, p_z = _pressures(wall, flows, inlet_scale)
    fan_flows = [0.0] * wall.fan_count
    backs = []
    worst = 0.0
    for zone, f, p in zip(wall.zones, flows, p_z):
        live = back = 0.0
        for i in zone.fans:
            if states[i] == LIVE:
                fan_flows[i] = fan_flow(wall, p - p_u, speeds[i])
                live += fan_flows[i]
            else:
                r = reverse_flow(wall, p - p_u, states[i])
                fan_flows[i] = -r
                back += r
        backs.append(back)
        worst = max(worst, abs(live - f - back))
    return Solution(tuple(flows), tuple(backs), tuple(fan_flows), p_u,
                    tuple(p_z), worst, iterations, method)


def _linear_solve(a: list[list[float]], b: list[float]) -> list[float] | None:
    """Gaussian elimination with partial pivoting; None if singular."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-14:
            return None
        m[c], m[piv] = m[piv], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            for k in range(c, n + 1):
                m[r][k] -= f * m[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][k] * x[k] for k in range(r + 1, n))) / m[r][r]
    return x


def _newton(wall: Wall, states: Sequence[str], speeds: Sequence[float],
            inlet_scale: float, start: Sequence[float]) -> tuple[list[float], int] | None:
    flows = list(start)
    n = len(flows)
    scale = wall.q_free
    for it in range(1, NEWTON_ITERATIONS + 1):
        res = _residuals(wall, flows, states, speeds, inlet_scale)
        if max(abs(r) for r in res) < TOLERANCE:
            return flows, it - 1
        h = 1e-7 * scale
        jac = [[0.0] * n for _ in range(n)]
        for c in range(n):
            up = flows[:]
            up[c] += h
            down = flows[:]
            down[c] -= h
            r_up = _residuals(wall, up, states, speeds, inlet_scale)
            r_down = _residuals(wall, down, states, speeds, inlet_scale)
            for r in range(n):
                jac[r][c] = (r_up[r] - r_down[r]) / (2.0 * h)
        step = _linear_solve(jac, [-r for r in res])
        if step is None:
            return None
        # Full steps once the residual is small, damped ones before that.
        damp = 1.0 if max(abs(r) for r in res) < 1e-4 * scale else NEWTON_DAMPING
        flows = [f + damp * s for f, s in zip(flows, step)]
    res = _residuals(wall, flows, states, speeds, inlet_scale)
    if max(abs(r) for r in res) < TOLERANCE:
        return flows, NEWTON_ITERATIONS
    return None


def _bisect(f: Callable[[float], float], lo: float, hi: float) -> float:
    """Root of an increasing ``f`` bracketed by lo and hi."""
    for _ in range(BISECTIONS):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def _zone_flow_at(wall: Wall, zone: Zone, p_u: float, states: Sequence[str],
                  speeds: Sequence[float], bound: float) -> float:
    """The duct flow that balances one zone at a given plenum pressure."""
    def excess(q: float) -> float:
        live, back = _zone_supply(wall, zone, zone.duct_k * q * abs(q) - p_u,
                                  states, speeds)
        return q + back - live  # increasing in q
    return _bisect(excess, -bound, bound)


def solve_bisection(wall: Wall, states: Sequence[str],
                    speeds: Sequence[float] | float = 1.0,
                    inlet_scale: float = 1.0) -> Solution:
    """The same network by nested bisection: the plenum pressure outside,
    each duct's flow inside. Slow, and it cannot fail."""
    _check(wall, states)
    sp = _speeds(wall, speeds)
    live = [sp[i] for i in range(wall.fan_count) if states[i] == LIVE]
    if not live or max(live) <= 0:
        return _solution(wall, [0.0] * len(wall.zones), states, sp, inlet_scale,
                         0, "closed")
    s_max = max(live)
    bound = 2.0 * wall.fan_count * wall.q_free * s_max

    def flows_at(p_u: float) -> list[float]:
        return [_zone_flow_at(wall, z, p_u, states, sp, bound) for z in wall.zones]

    def excess(p_u: float) -> float:
        q = sum(flows_at(p_u))
        return p_u + wall.inlet_k * inlet_scale * q * abs(q)  # increasing in p_u

    p_u = _bisect(excess, -wall.p0 * s_max * s_max, 0.0)
    return _solution(wall, flows_at(p_u), states, sp, inlet_scale, BISECTIONS,
                     "bisection")


def healthy_flows(wall: Wall, speed: float = 1.0, inlet_scale: float = 1.0
                  ) -> tuple[float, ...]:
    """Duct flows with every fan live at one speed."""
    return solve(wall, (LIVE,) * wall.fan_count, speed, inlet_scale).zone_flows


def solve(wall: Wall, states: Sequence[str],
          speeds: Sequence[float] | float = 1.0,
          inlet_scale: float = 1.0) -> Solution:
    """Duct flows, back-flows and pressures for the wall in this state.

    ``states`` gives each fan's state by index (:data:`STATES`); ``speeds``
    one speed for all or one per fan (a dead fan's is ignored);
    ``inlet_scale`` multiplies the inlet resistance (a fouled filter).
    """
    _check(wall, states)
    sp = _speeds(wall, speeds)
    live = [sp[i] for i in range(wall.fan_count) if states[i] == LIVE]
    if not live or max(live) <= 0:
        return _solution(wall, [0.0] * len(wall.zones), states, sp, inlet_scale,
                         0, "closed")
    mean = sum(live) / wall.fan_count
    # Start from each zone's live fans at about two thirds of free delivery.
    start = []
    for zone in wall.zones:
        z_live = [sp[i] for i in zone.fans if states[i] == LIVE]
        start.append(0.6 * wall.q_free * sum(z_live) if z_live
                     else -0.1 * wall.q_free * mean)
    found = _newton(wall, states, sp, inlet_scale, start)
    if found is not None:
        flows, its = found
        return _solution(wall, flows, states, sp, inlet_scale, its, "newton")
    return solve_bisection(wall, states, sp, inlet_scale)


def zone_shares(wall: Wall, states: Sequence[str],
                speeds: Sequence[float] | float = 1.0,
                inlet_scale: float = 1.0) -> tuple[float, ...]:
    """Each duct's flow as a fraction of its own flow with every fan healthy
    at full speed (and the same inlet)."""
    base = healthy_flows(wall, 1.0, inlet_scale)
    now = solve(wall, states, speeds, inlet_scale).zone_flows
    return tuple(q / b for q, b in zip(now, base))


def inlet_scale_for_total(wall: Wall, fraction: float) -> float:
    """The multiple of the inlet resistance at which the healthy wall moves
    ``fraction`` of its clean total. 1 at a fraction of 1; grows without
    bound as the fraction falls towards zero."""
    if not 0.0 < fraction <= 1.0:
        raise ValueError("fraction must be in (0, 1]")
    if fraction == 1.0:
        return 1.0
    clean = sum(healthy_flows(wall))

    def excess(log_scale: float) -> float:
        # Decreasing total with scale, so "fraction - share" is increasing.
        return fraction - sum(healthy_flows(wall, 1.0, 10.0 ** log_scale)) / clean

    return 10.0 ** _bisect(excess, 0.0, 12.0)


def recovery_limit(wall: Wall, states: Sequence[str], zone_index: int,
                   zone_only: bool = True) -> float:
    """The highest healthy operating speed from which the zone can still be
    given its healthy airflow after the failure in ``states``.

    With ``zone_only`` the zone's surviving fans go to full speed and the
    rest hold the operating speed; without it every live fan goes to full
    speed together. Returns 0 if the zone has no live fan and 1 if nothing
    is lost."""
    _check(wall, states)
    zone = wall.zones[zone_index]
    if not any(states[i] == LIVE for i in zone.fans):
        return 0.0
    healthy = healthy_flows(wall)[zone_index]  # at full speed; scales with speed

    def shortfall(s0: float) -> float:
        speeds = [1.0 if (not zone_only or i in zone.fans) else s0
                  for i in range(wall.fan_count)]
        got = solve(wall, states, speeds).zone_flows[zone_index]
        return healthy * s0 - got  # increasing in s0

    if shortfall(1.0) <= 0:
        return 1.0
    return _bisect(shortfall, 0.0, 1.0)
