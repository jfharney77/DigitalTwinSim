"""Pure grant-lifetime planner: how long should a grant live? (DCI-175)

The trace grants one resource for 300 seconds and lets it expire. It does not
say why 300. Three closed forms make the trade:

* **Exposure of a stolen grant.** Stolen at a uniformly random moment of its
  life it has U ~ Uniform(0, T) left. With no push revocation the holder keeps
  it until expiry, E = T/2. If a signal revokes it D seconds after the theft,
  the holder has min(U, D): E = D - D^2/(2T) when T > D, else T/2. A theft
  nobody detects is the first case whatever D is.
* **Decision load.** S sessions each renewing every T seconds send S/T
  decisions a second to an engine of capacity mu. Treating the engine as an
  M/M/1 queue (an estimate), the mean decision takes 1/(mu - S/T), and no
  lifetime at or below S/mu can be carried.
* **Renewal storms.** S sessions that start together renew together: a burst
  of S every T, taking S/mu seconds to drain. Jitter spreads it. If each
  session draws one lifetime from [T(1 - j), T] and keeps it, its k-th
  renewals are spread evenly over k*j*T seconds. If the lifetime is redrawn
  at every renewal the offsets add like a random walk and the spread grows
  with the square root of k, which takes far more renewals.

Sessions, engine rate, detection delay and jitter are estimates: no published
figure for Fort Zero's policy engine was found (searched 12 December 2026).
Same purity rule as ``engine.py``: no FastAPI, no IO, no clock, no random.
"""

from __future__ import annotations

import math

from pydantic import Field

from twinkit.models import CamelModel

from .engine import simulate

#: The lifetime the trace itself issues at ``grant``.
TRACE_TTL_S = float(next(s for s in simulate() if s.phase == "grant").trust_ttl_seconds)

TABLE_TTLS = (300.0, 120.0, 60.0, 45.0, 40.0)


class TtlInputs(CamelModel):
    sessions: int = Field(2000, ge=1, le=1_000_000)            # S
    engine_rate: float = Field(50.0, gt=0, le=1_000_000)       # mu, decisions/s
    #: Theft to revocation, seconds. None = no push revocation.
    detect_delay_s: float | None = Field(20.0, ge=0, le=86_400)
    jitter: float = Field(0.1, ge=0, lt=1)                     # j
    target_load: float = Field(0.5, gt=0, lt=1)                # rho, storm rule
    ttl_s: float = Field(TRACE_TTL_S, ge=1, le=86_400)         # the chosen T


class Row(CamelModel):
    ttl_s: float
    decisions_per_s: float
    load: float
    #: None at or beyond saturation: the queue grows without bound.
    mean_decision_s: float | None
    exposure_no_push_s: float
    exposure_push_s: float | None
    #: Renewals until a synchronised start has spread below the target load;
    #: None when it never does.
    storm_renewals: int | None
    storm_renewals_redrawn: int | None


class TtlResponse(CamelModel):
    inputs: TtlInputs
    chosen: Row
    rows: list[Row]
    ttl_floor_s: float        # S / mu: at or below this the engine saturates
    ttl_floor_at_target_s: float
    burst_drain_s: float      # S / mu, for a synchronised burst
    estimates: list[str]


def exposure_s(ttl: float, d: float | None) -> float:
    if d is None or ttl <= d:
        return ttl / 2
    return d - d * d / (2 * ttl)


def decision_rate(ttl: float, s: int) -> float:
    return s / ttl


def mean_decision_s(ttl: float, s: int, mu: float) -> float:
    spare = mu - decision_rate(ttl, s)
    return 1 / spare if spare > 1e-12 else math.inf


def ttl_floor(s: int, mu: float, rho: float = 1.0) -> float:
    return s / (rho * mu)


def _never_spreads(s: int, mu: float, rho: float, j: float, ttl: float) -> bool:
    # With no jitter nothing moves; and if the settled rate (mean lifetime
    # T(1 - j/2)) is already at the target there is nothing to spread into.
    return j <= 0 or s / (ttl * (1 - j / 2)) >= rho * mu


def storm_renewals(s: int, mu: float, rho: float, j: float, ttl: float) -> int | None:
    """Lifetime drawn once per session: S/(k*j*T) <= rho*mu."""
    if _never_spreads(s, mu, rho, j, ttl):
        return None
    return max(1, math.ceil(s / (rho * mu * j * ttl) - 1e-9))


def storm_renewals_redrawn(
    s: int, mu: float, rho: float, j: float, ttl: float
) -> int | None:
    """Lifetime redrawn at every renewal. The k-th renewal time is a sum of k
    uniforms, near normal with deviation j*T*sqrt(k/12), so the peak rate is
    S/(j*T*sqrt(2*pi*k/12)). An approximation, poor for k of 1 or 2; k = 1 is
    exact as a single uniform."""
    if _never_spreads(s, mu, rho, j, ttl):
        return None
    ratio = s / (rho * mu * j * ttl)
    if ratio <= 1:
        return 1
    return math.ceil(12 * ratio * ratio / (2 * math.pi) - 1e-9)


def row(inp: TtlInputs, ttl: float) -> Row:
    s, mu = inp.sessions, inp.engine_rate
    wait = mean_decision_s(ttl, s, mu)
    args = (s, mu, inp.target_load, inp.jitter, ttl)
    return Row(
        ttl_s=ttl,
        decisions_per_s=decision_rate(ttl, s),
        load=decision_rate(ttl, s) / mu,
        mean_decision_s=None if math.isinf(wait) else wait,
        exposure_no_push_s=exposure_s(ttl, None),
        exposure_push_s=(
            None if inp.detect_delay_s is None else exposure_s(ttl, inp.detect_delay_s)
        ),
        storm_renewals=storm_renewals(*args),
        storm_renewals_redrawn=storm_renewals_redrawn(*args),
    )


def table(inp: TtlInputs, ttls: tuple[float, ...] = TABLE_TTLS) -> list[Row]:
    return [row(inp, t) for t in ttls]


def plan(inp: TtlInputs) -> TtlResponse:
    return TtlResponse(
        inputs=inp,
        chosen=row(inp, inp.ttl_s),
        rows=table(inp),
        ttl_floor_s=ttl_floor(inp.sessions, inp.engine_rate),
        ttl_floor_at_target_s=ttl_floor(inp.sessions, inp.engine_rate, inp.target_load),
        burst_drain_s=inp.sessions / inp.engine_rate,
        estimates=[
            "sessions, engine rate, detection delay and jitter",
            "the M/M/1 queue: it gives a mean and understates the tail of bursty work",
            "the 300 s lifetime is the trace's illustrative figure",
        ],
    )
