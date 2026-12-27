"""An independent check of the dynamic-threshold closed forms (DCI-139).

``step_admission`` applies the admission rule itself, one small quantum at a
time: a port's arriving quantum is stored iff the port holds less than alpha
times the pool that is free at that moment. Nothing here knows the fixed
point; ``tests/test_buffer.py`` compares where the queues come to rest with
``app.buffer``.

Sizes in kB.
"""

from __future__ import annotations


def step_admission(
    pool_kb: float,
    alpha: float,
    queues: list[float],
    offered: list[int],
    drained: list[int],
    steps: int,
    quantum_kb: float = 1.0,
) -> list[float]:
    """Run ``steps`` rounds. In each round port i first sends ``drained[i]``
    quanta, then is offered ``offered[i]`` quanta, each admitted iff
    q_i < alpha (pool - sum q). Returns the queues at the end."""
    q = list(queues)
    total = sum(q)
    for _ in range(steps):
        for i in range(len(q)):
            out = min(q[i], drained[i] * quantum_kb)
            q[i] -= out
            total -= out
        for i in range(len(q)):
            for _k in range(offered[i]):
                if q[i] < alpha * (pool_kb - total):
                    q[i] += quantum_kb
                    total += quantum_kb
    return q


def fill_from_empty(pool_kb: float, alpha: float, hot: int, quantum_kb: float = 1.0) -> list[float]:
    """``hot`` ports offered twice what they drain, from empty, long enough
    to take the whole pool if nothing stopped them."""
    steps = int(pool_kb / quantum_kb) + 100
    return step_admission(pool_kb, alpha, [0.0] * hot, [2] * hot, [1] * hot, steps, quantum_kb)
