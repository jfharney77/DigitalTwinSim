"""The clock side of a power cap, for NvidiaRunAI's pool (DCI-128).

A copy of the pure helpers in ``PhysicsAIFactory/backend/app/dvfs.py``,
themselves copied from ``PhysicsCompute/backend/app/pace.py``
(the suite shares engines by copy, not import), so the pool
caps power with the same arithmetic the physics apps use.
``tests/test_power.py`` reads PhysicsAIFactory's copy and fails if the
two drift apart.

Dynamic CMOS power goes as C·V²·f. With voltage scaled alongside frequency,
power falls as clock**alpha with alpha between 2 and 3, so a small cut in
clock buys a large cut in watts. The step does not slow one for one either:
the memory-bound share of a training step waits on HBM, not on the core
clock, and does not stretch.
"""

from __future__ import annotations


def clock_fraction(clamp: float, alpha: float) -> float:
    """Clock as a fraction of full, from a power clamp: power goes as
    clock**alpha, so clock = clamp**(1/alpha)."""
    return clamp ** (1.0 / alpha)


def step_time(phi: float, mem_bound: float) -> float:
    """Step time over t0 at clock fraction ``phi``: the memory-bound share
    ``mem_bound`` of the step does not stretch when the clock slows."""
    return (1.0 - mem_bound) / phi + mem_bound


def speed(phi: float, mem_bound: float) -> float:
    """Tokens per second relative to full clock. Exactly 1.0 at full clock,
    so an uncapped hour is byte-identical to the model without a clock."""
    if phi >= 1.0:
        return 1.0
    return 1.0 / step_time(phi, mem_bound)
