"""Who pays for the shared fans: a per-sled bill for chassis fan watts.

Pure arithmetic on numbers the engine already has. Nothing here feeds back
into the physics: the bill is an allocation of the fan watts the trace
reports, not a measurement, and it is this simulator's rule, not a Dell
billing method.

The rule (derivation in ``MODEL.md``):

1. **Standalone need.** For each sled, the fan speed that would hold that
   sled exactly at the controller's target if it were the only sled that
   mattered, found by inverting the engine's own steady-state equations.
2. **Airport game.** Serving a set of sleds costs the fan power at the
   largest need in the set. The Shapley value of that game has a closed
   form (Littlechild and Owen, 1973): sort the needs, and split each step
   up in cost equally among the sleds whose need reaches that step.
3. **Scale to the tick.** The controller is dynamic, so the fan watts at a
   tick are not exactly the steady-state cost of the largest need. The
   shares are scaled so they sum to the fan watts the tick actually drew.

``split_by_power`` is the obvious alternative, kept so the UI can show the
two side by side: the same fan watts divided in proportion to sled power.
"""

from __future__ import annotations

from typing import Callable, Optional, Sequence


def fan_power(rpm_pct: float, fans: int, fan_pmax_w: float) -> float:
    """F(r): the fan wall's draw at a speed, the engine's cubic law."""
    return fans * fan_pmax_w * (rpm_pct / 100.0) ** 3


def standalone_need(
    kind: str,
    sled_w: float,
    junction_rise_c: float,
    inlet_c: float,
    *,
    target_c: float,
    air_cp: float,
    slot_mass_flow_full: float,
    floor_pct: float,
) -> Optional[float]:
    """The rpm (%) that holds this one sled at ``target_c`` in steady state.

    The engine's steady temperature for a sled is
    ``inlet + sled_w / (m_slot * cp) + junction_rise``, where
    ``junction_rise`` is the per-socket CPU watts times the heatsink
    resistance for a compute sled and the fixed drive-body rise for a
    storage sled. Setting that equal to the target and solving for the
    slot's mass flow gives ``m = sled_w / (cp * budget)`` with
    ``budget = target - inlet - junction_rise``. Mass flow is linear in
    rpm, so the need is ``100 * m / m_slot(100 %)``, held between the fan
    floor and 100.

    A budget of zero or less means no airflow reaches the target (the sled
    will run hot and may throttle): the need is 100. An empty bay has no
    need and returns ``None``; it is never billed.

    ``slot_mass_flow_full`` is one slot's share of the wall's mass flow at
    100 % rpm with the fans alive on this tick, in kg/s.
    """
    if kind == "empty":
        return None
    budget = target_c - inlet_c - junction_rise_c
    if budget <= 0.0 or slot_mass_flow_full <= 0.0:
        return 100.0
    m = sled_w / (air_cp * budget)
    return max(floor_pct, min(100.0, 100.0 * m / slot_mass_flow_full))


def airport_shapley(
    needs: Sequence[Optional[float]],
    cost: Callable[[float], float],
) -> list[float]:
    """Shapley value of the airport game ``v(S) = cost(max need in S)``.

    ``needs`` is indexed by slot; ``None`` marks an empty bay, which gets a
    share of zero. ``cost`` must be non-decreasing with ``cost(0) == 0``
    understood for the empty set. Sort the needs upward; the step in cost
    from one need to the next is split equally among every sled whose need
    is at least that high. The shares sum to ``cost(max(needs))``.
    """
    shares = [0.0] * len(needs)
    players = sorted(
        (i for i, d in enumerate(needs) if d is not None),
        key=lambda i: (needs[i], i),
    )
    k = len(players)
    prev_cost = 0.0
    running = 0.0   # what every sled at or above the current step owes so far
    for j, i in enumerate(players):
        c = cost(needs[i])
        running += (c - prev_cost) / (k - j)
        prev_cost = c
        shares[i] = running
    return shares


def scale_to(actual_w: float, shares: Sequence[float]) -> list[float]:
    """Scale shares so they sum to the watts the tick really drew. With no
    positive share (nobody to bill) the result is all zeros."""
    total = sum(shares)
    if total <= 0.0:
        return [0.0] * len(shares)
    return [s * actual_w / total for s in shares]


def split_by_power(actual_w: float, sled_w: Sequence[float]) -> list[float]:
    """The comparison bill: fan watts in proportion to each sled's power."""
    return scale_to(actual_w, list(sled_w))
