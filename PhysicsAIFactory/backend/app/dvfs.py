"""The clock side of a power cap (DCI-084).

A copy of the two pure helpers in ``PhysicsCompute/backend/app/pace.py``
(the physics suite shares engines by copy, not import), so the capstone
caps power with the same arithmetic the compute sim uses.
``tests/test_clock_cap.py`` reads PhysicsCompute's source and fails if the
two copies, the exponent or the memory-bound default drift apart.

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
